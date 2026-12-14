"""The terminal interface of the 3-D beam program: every value can be entered, the default path stays
short, units are read, answers are saved and rerun, and the results are written."""

import csv
import json
import math
import sys

import matplotlib
import pytest

from umt_beam import Prompter, main, parameters, parse_number


def test_numbers_with_prefixed_units():
    assert parse_number("200 GPa", "Pa") == 200e9
    assert parse_number("150mm", "m") == pytest.approx(0.15)
    assert parse_number("84.1 kJ/mol", "J/mol") == pytest.approx(84100)
    assert parse_number("-20 kN", "N") == -20000
    assert parse_number("2.5e-3", "s") == 2.5e-3
    with pytest.raises(ValueError):
        parse_number("200 GPa", "m")
    with pytest.raises(ValueError):
        parse_number("abc", "m")


class Console:
    """Answers prompts by matching their text (or the heading printed before them); Enter otherwise."""

    def __init__(self, rules):
        self.rules = rules
        self.heading = ""
        self.lines = []
        self.asked = []

    def say(self, text=""):
        self.lines.append(str(text))
        if not str(text).startswith("  "):
            self.heading = str(text)

    def ask(self, prompt):
        self.asked.append(prompt)
        for key, answer in self.rules:
            if key in prompt or (prompt.strip().startswith("choose") and key in self.heading):
                if isinstance(answer, list):
                    answer = answer.pop(0) if answer else ""
                return answer(self) if callable(answer) else answer
        return ""


def test_prompter_re_asks_until_the_value_is_valid():
    replies = iter(["-3", "abc", "2 cm"])
    q = Prompter(ask=lambda prompt: next(replies), say=lambda *a: None)
    assert q.positive("length", 1.0, "m") == pytest.approx(0.02)


def test_a_whole_session_asks_for_everything_and_writes_the_results(tmp_path, monkeypatch):
    # the plots are drawn without pyplot, so a Spyder or Jupyter session keeps its own plot backend
    monkeypatch.setitem(sys.modules, "matplotlib.pyplot", None)
    monkeypatch.setattr(matplotlib, "use", lambda *a, **k: pytest.fail("changed the plot backend"))
    folder = tmp_path / "run"
    console = Console([
        ("Material parameters:", "2"),  # every parameter, one question each
        ("Beam length", "0.8"),
        ("Cross-section", "1"),  # rectangle
        ("width (along z)", "40 mm"),
        ("depth (along y)", "80 mm"),
        ("Element size", "0.04"),
        ("Elements along", "4"),
        ("Number of relaxation branches", "1"),
        ("Number of pinning branches", "1"),
        ("Microplasticity", "n"),
        ("Supports:", "1"),  # cantilever
        ("Number of loads", "1"),
        ("  kind:", "1"),
        ("    Fy", "-8 kN"),
        ("Analysis:", "1"),  # static
        ("Number of steps", "4"),
        ("Run the analysis now", "y"),
    ])
    assert main(["--output", str(folder)], ask=console.ask, say=console.say) == 0
    text = "\n".join(console.asked)
    for asked in ("Young's modulus", "Poisson's ratio", "Density", "Temperature", "Molar mass",
                  "Initial impulse index", "Initial stiffness index", "strength mu_j", "relaxation time",
                  "activation enthalpy", "strength G_l", "threshold r_l0", "saturation strain",
                  "Lattice viscosity", "Eddy-current viscosity", "Structural reaction power",
                  "Beam length", "width", "depth", "Element size", "Elements along",
                  "Duration", "Change any of these"):
        assert asked in text, asked
    assert "time function" not in text  # a static load simply rises over the duration
    for name in ("inputs.json", "history.csv", "summary.txt", "result.vtk", "peak.vtk",
                 "plots/displacement.png", "plots/energy.png", "plots/tsi.png", "plots/section.png",
                 "plots/deformed.png", "plots/reactions.png"):
        assert (folder / name).exists(), name
    config = json.loads((folder / "inputs.json").read_text())
    assert config["geometry"]["section"] == {"type": "rectangle", "width": 0.04, "depth": 0.08,
                                             "element_size": 0.04}
    assert config["loads"][0]["force"] == [0.0, -8000.0, 0.0]
    assert config["loads"][0]["time"] == {"type": "ramp", "t_ramp": 1.0}
    assert len(config["material"]["relaxation"]) == 1 and config["material"]["micro"]["enabled"] is False
    assert "Temperature field" in text and config["material"]["thermal"]["enabled"] is False
    assert "thermal" not in config and "Surfaces:" not in text  # no surfaces asked without the field
    with open(folder / "history.csv") as handle:
        rows = list(csv.DictReader(handle))
    assert math.isclose(float(rows[-1]["support1_Fy"]), 8000.0, rel_tol=1e-8)
    text = (folder / "summary.txt").read_text()
    assert "Energy balance" in text and "of the energy dissipated" in text
    assert "isothermal" in text and "thermoelastic" in text

    # the saved answers rerun without a single question and give the same history
    again = tmp_path / "again"
    asked = []
    assert main(["--input", str(folder / "inputs.json"), "--output", str(again)],
                ask=lambda p: asked.append(p) or "", say=lambda *a: None) == 0
    assert not asked
    with open(again / "history.csv") as handle:
        assert list(csv.DictReader(handle)) == rows

    # run as a notebook cell runs it (Colab, Jupyter): no SystemExit shown as an exception at the end
    import runpy
    import types
    monkeypatch.setitem(sys.modules, "ipykernel", types.ModuleType("ipykernel"))
    monkeypatch.setattr(sys, "argv", ["umt_beam.py", "--input", str(folder / "inputs.json"),
                                      "--output", str(tmp_path / "cell")])
    runpy.run_path(sys.modules["umt_beam"].__file__, run_name="__main__")
    assert (tmp_path / "cell" / "history.csv").exists()


