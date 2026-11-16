"""The solver's own code, handed to the professor exactly as it runs on the server.

He may ask for the whole program, one file, the code behind an equation of the
formulation, or one function or class by name. Every piece is cut from the files
themselves, a function by the lines Python's own parser gives for it, so what he
reads is what runs: no model writes or retypes code. Asked to write new code, the
agent offers this instead, because code written afresh in a chat has never been
tested.

show() returns the text for the chat and the files it came from; plot() the code
that draws a problem, with that problem written out for it. summary() is all the
conversation model is told: it never holds the code, so it cannot retype it.
"""

import ast
import json
import re
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# The program in the order it is built up, with what each file does.
FILES = (
    ("tools/__init__.py", "empty: makes tools a package"),
    ("tools/umt/__init__.py", "empty: makes tools/umt a package"),
    ("tools/umt/elements.py", "the elements: shape functions N and Gauss points of lines, quadrilaterals and hexahedra"),
    ("tools/umt/mesh.py", "the fixed reference mesh: bars, rectangles, boxes, round bars, or any nodes and elements"),
    ("tools/umt/fem.py", "the finite element equations of the formulation, Eqs. (9)-(21): mass, stiffness, damping, "
                         "forces, and the static, vibration and time solutions of Eq. (14)"),
    ("tools/umt/entropy.py", "the entropy generation of Lee & Basaran (2022) at one material point"),
    ("tools/umt/fatigue_beam.py", "the fibre-section fatigue model; the finite element fatigue takes its micro-plastic "
                                  "work and fitted starting TSI from here"),
    ("tools/umt/fatigue.py", "fatigue on the finite element equations: the TSI of every point driven by the entropy "
                             "of Lee & Basaran (2022)"),
    ("tools/umt/vacancy_entropy.py", "the configurational and vibrational entropy of vacancies against temperature, "
                                     "Lee & Basaran (2022) Eqs. (9), (11) and (13)"),
    ("tools/umt/fatigue_tests.py", "the DP600 fatigue tests read off Lee & Basaran (2022), Fig. 17, to stand beside an "
                                   "S-N curve"),
    ("tools/umt/problem.py", "one problem from its description to a checked report"),
    ("scripts/solve_umt.py", "runs a description saved in a file"),
    ("scripts/plot_umt.py", "draws the TSI and the stress of a problem as pictures; needs matplotlib as well"),
)
PLOTTING = "scripts/plot_umt.py"
# The version the drawing code was tested with, which the server draws with too (beam_agent/requirements.txt);
# a test holds it to the one installed where the tests run.
MATPLOTLIB = "3.11.1"

# Where each numbered equation of the formulation is computed.
EQUATIONS = {
    "9": ("Body.mass",),
    "10": ("Body.elastic_force",),
    "11": ("Body.stiffness",),
    "12": ("Body.dissipative_force",),
    "13": ("Body.body_force", "Body.traction"),
    "14": ("static", "vibration", "transient"),
    "15": ("Body.damping",),
    "16": ("Body.damping",),
    "17": ("transient",),
    "18": ("transient",),
    "21": ("KineticSource", "transient"),
}

# What a request names, mapped to the part that computes it. A live test asked for "the code
# that computes the stiffness matrix", and the model, not knowing where it was, showed the contents.
TOPICS = {
    "mass matrix": "Eq. (9)",
    "elastic force": "Eq. (10)",
    "stiffness matrix": "Eq. (11)",
    "dissipative force": "Eq. (12)",
    "external force vector": "Eq. (13)",
    "load vector": "Eq. (13)",
    "equilibrium equation": "Eq. (14)",
    "damping matrix": "Eq. (16)",
    "energy balance": "Eq. (18)",
    "kinetic tsi evolution": "Eq. (21)",
    "shape functions": "elements.py",
    "mesh": "mesh.py",
    "simple support": "simply_supported",
    "natural frequencies": "vibration",
    "time stepping": "transient",
    "fatigue": "fatigue.py",
    "entropy generation": "entropy.py",
    "problem description and report": "problem.py",
    "plots": "plot_umt.py",
}
GUIDE = "Parts of the code by what they compute: " + "; ".join(f"{topic}: {part}" for topic, part in TOPICS.items()) + "."

