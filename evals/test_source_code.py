"""Offline tests for handing the solver's own code to the professor (agent/source_code.py).

What he receives must be the code that runs on the server, character for
character: a whole program he can rebuild and run, a file, an equation or a
function. Nothing here is written by a model. No API calls.
"""

import ast
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from agent import source_code as sc  # noqa: E402

PROBLEM = {
    "title": "DP600 bar",
    "shape": {"type": "round bar", "length": 0.025, "diameter": 0.0064},
    "material": {"name": "DP600"},
    "supports": "simply supported",
    "loads": [{"type": "uniform", "per_length": 98800, "direction": "-y"}],
    "analysis": {"type": "static"},
}


def blocks(text):
    """(path, code) for every file in a handed-over text, as it would be copied out of the chat."""
    return re.findall(r"^\*\*File `([^`]+)`[^\n]*\n\n```python\n(.*?)```$", text, re.M | re.S)


def test_every_file_of_the_program_exists_and_is_complete_python():
    for path, _ in sc.FILES:
        source = (REPO / path).read_text()
        compile(source, path, "exec")


def imported_files(path):
    """The files of this repository a file imports."""
    found = set()
    for node in ast.walk(ast.parse((REPO / path).read_text())):
        if isinstance(node, ast.ImportFrom) and node.module and node.module.split(".")[0] in ("tools", "agent"):
            for alias in node.names:
                as_module = REPO / (node.module.replace(".", "/") + f"/{alias.name}.py")
                found.add(str(as_module.relative_to(REPO)) if as_module.exists() else node.module.replace(".", "/") + ".py")
        elif isinstance(node, ast.Import):
            found |= {a.name.replace(".", "/") + ".py" for a in node.names if a.name.split(".")[0] in ("tools", "agent")}
    return found


def test_the_program_needs_nothing_from_this_repository_beyond_its_own_files():
    listed = {path for path, _ in sc.FILES}
    for path in listed:
        assert imported_files(path) <= listed, (path, imported_files(path) - listed)
    assert "tools/umt/fem.py" in listed and "scripts/solve_umt.py" in listed


def test_no_file_could_break_out_of_its_code_block():
    for path, _ in sc.FILES:
        assert "```" not in (REPO / path).read_text(), path


def test_the_contents_list_every_file_with_its_true_length():
    text = sc.show("contents")["text"]
    for path, _ in sc.FILES:
        lines = len((REPO / path).read_text().splitlines())
        assert f"| `{path}` | {lines} |" in text, path
    assert "Eq. (11)" in text and "Body.stiffness" in text


def test_the_full_code_is_every_file_character_for_character():
    out = sc.show("all")
    found = dict(blocks(out["text"]))
    assert list(found) == [path for path, _ in sc.FILES]
    for path, code in found.items():
        assert code == (REPO / path).read_text(), path
    assert out["files"] == [path for path, _ in sc.FILES]


def test_the_full_code_rebuilt_from_the_chat_text_solves_a_problem(tmp_path):
    for path, code in blocks(sc.show("all")["text"]):
        target = tmp_path / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(code)
    (tmp_path / "problem.json").write_text(json.dumps(PROBLEM))
    done = subprocess.run([sys.executable, "scripts/solve_umt.py", "problem.json"], cwd=tmp_path,
                          capture_output=True, text=True, timeout=120, env={"PATH": "/usr/bin:/bin"})
    assert done.returncode == 0, done.stderr[-1500:]
    assert "Checked" in done.stdout and "0.0324" in done.stdout


def test_the_full_code_says_how_to_run_it():
    text = sc.show("all")["text"]
    assert "pip install" in text and "numpy" in text and "scipy" in text
    assert f"matplotlib=={sc.MATPLOTLIB}" in text
    assert "python scripts/solve_umt.py problem.json" in text and "python scripts/plot_umt.py problem.json" in text


# ------------------------------------------------------------- the code that draws a problem


def test_the_matplotlib_named_is_the_one_the_drawing_code_was_tested_with():
    from importlib.metadata import version

    assert sc.MATPLOTLIB == version("matplotlib")


def test_the_drawing_code_comes_whole_with_the_problem_written_out():
    out = sc.plot(json.dumps(PROBLEM))
    assert out["files"] == ["scripts/plot_umt.py"]
    assert dict(blocks(out["text"])) == {"scripts/plot_umt.py": (REPO / "scripts/plot_umt.py").read_text()}
    written = re.search(r"\(problem\.json\):\n\n```text\n(.*?)\n```", out["text"], re.S).group(1)
    assert json.loads(written) == PROBLEM
    assert f"matplotlib=={sc.MATPLOTLIB}" in out["text"] and "python scripts/plot_umt.py problem.json" in out["text"]