def row(console, label):
    """The number of the material-table row that carries label, in the latest table shown."""
    for line in reversed(console.lines):
        if label in line and line.split()[0].isdigit():
            return line.split()[0]
    raise AssertionError(label)


def test_the_default_path_is_short_and_the_table_changes_only_the_named_values(tmp_path):
    folder = tmp_path / "saved"
    console = Console([
        ("Numbers of the values to change", [
            "abc",  # refused, the table is shown again
            lambda c: " ".join(row(c, label) for label in
                               ("Number of pinning branches", "Young's modulus", "Number of relaxation")),
            ""]),
        ("Young's modulus", "210 GPa"),
        ("Number of relaxation branches", "4"),
        ("Number of pinning branches", "0"),
        ("Run the analysis now", "n"),
    ])
    assert main(["--output", str(folder)], ask=console.ask, say=console.say) == 0
    assert any("enter numbers from 1 to" in line for line in console.lines)
    config = json.loads((folder / "inputs.json").read_text())
    m = config["material"]
    assert m["E0"] == 210e9 and m["nu"] == 0.3 and m["pinning"] == []
    assert [b["name"] for b in m["relaxation"]][-2:] == ["cyclic relaxation", "relaxation 4"]
    assert parameters(m).E0 == 210e9
    assert config["output"] == {"monitor": [2.0, 0.0, 0.0], "folder": str(folder)}
    assert config["analysis"]["tangent"] == "modified" and config["analysis"]["tolerance"] == 1e-8
    # every question on the way, Enter for all but the edits: the new branch adds its four
    edits = 2 + 3 + 4  # two extra table prompts, three edited values, the new branch's fields
    assert len(console.asked) - edits <= 22, console.asked