_WHOLE = {"all", "full", "full code", "the full code", "whole", "whole program", "the whole program", "everything",
          "program", "the program", "code", "the code"}
_CONTENTS = {"contents", "list", "files", "index", "overview", "table of contents"}
_EQUATION = re.compile(r"(?:eq(?:uation)?s?\.?\s*)?\(?(\d{1,2})\)?")
_EXAMPLE = """{
  "title": "DP600 bar",
  "shape": {"type": "round bar", "length": 0.025, "diameter": 0.0064},
  "material": {"name": "DP600"},
  "supports": "simply supported",
  "loads": [{"type": "uniform", "per_length": 98800, "direction": "-y"}],
  "analysis": {"type": "static"}
}"""


def _text(path):
    return (ROOT / path).read_text()


def _lines(path):
    return len(_text(path).splitlines())


@lru_cache(maxsize=None)
def _definitions():
    """(name, path, first line, last line) of every function and class, and every method as Class.method."""
    found = []
    for path, _ in FILES:
        tree = ast.parse(_text(path))
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                found.append(_span(node.name, path, node))
                if isinstance(node, ast.ClassDef):
                    found += [_span(f"{node.name}.{child.name}", path, child) for child in node.body
                              if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef))]
    return tuple(found)


def _span(name, path, node):
    first = min([node.lineno] + [d.lineno for d in node.decorator_list])
    return name, path, first, node.end_lineno


def _equations_of(name):
    return [number for number, names in EQUATIONS.items() if name in names]


def _file_block(path, description):
    return f"**File `{path}`** ({_lines(path)} lines): {description}\n\n```python\n{_text(path)}```"


def _definition_block(name, path, first, last):
    numbers = _equations_of(name)
    which = (": Eq. (" + "), Eq. (".join(numbers) + ")") if numbers else ""
    code = "\n".join(_text(path).splitlines()[first - 1 : last]) + "\n"
    return f"**`{name}` in `{path}`, lines {first}-{last}**{which}\n\n```python\n{code}```"


def _versions():
    import numpy
    import scipy

    return numpy.__version__, scipy.__version__


def _contents():
    numpy_version, scipy_version = _versions()
    total = sum(_lines(path) for path, _ in FILES)
    lines = [
        f"**The UMT finite element program**: {len(FILES)} files, {total:,} lines of Python, exactly as it runs on "
        f"the server. It needs Python 3.12 with numpy {numpy_version} and scipy {scipy_version}, the versions it was "
        "tested with.",
        "",
        "| File | Lines | What it does |",
        "|---|---|---|",
    ]
    lines += [f"| `{path}` | {_lines(path)} | {description} |" for path, description in FILES]
    lines += ["", "**Where each equation of the formulation is computed**", "", "| Equation | Code |", "|---|---|"]
    where = {name: path for name, path, _, _ in _definitions()}
    for number, names in EQUATIONS.items():
        lines.append(f"| Eq. ({number}) | " + ", ".join(f"`{n}` in `{where[n]}`" for n in names) + " |")
    lines += ["", "You can ask for the whole program, one file, the code of one equation, or one function by its name."]
    return "\n".join(lines)


def _whole():
    numpy_version, scipy_version = _versions()
    total = sum(_lines(path) for path, _ in FILES)
    head = [
        f"**The full code of the UMT finite element program**: {len(FILES)} files, {total:,} lines, exactly as it "
        "runs on the server.",
        "",
        f"To run it: install Python 3.12, then `pip install numpy=={numpy_version} scipy=={scipy_version} "
        f"matplotlib=={MATPLOTLIB}`. Save each file below under its path, keeping the folders. Write a problem in a "
        "file problem.json, for example",
        "",
        "```text\n" + _EXAMPLE + "\n```",
        "",
        "and, from the folder that holds tools and scripts, run",
        "",
        "```text\npython scripts/solve_umt.py problem.json\n```",
        "",
        "or, to draw its TSI and stress as well, `python scripts/plot_umt.py problem.json`, which saves the pictures "
        "in a folder named plots. Every option a description can have is listed at the top of tools/umt/problem.py.",
    ]
    return "\n".join(head) + "\n\n" + "\n\n".join(_file_block(path, description) for path, description in FILES)


def _file_named(asked):
    for path, description in FILES:
        name = path.rsplit("/", 1)[-1]
        if asked in (path.lower(), name.lower(), name.lower().removesuffix(".py")) and name != "__init__.py":
            return path, description
    return None


