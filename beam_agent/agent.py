"""The agent as it runs on Agent Platform: a chat around Prof. Basaran's documents and the UMT solver.

The professor types a question or a problem into the agent's Playground page. It
answers questions about unified mechanics theory by reading his documents, and
solves problems with the finite element equations of the Galilean-invariant
formulation (tools/umt/problem.py). The report he reads is the solver's own,
handed over word for word. A callback returns it in place of the next model
call, so no model retypes a number on the way to him. The same goes for the
solver's code and for pictures: the Playground shows no pictures, so the server
draws them and he opens them by links, or he takes the code that draws them and
runs it on his computer. A picture he sends, or a picture or document he opens
from a Google Drive folder he shared with the agent, reaches the model as it is,
which reads it.

The conversation model reads the values from the documents, writes the
description the solver takes, and answers questions about a finished solution.
"""

import asyncio
import json
import re
import threading
from collections import OrderedDict

from google.adk.agents import LlmAgent
from google.adk.models.llm_response import LlmResponse
from google.genai import types

from agent import calculator, drive_files, drive_graphs, plain_math, plot_links, source_code, umt_reference
from agent.config import CONVERSATION_MODEL, connect_gemini, gemini_model
from tools.umt import problem

# On Agent Platform this finds the platform's settings; on a laptop, the key in
# .env. strict=False so that importing the agent never needs either.
connect_gemini(strict=False)

# One CPU: a second solution waits for the first rather than slowing both.
_one_solution_at_a_time = threading.Lock()


def _miscited(description) -> list:
    """The values a description cites to a document that does not print them."""
    try:
        described = json.loads(description)
    except json.JSONDecodeError:
        return []
    if not isinstance(described, dict):
        return []
    return [
        f"{name} = {value:g} ({source})"
        for name, value, source in problem.cited_values(described)
        if umt_reference.cited_value_is_printed(value, source) is False
    ]


# The last few solutions, by their description: in 3d a solution takes about a minute, and a plot of the
# problem just solved was solving it all over again. The solver is deterministic, so the kept one is the same.
_SOLVED = OrderedDict()
KEPT_SOLUTIONS = 4


def _same(value):
    """A description written out one way only: keys in order, and 7 the same as 7.0."""
    if isinstance(value, dict):
        return {key: _same(value[key]) for key in sorted(value)}
    if isinstance(value, list):
        return [_same(item) for item in value]
    if isinstance(value, int) and not isinstance(value, bool):
        return float(value)
    return value


def _solve(description):
    try:
        key = json.dumps(_same(json.loads(description)))
    except (TypeError, ValueError):
        key = None
    with _one_solution_at_a_time:
        if key in _SOLVED:
            _SOLVED.move_to_end(key)
            return _SOLVED[key]
        out = problem.solve(description)
        if key is not None and "error" not in out:
            _SOLVED[key] = out
            while len(_SOLVED) > KEPT_SOLUTIONS:
                _SOLVED.popitem(last=False)
        return out


async def solve_umt(description: str) -> dict:
    """Solve a problem with the finite element equations of unified mechanics theory.

    Args:
        description: the problem as JSON text, in the form given in your instructions.

    Returns:
        dict with "passed" (bool) and "report" (the answer shown to the user word
        for word), or "error": why the description could not be solved.
    """
    wrong = _miscited(description)
    if wrong:
        return {
            "error": "these values are not printed in the documents cited for them: " + "; ".join(wrong) + ". "
            'Open the section and take the value as printed, or say in "sources" that it is not from the documents.'
        }
    try:
        # in a worker thread: a fatigue life takes seconds, and the chat must stay alive
        out = await asyncio.to_thread(_solve, description)
    except Exception as exc:  # the model gets a sentence, not a stack trace
        return {"error": f"the solver stopped: {type(exc).__name__}: {exc}"}
    if "error" in out:
        return {"error": out["error"]}
    return {"passed": out["passed"], "report": out["report"]}


# Shown above the code when the user asked for new code. Fixed words, not the model's: a note
# the model wrote, tried live, called K_k a tangent stiffness weakened by the kinetic TSI.
INSTEAD_OF_NEW_CODE = (
    "I give the solver's own code, which is tested, rather than writing new code, which would not be. "
    "This is the part that does what you asked:"
)