def test_inadmissible_material_is_explained():
    config = {"E0": 200e9, "nu": 0.3, "rho0": 7800, "temperature": 298, "T_ref": 298, "molar_mass": 0.05585,
              "phi_c0": 0, "phi_k0": 0, "relaxation": [{"name": "big", "strength": 9e10, "tau_ref": 1.0,
                                                        "enthalpy": 0, "exponent": 0}],
              "pinning": [], "micro": {"enabled": False}, "eta_lattice": 0, "eta_eddy": 0, "reaction_power": 0}
    with pytest.raises(ValueError, match="mu_b"):
        parameters(config)


def test_a_dynamic_run_asks_each_load_for_its_time_function_and_hides_newmark(tmp_path):
    console = Console([("Analysis:", "2"), ("Run the analysis now", "n")])
    assert main(["--output", str(tmp_path)], ask=console.ask, say=console.say) == 0
    text = "\n".join(console.asked)
    assert "duration t_d" in text and "Newmark" not in text
    config = json.loads((tmp_path / "inputs.json").read_text())
    assert config["loads"][0]["time"] == {"type": "half_sine", "t_d": 1e-3}
    assert config["analysis"]["beta"] == 0.25 and config["analysis"]["gamma"] == 0.5

    console = Console([("Analysis:", "2"), ("Change any of these", "y"), ("Newmark beta", "0.3025"),
                       ("Newmark gamma", "0.6"), ("Run the analysis now", "n")])
    assert main(["--output", str(tmp_path)], ask=console.ask, say=console.say) == 0
    config = json.loads((tmp_path / "inputs.json").read_text())
    assert config["analysis"]["beta"] == 0.3025 and config["analysis"]["gamma"] == 0.6


def test_the_temperature_field_is_a_switch_in_the_table_and_asks_for_its_surfaces(tmp_path):
    console = Console([
        ("Numbers of the values to change", [lambda c: row(c, "Temperature field"),
                                             lambda c: row(c, "thermal conductivity"), ""]),
        ("Temperature field", "y"),
        ("specific heat", "460"),
        ("thermal conductivity", "45"),
        ("thermal expansion", "11.5e-6"),
        ("Surfaces:", "2"),  # convection
        ("Fourier entropy of the temperature gradients", "2"),  # vibration
        ("Heat transfer coefficient", "25"),
        ("Run the analysis now", "n"),
    ])
    assert main(["--output", str(tmp_path)], ask=console.ask, say=console.say) == 0
    config = json.loads((tmp_path / "inputs.json").read_text())
    assert config["material"]["thermal"] == {"enabled": True, "specific_heat": 460.0, "conductivity": 45.0,
                                             "expansion": 11.5e-6}
    assert config["thermal"] == {"surfaces": "convection", "h": 25.0, "fourier_to_phi_c": "vibration"}
    assert parameters(config["material"]).thermal.conductivity == 45.0
    # the rows for its values appear only once it is on
    shown = [line for line in console.lines if "thermal expansion" in line and line.split()[0].isdigit()]
    assert shown and all("1.15e-05" in line for line in shown)


def test_the_structural_reaction_is_a_switch_that_asks_for_its_four_values(tmp_path):
    def row(console):
        return next(line.split()[0] for line in reversed(console.lines)
                    if "Structural reaction with its own" in line and line.split()[0].isdigit())
    console = Console([
        ("Numbers of the values to change", [row, ""]),
        ("Structural reaction with its own chemical energy", "y"),
        ("Driving force G", "2e6"),
        ("Curvature H", "1e6"),
        ("Kinetic coefficient L", "3e-7"),
        ("Initial progress", "0.1"),
        ("Run the analysis now", "n"),
    ])
    assert main(["--output", str(tmp_path)], ask=console.ask, say=console.say) == 0
    config = json.loads((tmp_path / "inputs.json").read_text())
    assert config["material"]["reaction"] == {"enabled": True, "driving_force": 2e6, "curvature": 1e6,
                                              "mobility": 3e-7, "progress0": 0.1}
    assert parameters(config["material"]).reaction.mobility == 3e-7
