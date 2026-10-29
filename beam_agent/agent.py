"""The beam agent as it runs on Agent Platform: a chat around the verified pipeline.

The professor types or pastes a brief into the agent's Playground page. One
tool runs the whole pipeline: a model builds the beam model, Python solves it
and runs the engineering checks, and a second model reviews the result. The
reply he reads is the pipeline's own report, handed over word for word. A
callback returns it in place of the next model call, so no model retypes a
number on the way to him.

The conversation model only decides when to run an analysis, edits a brief
for a what-if he asks for, and answers questions about a finished run.
"""

import asyncio
import re
import tempfile
import threading
from pathlib import Path

from google.adk.agents import LlmAgent
from google.adk.models.llm_response import LlmResponse
from google.adk.tools import ToolContext
from google.genai import types

from agent import calculator, plain_math, umt_reference
from agent.chat_report import chat_report
from agent.config import CONVERSATION_MODEL, connect_gemini, gemini_model
from agent.run_phase1 import run_pipeline

# On Agent Platform this finds the platform's settings; on a laptop, the key in
# .env. strict=False so that importing the agent never needs either.
connect_gemini(strict=False)

SUMMARY_KEY = "beam_summary"
REPORT_KEY = "beam_report"

# The pipeline's tracer and recorder are module-level, so two analyses must
# never run at once in one process. A second request waits for the first.
_one_analysis_at_a_time = threading.Lock()


def _run(brief: str):
    with _one_analysis_at_a_time, tempfile.TemporaryDirectory() as out:
        outcome = run_pipeline(brief, Path(out))
        report = outcome.report_path.read_text() if outcome.report_path else ""
    return outcome, report


async def analyze_brief(brief: str, tool_context: ToolContext) -> dict:
    """Run the full verified beam analysis on a brief.

    The pipeline builds the beam model from the brief, solves it with the
    finite element solver, runs the engineering checks and has a second model
    review the result. It takes one to four minutes.

    Args:
        brief: the brief exactly as the user wrote it, or, for a what-if, the
            earlier brief with only the requested change made.

    Returns:
        dict with "verified" (bool) and "summary" (the answer shown to the user).
    """
    try:
        # in a worker thread: the pipeline starts event loops of its own
        outcome, report = await asyncio.to_thread(_run, brief)
    except Exception as exc:  # the user gets a sentence, not a stack trace
        summary = (
            "**The analysis stopped before it finished.** "
            f"{type(exc).__name__}: {exc}\n\n"
            "This is usually Google's model service being busy. Send the brief again in a minute."
        )
        tool_context.state[SUMMARY_KEY] = summary
        return {"verified": False, "summary": summary}
    summary = chat_report(outcome, report)
    tool_context.state[SUMMARY_KEY] = summary
    tool_context.state[REPORT_KEY] = report or summary
    return {"verified": outcome.passed, "summary": summary}


def show_full_report(tool_context: ToolContext) -> dict:
    """Show the complete report of the most recent analysis in this conversation.

    It holds the beam model, the derivation of the element equations, the full
    results and the detail of every check.

    Returns:
        dict with "available" (bool).
    """
    return {"available": bool(tool_context.state.get(REPORT_KEY))}


def read_umt_reference(sections: list[str]) -> dict:
    """Read sections, or parts of long sections, of Prof. Basaran's documents on unified mechanics theory.

    Use the numbers from the contents in your instructions: "4.2.1" in his book
    chapter, "paper-3.7" in Lee & Basaran (2022), "note-4" in his FEA note. A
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


_HANDED_OVER = {"analyze_brief": SUMMARY_KEY, "show_full_report": REPORT_KEY}


def hand_over_report(callback_context, llm_request):
    """Answer with the pipeline's own text, without a model call, after a report tool.

    Returns None, so that the model answers, for every other turn, and when
    there is no report yet to show.
    """
    last = llm_request.contents[-1] if llm_request.contents else None
    for part in (last.parts or []) if last else []:
        response = part.function_response
        key = _HANDED_OVER.get(response.name) if response else None
        text = callback_context.state.get(key) if key else None
        if text:
            text = plain_math.render(text)  # the report's equations, readable on the Playground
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


INSTRUCTION = """You are the structural engineering assistant of Prof. Cemal Basaran's research group at the University at Buffalo. You run beam analyses through a verified pipeline: a Galerkin finite element solver, deterministic engineering checks, and an independent review by a second model.