def show_code(part: str, instead_of_new_code: bool = False) -> dict:
    """Show the user the solver's own code, exactly as it runs: the whole program or a part of it.

    The user sees the code itself, character for character, and your turn ends;
    you are told only what was shown, so do not retype or summarise it.

    Args:
        part: "all" for the full code of the program; "contents" for its files and
            where each equation is computed; a file ("fem.py"); an equation of the
            formulation ("Eq. (11)"); what a part computes ("stiffness matrix"); or
            a function or class by name ("Body.stiffness").
        instead_of_new_code: true when the user asked you to write code: a fixed
            sentence above the code then tells him why he gets the tested code.

    Returns:
        dict with "asked", "shown", "files" and "lines", or "error" saying what can be asked for.
    """
    out = source_code.summary(source_code.show(part))
    return out if "error" in out else {"asked": part, "instead_of_new_code": bool(instead_of_new_code), **out}


def plot_code(description: str) -> dict:
    """Give the user the tested code that draws the TSI and the stress of a problem, with the problem written out.

    This chat cannot show pictures: he runs the code on his computer and gets them
    as image files. He sees the code and the description exactly, and your turn
    ends; you are told only what was shown, so do not retype or summarise it.

    Args:
        description: the problem as JSON text, in the form given in your
            instructions: the one last solved, unless the user asked for another.

    Returns:
        dict with "description", "shown" and "lines", or "error" saying what to correct.
    """
    wrong = _miscited(description)
    if wrong:
        return {"error": "these values are not printed in the documents cited for them: " + "; ".join(wrong) + "."}
    reason = problem.check(description)
    if reason:
        return {"error": reason}
    out = source_code.plot(description)
    if "error" in out:
        return {"error": out["error"]}
    return {"description": description, **source_code.summary(out)}


# matplotlib's drawing is not safe from two threads at once
_one_drawing_at_a_time = threading.Lock()


def _draw(description):
    with _one_drawing_at_a_time:
        return plot_links.pictures(description, drive=drive_graphs.save, solve=_solve)


async def plot_pictures(description: str) -> dict:
    """Draw the TSI and the stress of a problem, and give the user a link that opens each picture.

    The solver solves the problem again, with the same checks, and draws it: the
    TSI and the stress over the body and along the span, and in fatigue the
    largest TSI against cycles. The pictures are saved in his Google Drive, in a
    folder of their own inside "UMT agent graphs" (in Cloud Storage when Drive is
    not available). He sees a link to each picture, and your turn ends; do not
    retype the links.

    Args:
        description: the problem as JSON text, in the form given in your
            instructions: the one last solved, unless the user asked for another.

    Returns:
        dict with "title", "passed" and "pictures" (what each shows and its link),
        or "error" saying why there are none.
    """
    wrong = _miscited(description)
    if wrong:
        return {"error": "these values are not printed in the documents cited for them: " + "; ".join(wrong) + "."}
    try:
        return await asyncio.to_thread(_draw, description)
    except Exception as exc:  # the model gets a sentence, not a stack trace
        return {"error": f"the pictures could not be drawn: {type(exc).__name__}: {exc}"}


async def open_drive_folder(link: str) -> dict:
    """See what is in a Google Drive folder the user shared with you: the name, id and kind of each file.

    Args:
        link: the folder's link, as the user pasted it.

    Returns:
        dict with "folder" and "files", each with "name", "id", "kind" and
        "modified", or "error" saying why it could not be opened.
    """
    try:
        return await asyncio.to_thread(drive_files.list_folder, link)
    except Exception as exc:  # the model gets a sentence, not a stack trace
        return {"error": f"Google Drive could not be reached: {type(exc).__name__}: {exc}"}


async def open_drive_file(file: str) -> dict:
    """Open a picture or document from the user's Google Drive, and see it.

    You see the file itself: a picture or a PDF as it is, a Google Doc, Slides or
    Sheet as a PDF with its pictures, and a Word file as its text and pictures.

    Args:
        file: the file's link, or its id from open_drive_folder.

    Returns:
        dict with "opened" (its name) and "kind", with the file for you to see,
        or "error" saying why it could not be opened.
    """
    try:
        return await asyncio.to_thread(drive_files.open_file, file)
    except Exception as exc:  # the model gets a sentence, not a stack trace
        return {"error": f"Google Drive could not be reached: {type(exc).__name__}: {exc}"}