def test_the_drawing_code_and_its_problem_copied_out_of_the_chat_draw_it(tmp_path):
    for path, code in blocks(sc.show("all")["text"]) + blocks(sc.plot(PROBLEM)["text"]):
        target = tmp_path / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(code)
    written = re.search(r"\(problem\.json\):\n\n```text\n(.*?)\n```", sc.plot(PROBLEM)["text"], re.S).group(1)
    (tmp_path / "problem.json").write_text(written)
    done = subprocess.run([sys.executable, "scripts/plot_umt.py", "problem.json"], cwd=tmp_path,
                          capture_output=True, text=True, timeout=300, env={"PATH": "/usr/bin:/bin"})
    assert done.returncode == 0, done.stderr[-1500:]
    assert "Checked" in done.stdout
    assert len(list((tmp_path / "plots").glob("*.png"))) == 4


@pytest.mark.parametrize("description", ["{not json", "[1, 2]", json.dumps({"title": "```python"})])
def test_a_description_that_cannot_be_written_out_is_not_handed_over(description):
    assert "error" in sc.plot(description)


def test_asked_for_plots_the_contents_point_at_the_drawing_code():
    assert sc.show("plots")["files"] == ["scripts/plot_umt.py"]


@pytest.mark.parametrize("asked", ["fem.py", "tools/umt/fem.py", "fem", "FEM.PY"])
def test_a_file_comes_back_whole(asked):
    out = sc.show(asked)
    assert out["files"] == ["tools/umt/fem.py"]
    assert dict(blocks(out["text"]))["tools/umt/fem.py"] == (REPO / "tools/umt/fem.py").read_text()


def function_blocks(text):
    return re.findall(r"^\*\*`([^`]+)` in `([^`]+)`, lines (\d+)-(\d+)[^\n]*\n\n```python\n(.*?)```$", text, re.M | re.S)


def exact_lines(path, first, last):
    return "\n".join((REPO / path).read_text().splitlines()[int(first) - 1 : int(last)]) + "\n"


@pytest.mark.parametrize("asked", ["Body.stiffness", "stiffness", "stiffness()", "fem.Body.stiffness"])
def test_a_function_comes_back_as_the_exact_lines_of_its_file(asked):
    found = function_blocks(sc.show(asked)["text"])
    assert [(name, path) for name, path, *_ in found] == [("Body.stiffness", "tools/umt/fem.py")]
    name, path, first, last, code = found[0]
    assert code == exact_lines(path, first, last)
    assert "K_k, Eq. (11)" in code


def test_a_class_comes_back_with_its_decorator():
    name, path, first, last, code = function_blocks(sc.show("Elastic")["text"])[0]
    assert code.startswith("@dataclass") and code == exact_lines(path, first, last)


def test_a_name_used_in_several_files_comes_back_from_each():
    found = function_blocks(sc.show("_odds")["text"])
    assert sorted(path for _, path, *_ in found) == ["tools/umt/entropy.py", "tools/umt/fatigue.py", "tools/umt/fatigue_beam.py"]


def test_a_function_named_like_its_file_can_be_asked_for_by_both_names():
    assert sc.show("fatigue.py")["files"] == ["tools/umt/fatigue.py"]
    found = function_blocks(sc.show("fatigue.fatigue")["text"])
    assert [name for name, *_ in found] == ["fatigue"]


@pytest.mark.parametrize("asked, names", [
    ("Eq. (11)", ["Body.stiffness"]),
    ("11", ["Body.stiffness"]),
    ("eq 9", ["Body.mass"]),
    ("Eq. (13)", ["Body.body_force", "Body.traction"]),
    ("Equation 14", ["static", "vibration", "transient"]),
])
def test_an_equation_comes_back_as_the_code_that_computes_it(asked, names):
    found = function_blocks(sc.show(asked)["text"])
    assert [name for name, *_ in found] == names
    for name, path, first, last, code in found:
        assert code == exact_lines(path, first, last)


@pytest.mark.parametrize("asked, names", [
    ("the stiffness matrix", ["Body.stiffness"]),
    ("mass matrix", ["Body.mass"]),
    ("Damping matrix", ["Body.damping"]),
    ("external force vector", ["Body.body_force", "Body.traction"]),
])
def test_a_part_can_be_asked_for_by_what_it_computes(asked, names):
    assert [name for name, *_ in function_blocks(sc.show(asked)["text"])] == names


def test_a_topic_can_give_a_whole_file():
    assert sc.show("shape functions")["files"] == ["tools/umt/elements.py"]


def test_every_topic_points_at_real_code():
    for topic, part in sc.TOPICS.items():
        assert "error" not in sc.show(part), topic


def test_the_guide_names_each_topic_and_where_it_is():
    for topic, part in sc.TOPICS.items():
        assert f"{topic}: {part}" in sc.GUIDE


def test_every_equation_in_the_map_points_at_real_code():
    for number, names in sc.EQUATIONS.items():
        for name in names:
            assert function_blocks(sc.show(name)["text"]), (number, name)


def test_something_that_is_not_in_the_code_says_what_can_be_asked_for():
    out = sc.show("the meaning of life")
    assert "error" in out and "contents" in out["error"] and "fem.py" in out["error"]
    assert "error" in sc.show("Eq. (99)")


def test_what_goes_back_to_the_model_is_small():
    # the model is told what was shown, not given the code to retype
    out = sc.show("all")
    assert len(json.dumps(sc.summary(out))) < 1000
