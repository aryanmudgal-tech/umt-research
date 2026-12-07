"""The terminal interface of the 3-D beam program: every value is asked for, units are read,
answers are saved and rerun, and the results are written."""

import csv
import json
import math

import pytest

from umt_beam.cli import Prompter, main, parameters, parse_number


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
                    return answer.pop(0) if answer else ""
                return answer
        return ""


def test_prompter_re_asks_until_the_value_is_valid():
    replies = iter(["-3", "abc", "2 cm"])
    q = Prompter(ask=lambda prompt: next(replies), say=lambda *a: None)
    assert q.positive("length", 1.0, "m") == pytest.approx(0.02)


def test_a_whole_session_asks_for_everything_and_writes_the_results(tmp_path):
    folder = tmp_path / "run"
    console = Console([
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
        ("time function:", "2"),  # ramp
        ("t_ramp", "0.5"),
        ("impulse convention", "1"),
        ("Analysis:", "1"),  # static
        ("Number of steps", "4"),
        ("Results folder", str(folder)),
        ("Run the analysis now", "y"),
    ])
    assert main([], ask=console.ask, say=console.say) == 0
    text = "\n".join(console.asked)
    for asked in ("Young's modulus", "Poisson's ratio", "Density", "Temperature", "Molar mass",
                  "Initial impulse index", "Initial stiffness index", "strength mu_j", "relaxation time",
                  "activation enthalpy", "strength G_l", "threshold r_l0", "saturation strain",
                  "Lattice viscosity", "Eddy-current viscosity", "Structural reaction power",
                  "Beam length", "width", "depth", "Element size", "Elements along",
                  "Monitor point x", "Duration", "Residual tolerance"):
        assert asked in text, asked
    for name in ("inputs.json", "history.csv", "summary.txt", "result.vtk", "peak.vtk",
                 "plots/displacement.png", "plots/energy.png", "plots/tsi.png", "plots/section.png",
                 "plots/deformed.png", "plots/reactions.png"):
        assert (folder / name).exists(), name
    config = json.loads((folder / "inputs.json").read_text())
    assert config["geometry"]["section"] == {"type": "rectangle", "width": 0.04, "depth": 0.08,
                                             "element_size": 0.04}
    assert config["loads"][0]["force"] == [0.0, -8000.0, 0.0]
    with open(folder / "history.csv") as handle:
        rows = list(csv.DictReader(handle))
    assert math.isclose(float(rows[-1]["support1_Fy"]), 8000.0, rel_tol=1e-8)
    assert "Energy balance" in (folder / "summary.txt").read_text()

    # the saved answers rerun without a single question and give the same history
    again = tmp_path / "again"
    asked = []
    assert main(["--input", str(folder / "inputs.json"), "--output", str(again)],
                ask=lambda p: asked.append(p) or "", say=lambda *a: None) == 0
    assert not asked
    with open(again / "history.csv") as handle:
        assert list(csv.DictReader(handle)) == rows


def test_inadmissible_material_is_explained():
    config = {"E0": 200e9, "nu": 0.3, "rho0": 7800, "temperature": 298, "T_ref": 298, "molar_mass": 0.05585,
              "phi_c0": 0, "phi_k0": 0, "relaxation": [{"name": "big", "strength": 9e10, "tau_ref": 1.0,
                                                        "enthalpy": 0, "exponent": 0}],
              "pinning": [], "micro": {"enabled": False}, "eta_lattice": 0, "eta_eddy": 0, "reaction_power": 0}
    with pytest.raises(ValueError, match="mu_b"):
        parameters(config)