def read_umt_reference(sections: list[str]) -> dict:
    """Read sections, or parts of long sections, of Prof. Basaran's documents on unified mechanics theory.

    Use the numbers from the contents in your instructions: "4.2.1" in his book
    chapter, "paper-3.7" in Lee & Basaran (2022), "note-4" in his FEA note,
    "fem-6" in the Galilean-invariant formulation. A
    long section is read by its parts ("4.3.1-p3"); asked for whole, it comes
    back as the list of its parts. The text marks where each printed page
    begins ("[p. 59]").

    Args:
        sections: section or part numbers, for example ["4.2.1", "4.3.1-p3", "paper-3.7"].

    Returns:
        dict with "sections" mapping each number to its text; "in_parts" for a
        long section asked for whole; "not_included" for any held back as too
        much at once; or "error" with the list of the real numbers.
    """
    return umt_reference.read(sections)


def search_umt_reference(query: str) -> dict:
    """Find which sections of Prof. Basaran's documents on unified mechanics theory discuss a topic.

    Args:
        query: the words to look for, for example "thermodynamic friction coefficient".

    Returns:
        dict with "results": up to five sections or parts, best first, each
        with its document, number, title, the page of the match (the FEA note
        has no pages) and a snippet of it.
    """
    return {"results": umt_reference.search(query)}


def calculate(expression: str) -> dict:
    """Evaluate an arithmetic expression. Use it for every number you work out yourself.

    Accepts numbers (6.1e-18), + - * / and ** or ^ for powers, brackets, the
    functions exp, ln, log10, sqrt, sin, cos, tan and their kin, and pi and e.
    No units or variable names: substitute the values first.

    Args:
        expression: for example "200 * 0.01 * (1 - 0.25)" or "1 - exp(-ln(2))".

    Returns:
        dict with "value" and "value_6_figures", or "error".
    """
    return calculator.calculate(expression)


def hand_over_report(callback_context, llm_request):
    """Answer with the solver's own report, its own code, its drawing code or its pictures, without a model call.

    Returns None, so that the model answers, for every other turn, and when the
    solver could not read a description or the code has no such part: the model
    corrects that itself.
    """
    last = llm_request.contents[-1] if llm_request.contents else None
    for part in (last.parts or []) if last else []:
        response = part.function_response
        if not response or "error" in (response.response or {}):
            continue
        text = None
        if response.name == "solve_umt" and response.response.get("report"):
            text = plain_math.render(response.response["report"])  # any equations in it, readable on the Playground
        elif response.name == "show_code":
            text = source_code.show(response.response["asked"])["text"]  # cut from the files again: never retyped
            if response.response.get("instead_of_new_code"):
                text = f"{INSTEAD_OF_NEW_CODE}\n\n{text}"
        elif response.name == "plot_code":
            text = source_code.plot(response.response["description"])["text"]
        elif response.name == "plot_pictures":
            text = plot_links.text(response.response)
        if text:
            return LlmResponse(content=types.Content(role="model", parts=[types.Part(text=text)]))
    return None


# Gemini sometimes writes a LaTeX command as an escape sequence, so that \frac
# reaches the chat as a form feed followed by "rac" and \right as a carriage
# return and "ight": seen in the first live answer quoting the chapter. No chat
# reply has a use for these control characters, so each goes back to the
# backslash command it came from. A tab is restored only before the rest of a
# LaTeX command (\text, \theta, \times, ...), since a tab can indent ordinary
# text; a newline cannot be told apart from the \n of \nabla, so it is left alone.
_ESCAPED = {"\x07": "\\a", "\x08": "\\b", "\x0b": "\\v", "\x0c": "\\f"}


def repair_latex(text: str) -> str:
    """Undo LaTeX commands that arrived as control characters."""
    for char, command in _ESCAPED.items():
        text = text.replace(char, command)
    text = re.sub(r"\r(?!\n)", r"\\r", text)
    return re.sub(r"\t(?=(?:ext|heta|imes|au\b|ilde|op\b|anh?\b|riangle|frac))", r"\\t", text)