def show(asked):
    """{"text", "files", "what"} for what the professor asked for, or {"error"} saying what can be asked."""
    wanted = str(asked).strip().strip("`").strip().removesuffix("()")
    lower = wanted.lower()
    if lower.removeprefix("the ") in TOPICS:
        return show(TOPICS[lower.removeprefix("the ")])
    if lower in _CONTENTS:
        return {"text": _contents(), "files": [], "what": "the contents of the program"}
    if lower in _WHOLE:
        return {"text": _whole(), "files": [path for path, _ in FILES], "what": "the full code"}
    equation = _EQUATION.fullmatch(lower)
    if equation:
        names = EQUATIONS.get(equation.group(1))
        if not names:
            return {"error": f"no code computes Eq. ({equation.group(1)}) on its own; the equations with code are "
                             + ", ".join(f"({n})" for n in EQUATIONS)}
        found = [d for name in names for d in _definitions() if d[0] == name]
        return {"text": "\n\n".join(_definition_block(*d) for d in found), "files": sorted({d[1] for d in found}),
                "what": f"the code of Eq. ({equation.group(1)})"}
    whole_file = _file_named(lower)
    if whole_file:
        return {"text": _file_block(*whole_file), "files": [whole_file[0]], "what": f"the file {whole_file[0]}"}
    restrict, name = None, wanted
    first, _, rest = wanted.partition(".")
    if rest and _file_named(first.lower()):
        restrict, name = _file_named(first.lower())[0], rest
    found = [
        d for d in _definitions()
        if (restrict is None or d[1] == restrict) and (d[0] == name or ("." not in name and d[0].split(".")[-1] == name))
    ]
    if not found:
        files = ", ".join(path.rsplit("/", 1)[-1] for path, _ in FILES if not path.endswith("__init__.py"))
        return {"error": f"nothing in the code is called {wanted!r}. Ask for the contents, the full code, a file "
                         f"({files}), an equation by number, or a function or class by its name."}
    return {"text": "\n\n".join(_definition_block(*d) for d in found), "files": sorted({d[1] for d in found}),
            "what": ", ".join(d[0] for d in found)}


def plot(description):
    """{"text", "files", "what"}: the drawing code with one problem written out for it, or {"error"}.

    The Playground shows no pictures, so the professor draws them on his computer:
    the problem is the description the agent solved, and the code is the file itself.
    """
    try:
        described = json.loads(description) if isinstance(description, str) else description
    except json.JSONDecodeError as exc:
        return {"error": f"the description could not be read: {exc}"}
    if not isinstance(described, dict):
        return {"error": "the description must be a set of named values"}
    written = json.dumps(described, indent=2, ensure_ascii=False)
    if "```" in written:
        return {"error": "a description cannot hold three backquotes in a row"}
    numpy_version, scipy_version = _versions()
    head = [
        "**Code that draws this problem**: the TSI and the stress over the body and along the span, and in fatigue "
        "the largest TSI against cycles and seconds. This chat cannot show pictures, so the code below draws them "
        "on your computer, after solving the problem again with the same solver and the same checks.",
        "",
        "1. It runs with the program: if you do not have the program yet, ask for the full code. Save the file "
        f"below as {PLOTTING}, beside scripts/solve_umt.py.",
        f"2. Install the libraries: `pip install numpy=={numpy_version} scipy=={scipy_version} matplotlib=={MATPLOTLIB}`.",
        "3. Save the problem below as problem.json, in the folder that holds tools and scripts.",
        f"4. From that folder, run `python {PLOTTING} problem.json`. It prints the report and saves the pictures "
        "as PNG files in a folder named plots.",
        "",
        "**The problem, as the solver reads it** (problem.json):",
        "",
        "```text\n" + written + "\n```",
    ]
    return {"text": "\n".join(head) + "\n\n" + _file_block(PLOTTING, dict(FILES)[PLOTTING]), "files": [PLOTTING],
            "what": "the code that draws the problem, with the problem"}


def summary(out):
    """What the conversation model is told about a hand-over: never the code itself."""
    if "error" in out:
        return {"error": out["error"]}
    return {"shown": out["what"], "files": out["files"], "lines": out["text"].count("\n") + 1}