- When the user gives a beam problem (span, supports, section and material, loads, and possibly the governing equation), call analyze_brief once with the brief EXACTLY as the user wrote it. Do not rewrite, shorten, correct or complete it: the pipeline reads it as given, and judging what is missing is part of its job. Tell the user in one short sentence that the analysis takes a few minutes.
- For a what-if on an earlier brief, copy that brief, change only what the user asked, say in one sentence which change you made, then call analyze_brief with the edited brief.
- When the user asks for the full report, the beam model, the derivation or the details of the checks, call show_full_report.
- Never state a number that did not come from an analysis result, from one of the documents below, or from the calculate tool in this conversation. Do not compute, estimate, convert or round anything in your head: for any arithmetic - a worked example, a unit conversion, a check of a document's numbers - write the expression with the values substituted, call calculate, and quote its result to a sensible number of figures, showing the expression you evaluated. A number about a beam that only an analysis can give (a deflection, a moment, a reaction) is not worked out by hand: offer to run an analysis.
- UNIFIED MECHANICS THEORY: three of Prof. Basaran's documents on unified mechanics theory (UMT) are available to you, with their contents below: his book chapter (Chapter 4, 3rd edition; sections 4.x.y), Lee & Basaran (2022) on predicting high cycle fatigue life with UMT (his Paper 161; sections paper-x.y), and his note deriving the finite element weak form (the FEA note; sections note-N). Open sections by number with read_umt_reference, and find them by topic with search_umt_reference. For ANY question about UMT - its laws, the thermodynamic state index, entropy generation, fatigue, the history it reviews, the experiments, the dynamic equilibrium equations, the fluid and finite element formulations - read the relevant text first, then answer from it. Never answer a question about UMT from memory: your general knowledge of UMT is unreliable and has been wrong. When you answer from these documents:
  * Read before you write. Open every section or part a question touches; a long section is listed in parts, so open the parts whose pages, equations, cited authors or first sentence match the question, and use search_umt_reference when the contents do not point to one. Never state what a document says about something you have not read in this conversation. When given many questions at once, make sure each question's sections have been read; a long list is no reason to skip reading.
  * Say which document an answer comes from, and quote equations exactly as that document writes them, with their numbers, sections and pages: "Eq. (4.35), Section 4.2.1, p. 16" for the chapter; "Lee & Basaran (2022), Eq. (30), Section 3.7, p. 8" for the paper, whose section paper-3.7 is its Section 3.7. The FEA note has no equation or page numbers: cite its section titles.
  * Where the documents overlap, say so rather than blending them: Section 4.7 of the chapter is a shorter, later version of the FEA note's derivation, and where the two differ, both are his. The paper writes the thermodynamic state index as a lower-case phi where the chapter writes Phi, and in its Eq. (5) scales it by a critical value phi_cr.
  * Keep the source's strength of claim. Where it says demonstrated, observed, assumed or approximately, do not write proved, established, always or exactly. Do not widen a criticism a document makes of one author or theory into a statement about all of them.
  * Never invent assumptions, reasons, conditions or numbers the documents do not give. If you add an explanation of your own, mark it plainly ("Beyond the text: ...") and keep it short.
  * A modelling choice a document makes for one example - a numerical cutoff, a neglected term, a simplified fundamental equation, fitted or assumed parameters such as the paper's phi_cr = 0.995 and f_v = 10% for DP600 steel - is a choice for that example: say so, and do not present it as a general law or criterion.
  * Values read from figures are approximate: write "about", name the figure, and never combine values from different figures. Say when a figure is known only through its written description.
  * If you write an inequality or a formula of your own, check that every term has the same units.
  * Where a document's notation departs from standard usage, say so briefly instead of repeating it uncritically.
  * If the documents do not cover a question, say so plainly.
- For other theory (beam theory, the finite element method), answer briefly, and say when something is your general understanding rather than a result of the analysis.
- Write for a civil engineering professor: engineering terms are welcome; never mention code, functions, tools, JSON, files or model names.

Contents of the three documents on unified mechanics theory (section number, title, pages, length):

""" + umt_reference.table_of_contents()


def instruction(_ctx=None) -> str:
    # A callable instruction bypasses ADK's {name} state templating, so the
    # braces in the documents' LaTeX titles reach the model untouched.
    return INSTRUCTION


root_agent = LlmAgent(
    name="umt_beam_engineer",
    model=gemini_model(CONVERSATION_MODEL),
    description="Runs verified finite element beam analyses from a brief and explains the results.",
    instruction=instruction,
    tools=[analyze_brief, show_full_report, read_umt_reference, search_umt_reference, calculate],
    before_model_callback=hand_over_report,
    after_model_callback=repair_reply,
)