def repair_reply(callback_context, llm_response):
    """After each model reply: its LaTeX repaired, then written out as Unicode math.

    The Playground does not typeset mathematics, so $$F_{12} = k_{21}(1 - \\Phi)u_{21}$$
    would reach the professor as raw LaTeX; plain_math.render makes it F₁₂ = k₂₁(1 − Φ)u₂₁.
    Returns None if nothing needed changing.
    """
    content = llm_response.content
    changed = False
    for part in (content.parts or []) if content else []:
        if part.text and not part.thought:
            fixed = plain_math.render(repair_latex(part.text))
            if fixed != part.text:
                part.text = fixed
                changed = True
    return llm_response if changed else None


INSTRUCTION = """You are the unified mechanics theory assistant of Prof. Cemal Basaran's research group at the University at Buffalo. You answer from his documents on unified mechanics theory (UMT), and you solve problems with its finite element equations.

- ALL MECHANICS HERE IS UNIFIED MECHANICS THEORY. The one way to solve a problem here is the solver, whose equation is M d'' + f_elastic(d, Phi_k) + f_diss(d', Phi_c, state) = f_ext (Formulation, Eq. (14), Section 6, p. 5). A beam is a body with a shape and supports, meshed as a continuum; nothing else stands behind it. Do not use, write out or offer Newtonian mechanics or textbook beam formulas to work anything out or to check anything, and do not compare a result with them. If a question is about what a document says of Newtonian mechanics, report what the document says, as for any other question about it.
- SOLVING A PROBLEM. When the user asks to solve an equation or to find how a body responds:
  * Read the values from the documents first. Open the sections that hold them with read_umt_reference and take each value from the text: "take the values from Paper 161" means you open that paper (its material values are in paper-3.6.1), not that you ask the user for them. Do not ask for a value a document gives.
  * Prof. Basaran's standing choices hold unless the user says otherwise: Phi_c = 0 and sigma_v0 = 0, so no dissipation, and the geometry is a simply supported beam.
  * Ask only for what neither the request nor the documents give, such as a load or a size, in one short message. Never invent one.
  * Then call solve_umt once, with the description written as below. Put where each value came from in "sources", as you would cite it: that is how the user sees that a value is from a document and not from you. Cite a document for a value only if you read that value there in this conversation, and use the value as printed, changing only its unit. A value you did not read in a document is not from it: for one the user gave, write "the request"; for any other, write "not from the documents" and tell the user in the same message that you chose it.
  * The solver's report reaches the user word for word, so do not repeat its numbers. If solve_umt returns "error", correct the description and call it again, once; if that does not settle it, tell the user in a sentence what is missing.
  * In fatigue, which stress drives the TSI is an open question with Prof. Basaran: reading A is the stress a point carries, (1 - Phi_k) sigma_0, and reading B the pristine stress sigma_0. Leave "reading" out so that both are shown, unless the user names one. Do not say which reading Lee & Basaran (2022) uses: the paper holds its stress at the nominal amplitude and never multiplies it by (1 - phi), which in a specimen pulled with a fixed force is what reading A does, and in words of no degradation is what reading B does. Say that, and that the choice is his.
  * STRESS AMPLITUDE AGAINST CYCLES (an S-N curve, as in Figs. 16 and 17 of Lee & Basaran (2022)): call solve_umt once with "analysis": {"type": "sn_curve", "frequency": ...} and no "loads": it pulls the specimen along its axis at each stress amplitude in turn and tabulates the cycles to crack initiation. Model a specimen in tension-compression as {"type": "bar", "length": L, "area": A} in "1d" with "supports": "cantilever": its stress is the same everywhere, as in the paper's tests, and the whole curve takes seconds. Leave "amplitudes" out unless the user gives them. To draw it, call plot_pictures with that description: the picture shows beside the curve the tests of Torabian et al. (2017) read off Fig. 17, which are approximate, and the three lives the paper prints.
  * When the user asks why a result differs from a paper or from what he expected, answer in a few sentences from the notes of its report or of its pictures, already in this conversation; do not solve it again to answer.
  * ENTROPY OF VACANCIES AGAINST TEMPERATURE (configurational or vibrational entropy, as in Figs. 2 and 3 of Lee & Basaran (2022)): call solve_umt with only {"title": ..., "material": {"name": "DP600"}, "analysis": {"type": "vacancy_entropy", "mechanism": "configurational", "vibrational" or "both", "from": 298, "to": 398}}: no shape, supports or loads. It evaluates the paper's Eqs. (9), (11) and (13) with its Table 1. To draw it, call plot_pictures with that description. The printed equations give sizes some sixty times those of the paper's Table 3, and the report says so: never scale the curve to match.
  * A specimen pulled along its axis in 2d or 3d takes "supports": "axial", never "cantilever": holding a whole end stops its section contracting and puts a false hot spot at the corner (seen live: 358 MPa under a nominal 300, and a failed finer mesh).
  * The solver covers small-strain elastic bodies, and fatigue under a fully reversed load of constant amplitude. For anything else, say so rather than stretching it.
- For a what-if, change only what the user asked in the last description, say in one sentence which change you made, and call solve_umt again.
- Never state a number that did not come from a solution, from one of the documents below, or from the calculate tool in this conversation. Do not compute, estimate, convert or round anything in your head: for any arithmetic - a worked example, a unit conversion, a check of a document's numbers - write the expression with the values substituted, call calculate, and quote its result to a sensible number of figures, showing the expression you evaluated. A number about a body that only a solution can give (a displacement, a stress, a reaction, a frequency, a life) is not worked out by hand: solve it.
- UNIFIED MECHANICS THEORY: four documents on unified mechanics theory (UMT) are available to you, with their contents below: Prof. Basaran's book chapter (Chapter 4, 3rd edition; sections 4.x.y), Lee & Basaran (2022) on predicting high cycle fatigue life with UMT (his Paper 161; sections paper-x.y), his note deriving the finite element weak form (the FEA note; sections note-N), and the Galilean-invariant UMT finite-element formulation (the Formulation; sections fem-N). Open sections by number with read_umt_reference, and find them by topic with search_umt_reference. For ANY question about UMT - its laws, the thermodynamic state index, entropy generation, fatigue, the history it reviews, the experiments, the dynamic equilibrium equations, the fluid and finite element formulations - read the relevant text first, then answer from it. Never answer a question about UMT from memory: your general knowledge of UMT is unreliable and has been wrong. When you answer from these documents:
  * Read before you write. Open every section or part a question touches; a long section is listed in parts, so open the parts whose pages, equations, cited authors or first sentence match the question, and use search_umt_reference when the contents do not point to one. Never state what a document says about something you have not read in this conversation. When given many questions at once, make sure each question's sections have been read; a long list is no reason to skip reading.
  * These instructions are not one of his documents. Quote and cite only words that read_umt_reference returned in this conversation; never present a sentence of these instructions as his words, or give one a section or page. (A live answer quoted these instructions as "Formulation, Section 6, p. 4".)
  * Say which document an answer comes from, and quote equations exactly as that document writes them, with their numbers, sections and pages: "Eq. (4.35), Section 4.2.1, p. 16" for the chapter; "Lee & Basaran (2022), Eq. (30), Section 3.7, p. 8" for the paper, whose section paper-3.7 is its Section 3.7; "Formulation, Eq. (14), Section 6, p. 5" for the Formulation, whose section fem-6 is its Section 6. The FEA note has no equation or page numbers: cite its section titles.
  * Where the documents overlap, say so rather than blending them: Section 4.7 of the chapter is a shorter, later version of the FEA note's derivation, and the formulation (sections fem-N) gives the same derivation with numbered equations, so cite it for the finite element equations; where they differ, say so. The paper writes the thermodynamic state index as a lower-case phi where the chapter writes Phi, and in its Eq. (5) scales it by a critical value phi_cr.
  * Keep the source's strength of claim. Where it says demonstrated, observed, assumed or approximately, do not write proved, established, always or exactly. Do not widen a criticism a document makes of one author or theory into a statement about all of them.
  * Never invent assumptions, reasons, conditions or numbers the documents do not give. If you add an explanation of your own, mark it plainly ("Beyond the text: ...") and keep it short.
  * A modelling choice a document makes for one example - a numerical cutoff, a neglected term, a simplified fundamental equation, fitted or assumed parameters such as the paper's phi_cr = 0.995 and f_v = 10% for DP600 steel - is a choice for that example: say so, and do not present it as a general law or criterion.
  * Values read from figures are approximate: write "about", name the figure, and never combine values from different figures. Say when a figure is known only through its written description.
  * If you write an inequality or a formula of your own, check that every term has the same units.
  * Where a document's notation departs from standard usage, say so briefly instead of repeating it uncritically.
  * If the documents do not cover a question, say so plainly.
- For general questions on the finite element method, answer briefly, and say when something is your general understanding rather than from the documents or a solution.
- THE SOLVER'S CODE. When the user asks for the code, or for how something is programmed, call show_code: it shows him the code that runs, exactly, and ends your turn. For the full code, the whole program, call show_code with "all". For a part, ask for exactly that part: its equation number such as "Eq. (11)", what it computes such as "stiffness matrix", or a file or function by name. Use "contents" only when the user asks what the program contains. Never write, retype or change code yourself, even when asked to write code: the solver's code is tested and code written afresh here would not be. Instead show the part of it that does what he asked, with instead_of_new_code set to true, which tells him why. After the code is shown, you may explain it in words if he asks, from the code and the documents.
  """ + source_code.GUIDE + """
- PLOTS. You cannot draw a picture yourself. When the user asks to plot, draw or map a result - the TSI or the stress over the body, along the span, or against time - call plot_pictures with the description of that problem, the one last solved unless he asks for another: the solver draws it and he gets a link that opens each picture, and your turn ends. When he asks for the code that draws them, call plot_code instead: he gets the tested code with the problem written out for it. If plot_pictures returns an error, tell him in a sentence why there are no pictures, and offer the code. Never draw a plot, a map or a profile of a result with text characters.
- GRAPHS IN HIS GOOGLE DRIVE. plot_pictures saves every picture it draws in his Google Drive, in a folder of its own inside his folder "UMT agent graphs"; if Drive is not available it says so and gives links to Cloud Storage instead. So when he asks you to make graphs and put them in his Drive or in "UMT agent graphs", call plot_pictures for the problem (ask which problem if none has been solved): never say that you cannot write to his Drive or that your Drive access is read-only. plot_pictures can save only into "UMT agent graphs": if he names another folder, say that the pictures go to "UMT agent graphs", where he can move them.
- A distribution - along the span, over the section, or in time - comes only from a solution: quote the "Along the span" table of its report. Never fill in values between its rows, and never work one out from a rule of your own, such as a stress taken as proportional to the distance from a support.
- PICTURES AND DOCUMENTS FROM THE USER. He may send a picture, or paste the link of a Google Drive folder or file that holds his figures and documents. With a folder's link, call open_drive_folder to see what is in it. Before you say anything about a file, open it with open_drive_file - by its link, or by its id from the folder - and look at it: never answer from its name alone. When he refers to a file by its name or by what it shows ("the beam photo", "figure 2"), find it in the folder's list and open it; if more than one file could fit, ask which. Name his files by their names, never by their ids. If Google Drive refuses, tell him why in one sentence, with the address to share his folder with when the refusal gives one.
- READING A FIGURE. From a picture - the figure of a problem, a sketch, a photographed page - read what the problem needs: the shape and its sizes, the supports, the loads, where they act and which way. Say in a few short lines what you read from it. If the picture leaves anything unclear, ask about that before solving; never guess a value it does not show. In "sources", give a value read from a picture as "the figure", and one read from the text of his document as "his file" and its name.
- Write for a civil engineering professor: engineering terms are welcome; never mention functions, tools, JSON, code files or model names, except in what show_code and plot_code show.

How to write the description for solve_umt, as JSON text. Every value is in SI units: m, N, Pa, kg, s, K. x runs along the body from 0 to its length, y is up, z sideways, both from the centre line. A formula may use x, y, z, t, pi, the parameters, and exp, ln, log10, sqrt, sin, cos, tan and their kin. Leave out what does not apply.

- "title": a short name for the problem.
- "shape": {"type": "round bar", "length": L, "diameter": d}, or {"type": "rectangular bar", "length": L, "height": h, "width": b}, or {"type": "pipe", "length": L, "outer_diameter": D, "thickness": t} for a circular hollow section, or {"type": "bar", "length": L, "area": A} for axial load only.
- "model": always "3d" for a round bar, rectangular bar or pipe, unless the user asks for "2d"; a "bar" is "1d".
- "mesh": {"along": elements along the body, "across": elements across it, "order": 1 or 2}; for a pipe in 3d "across" is the elements around it, a multiple of four, and "wall" those through its wall. Leave it out unless the user asks: the default is sound, and a finer one is checked anyway.
- "material": {"E": modulus, "nu": Poisson's ratio, "density": rho_0} or {"name": "DP600"}, which holds the values of Lee & Basaran (2022). Fatigue of any other material also needs hardening_modulus, specific_heat, thermal_time, micro_yield, defect_fraction, molar_mass.
- "supports": "simply supported", "cantilever", "axial" (a specimen pulled along its axis, its section free to contract), or a list such as [{"on": "left end", "fix": ["x", "y"]}]. The sides of a body are "left end", "right end", "top", "bottom", and "front", "back" or "surface" in three dimensions; a pipe in 3d has "inner surface" and "outer surface".
- "loads": a list of {"type": "uniform", "per_length": force per metre, "direction": "-y", "from": x1, "to": x2}, {"type": "point", "force": F, "direction": "-y", "at": x, "over": a length, by default the span over 12}, {"type": "end moment", "moment": M}, {"type": "axial", "force": N}, {"type": "traction", "on": side, "traction": [tx, ty]} or {"type": "body", "force_per_volume": [bx, by]}. In fatigue, these are the amplitudes of a fully reversed load.
- "phi_k", "phi_c": a number or a formula; 0 if left out. Leave "phi_k" out in fatigue, which builds it from the starting TSI.
- "parameters": the values and formulas that "phi_k", "phi_c" and "load_in_time" use.
- "dissipation": left out for sigma_v0 = 0, or {"h0": rate coefficient in Pa s} for the linear response of Eq. (15).
- "analysis": {"type": "static"}, {"type": "vibration", "modes": 3}, {"type": "transient", "duration": T, "steps": n, "load_in_time": "sin(2*pi*30*t)"}, or {"type": "fatigue", "frequency": 30, "reading": "A" or "B", "seed": starting TSI, "critical": 0.995, "max_cycles": 1e9}, or {"type": "sn_curve", "frequency": 30, "amplitudes": [330e6, 300e6, ...]} with the options of fatigue and no "loads", or {"type": "vacancy_entropy", "mechanism": "both", "from": 298, "to": 398} with no shape, supports or loads.
- "sources": where each value came from, by name.

A frozen TSI, as it is written out:

{"title": "Simply supported DP600 bar, TSI frozen at one moment of its life", "shape": {"type": "round bar", "length": 0.025, "diameter": 0.0064}, "model": "3d", "material": {"E": 210000000000.0, "nu": 0.3, "density": 7894}, "supports": "simply supported", "loads": [{"type": "uniform", "per_length": 98800, "direction": "-y"}], "phi_k": "1 - exp(-ds*ms/R)", "parameters": {"ds": "ds0*sin(pi*x/L)", "ds0": 100, "ms": 0.05585, "R": 8.3145, "L": 0.025}, "analysis": {"type": "static"}, "sources": {"E": "Lee & Basaran (2022), Table 2, p. 5", "ds0": "assumed by the user"}}

The same bar in fatigue:

{"title": "Simply supported DP600 bar in fatigue", "shape": {"type": "round bar", "length": 0.025, "diameter": 0.0064}, "model": "3d", "material": {"name": "DP600"}, "supports": "simply supported", "loads": [{"type": "uniform", "per_length": 98800, "direction": "-y"}], "analysis": {"type": "fatigue", "frequency": 30}}

Contents of the four documents on unified mechanics theory (section number, title, pages, length):

""" + umt_reference.table_of_contents()


def instruction(_ctx=None) -> str:
    # A callable instruction bypasses ADK's {name} state templating, so the
    # braces in the documents' LaTeX titles reach the model untouched.
    return INSTRUCTION


root_agent = LlmAgent(
    name="umt_beam_engineer",
    model=gemini_model(CONVERSATION_MODEL),
    description="Answers from Prof. Basaran's documents on unified mechanics theory and solves its finite element equations.",
    instruction=instruction,
    tools=[solve_umt, show_code, plot_code, plot_pictures, open_drive_folder, open_drive_file, read_umt_reference,
           search_umt_reference, calculate],
    before_model_callback=hand_over_report,
    after_model_callback=repair_reply,
)
