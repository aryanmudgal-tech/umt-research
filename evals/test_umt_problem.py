"""Offline tests for solving a problem described in words and numbers (tools/umt/problem.py).

The description is what the conversation model writes after reading the values
from the documents, so a bad one must come back as a sentence it can act on, and
no result may reach the professor without its checks. No API calls.
"""

import json
import math
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.umt import problem as P  # noqa: E402

D, L = 0.0064, 0.025
AREA = math.pi * D**2 / 4
MODULUS = math.pi * D**3 / 32


def beam(**changes):
    described = {
        "title": "DP600 bar",
        "shape": {"type": "round bar", "length": L, "diameter": D},
        "material": {"E": 210e9, "nu": 0.3, "density": 7894},
        "supports": "simply supported",
        "loads": [{"type": "uniform", "per_length": 98800, "direction": "-y"}],
        "analysis": {"type": "static"},
    }
    described.update(changes)
    return described


def value(result, name):
    return next(r["value"] for r in result["results"] if r["name"] == name)


def check(result, name):
    return next(c for c in result["checks"] if c["name"] == name)


# ------------------------------------------------------------- static


def test_a_simply_supported_bar_with_no_tsi_solves_and_passes_its_checks():
    out = P.solve(beam())
    assert "error" not in out
    assert out["passed"] is True
    assert value(out, "midspan displacement") == pytest.approx(3.24e-5, rel=0.01)
    assert all(c["status"] in ("pass", "skipped") for c in out["checks"])


def test_the_reactions_are_half_the_load_each():
    out = P.solve(beam())
    assert value(out, "left reaction") == pytest.approx(98800 * L / 2, rel=1e-6)
    assert value(out, "right reaction") == pytest.approx(98800 * L / 2, rel=1e-6)


def test_a_description_may_be_given_as_text():
    assert P.solve(json.dumps(beam()))["passed"] is True


def test_a_uniform_tsi_softens_the_bar_by_one_minus_phi():
    base = value(P.solve(beam()), "midspan displacement")
    worn = value(P.solve(beam(phi_k=0.2)), "midspan displacement")
    assert worn == pytest.approx(base / 0.8, rel=1e-9)


def test_a_tsi_field_is_written_as_the_formulas_of_the_documents():
    out = P.solve(beam(
        phi_k="1 - exp(-ds*ms/R)",
        parameters={"ds": "ds0*sin(pi*x/L)", "ds0": 100.0, "ms": 0.05585, "R": 8.3145, "L": L},
    ))
    assert out["passed"] is True
    assert value(out, "largest structural TSI") == pytest.approx(1 - math.exp(-100 * 0.05585 / 8.3145), rel=0.01)
    base = value(P.solve(beam()), "midspan displacement")
    assert base < value(out, "midspan displacement") < base / math.exp(-100 * 0.05585 / 8.3145)


def test_the_report_says_what_was_solved_with_what_values_from_where():
    out = P.solve(beam(sources={"E": "Lee & Basaran (2022), Table 2, p. 5"}))
    report = out["report"]
    assert "Formulation, Eq. (14)" in report
    assert "Lee & Basaran (2022), Table 2, p. 5" in report
    assert "Φc = 0" in report and "σv,0 = 0" in report
    assert "0.0324" in report  # mm
    assert "Checks" in report


def test_a_value_says_where_it_came_from():
    report = P.solve(beam(sources={"E": "Lee & Basaran (2022), Table 2, p. 7"}))["report"]
    assert "| Elastic modulus E | 210 GPa | Lee & Basaran (2022), Table 2, p. 7 |" in report
    assert "| Length | 25 mm | the request |" in report


def test_the_values_of_a_named_material_name_their_place_in_the_paper():
    report = P.solve(beam(material={"name": "DP600"}, analysis={**FATIGUE, "reading": "B"}))["report"]
    assert "| Elastic modulus E | 210 GPa | Lee & Basaran (2022), Table 2 |" in report
    assert "| Micro yield stress | 260 MPa | Lee & Basaran (2022), Table 2 |" in report
    assert "| Molar mass | 0.05585 kg/mol | Lee & Basaran (2022), Table 1 |" in report
    assert "| Defect fraction fv | 0.1 | Lee & Basaran (2022), Section 3.6.1 |" in report


def test_a_value_changed_on_a_named_material_is_not_credited_to_the_paper():
    report = P.solve(beam(material={"name": "DP600", "density": 7750}))["report"]
    assert "| Density ρ₀ | 7750 kg/m³ | the request |" in report


def test_the_numbers_with_a_cited_source_are_listed_for_checking():
    described = beam(
        phi_k="1 - exp(-ds*ms/R)",
        parameters={"ds": "ds0*sin(pi*x/L)", "ds0": 100.0, "ms": 0.05585, "R": 8.3145, "L": L},
        sources={"E": "A", "ms": "B", "ds": "C", "absent": "D"},
    )
    assert P.cited_values(described) == [("E", 210e9, "A"), ("ms", 0.05585, "B")]


def test_a_formula_in_the_report_cannot_turn_into_emphasis():
    report = P.solve(beam(phi_k="ds*ms/R", parameters={"ds": "ds0*sin(pi*x/L)**2", "ds0": 1.0, "ms": 0.05, "R": 8.3, "L": L}))["report"]
    formulas = [line for line in report.splitlines() if line.startswith(("| Φk", "| ds "))]
    assert len(formulas) == 2 and not any("*" in line for line in formulas)
    assert "ds0·sin(pi·x/L)^2" in report


def test_a_fatigue_report_lists_the_entropy_values_it_used():
    report = P.solve(beam(material={"name": "DP600"}, analysis={**FATIGUE, "reading": "B"}))["report"]
    assert "| Micro yield stress | 260 MPa |" in report
    assert "| Defect fraction fv | 0.1 |" in report


def test_the_report_says_the_second_model_review_was_not_done():
    out = P.solve(beam())
    review = check(out, "independent review by a second model")
    assert review["status"] == "skipped"
    assert "SKIPPED" in out["report"]


@pytest.mark.parametrize("word", ["Newton", "Euler", "Bernoulli", "Timoshenko", "beam theory", "classical"])
def test_the_report_refers_to_no_other_mechanics(word):
    out = P.solve(beam())
    assert word.lower() not in out["report"].lower()


@pytest.mark.parametrize("model, tolerance", [("2d", 0.01), ("3d", 0.04)])
def test_the_same_bar_in_two_and_three_dimensions_agrees(model, tolerance):
    out = P.solve(beam(model=model))
    assert out["passed"] is True
    assert value(out, "midspan displacement") == pytest.approx(3.24e-5, rel=tolerance)


def test_a_rectangular_bar_and_a_named_material():
    out = P.solve(beam(
        shape={"type": "rectangular bar", "length": 1.0, "height": 0.1, "width": 0.05},
        material={"name": "DP600"},
        loads=[{"type": "uniform", "per_length": 1000, "direction": "-y"}],
    ))
    assert out["passed"] is True
    inertia = 0.05 * 0.1**3 / 12
    assert value(out, "midspan displacement") == pytest.approx(5 * 1000 / (384 * 210e9 * inertia), rel=0.03)


def test_an_axial_bar_needs_no_bending_model():
    out = P.solve({
        "title": "pull",
        "shape": {"type": "bar", "length": 0.5, "area": 3e-4},
        "material": {"E": 210e9, "density": 7894},
        "supports": [{"on": "left end", "fix": ["x"]}],
        "loads": [{"type": "axial", "force": 1e4}],
        "analysis": {"type": "static"},
    })
    assert out["passed"] is True
    assert value(out, "largest displacement") == pytest.approx(1e4 * 0.5 / (210e9 * 3e-4), rel=1e-9)


def test_a_point_load_at_midspan_acts_over_a_short_length_and_balances():
    out = P.solve(beam(loads=[{"type": "point", "force": 2000, "direction": "-y", "at": L / 2}]))
    assert out["passed"] is True
    assert value(out, "left reaction") == pytest.approx(1000, rel=1e-3)
    assert value(out, "right reaction") == pytest.approx(1000, rel=1e-3)


def test_end_moments_give_the_nominal_stress():
    out = P.solve(beam(loads=[{"type": "end moment", "moment": 300e6 * MODULUS}]))
    assert out["passed"] is True
    assert value(out, "largest pristine stress") == pytest.approx(300e6, rel=0.01)


def test_a_cantilever_is_held_at_its_left_end():
    out = P.solve(beam(supports="cantilever"))
    assert out["passed"] is True
    assert value(out, "largest displacement") > value(P.solve(beam()), "largest displacement")


def test_a_singular_stress_at_a_clamped_end_is_called_that_and_read_away_from_it():
    out = P.solve(beam(supports="cantilever"))
    assert value(out, "largest pristine stress away from the supports") < value(out, "largest pristine stress")
    assert "singular" in " ".join(out["notes"])


def test_a_point_load_shorter_than_the_mesh_can_show_is_refused():
    out = P.solve(beam(loads=[{"type": "point", "force": 2000, "at": L / 2, "over": L / 1000}]))
    assert "two elements" in out["error"]


def test_a_load_on_a_named_side_acts_as_a_traction():
    out = P.solve(beam(
        shape={"type": "rectangular bar", "length": 1.0, "height": 0.1, "width": 0.05},
        loads=[{"type": "traction", "on": "top", "traction": [0.0, -1e5]}],
    ))
    assert value(out, "left reaction") == pytest.approx(1e5 * 1.0 * 0.05 / 2, rel=1e-6)


def test_the_mesh_check_compares_a_finer_mesh():
    check_ = check(P.solve(beam()), "finer mesh")
    assert check_["status"] == "pass"
    assert "%" in check_["detail"]


def test_a_mesh_too_coarse_to_trust_fails_its_check():
    out = P.solve(beam(mesh={"along": 2, "across": 2, "order": 1}))
    assert check(out, "finer mesh")["status"] == "fail"
    assert out["passed"] is False
    assert "NOT VERIFIED" in out["report"]


# ------------------------------------------------------------- vibration and time


def test_the_natural_frequencies_fall_with_the_structural_tsi():
    pristine = P.solve(beam(analysis={"type": "vibration", "modes": 2}))
    worn = P.solve(beam(phi_k=0.36, analysis={"type": "vibration", "modes": 2}))
    assert pristine["passed"] is True
    assert value(worn, "frequency 1") == pytest.approx(0.8 * value(pristine, "frequency 1"), rel=1e-9)


def test_a_time_history_passes_the_energy_balance_of_eq_18():
    out = P.solve(beam(
        loads=[{"type": "uniform", "per_length": 1000, "direction": "-y"}],
        phi_k="0.1 + 4e3*t",
        analysis={"type": "transient", "duration": 1e-5, "steps": 20, "load_in_time": "sin(2*pi*3000*t)"},
    ))
    assert out["passed"] is True
    assert check(out, "energy balance, Eq. (18)")["status"] == "pass"


def test_dissipation_can_be_switched_on_with_a_linear_response():
    out = P.solve(beam(
        phi_c=0.2,
        dissipation={"h0": 1e4},
        analysis={"type": "transient", "duration": 1e-5, "steps": 20},
        loads=[{"type": "uniform", "per_length": 1000, "direction": "-y"}],
    ))
    assert out["passed"] is True
    assert "Eq. (17)" in out["report"]
    assert value(out, "energy dissipated") > 0


# ------------------------------------------------------------- fatigue


FATIGUE = {"type": "fatigue", "frequency": 30}


def test_fatigue_shows_both_readings_unless_told_which():
    out = P.solve(beam(material={"name": "DP600"}, analysis=FATIGUE))
    assert out["passed"] is True
    assert value(out, "cycles to crack initiation, reading B") == pytest.approx(1.8e5, rel=0.05)
    assert value(out, "cycles to crack initiation, reading A") is None
    assert "(1 − Φk)σ₀" in out["report"] and "σ₀" in out["report"]


def test_fatigue_says_how_strongly_the_life_answers_to_the_stress():
    out = P.solve(beam(material={"name": "DP600"}, analysis={**FATIGUE, "reading": "B"}))
    assert any("1% more stress takes about" in note for note in out["notes"])


def test_fatigue_can_be_told_which_reading():
    out = P.solve(beam(material={"name": "DP600"}, analysis={**FATIGUE, "reading": "B"}))
    names = [r["name"] for r in out["results"]]
    assert "cycles to crack initiation, reading B" in names
    assert "cycles to crack initiation, reading A" not in names


def test_fatigue_needs_the_values_of_the_entropy_model():
    out = P.solve(beam(analysis=FATIGUE))
    assert "micro_yield" in out["error"]


def test_a_fatigue_material_may_be_given_value_by_value():
    named = P.solve(beam(material={"name": "DP600"}, analysis={**FATIGUE, "reading": "B"}))
    spelled = P.solve(beam(
        material={"E": 210e9, "nu": 0.3, "density": 7894.0, "hardening_modulus": 1000e6, "specific_heat": 460.0,
                  "thermal_time": 80.0, "micro_yield": 260e6, "defect_fraction": 0.10, "molar_mass": 55.85e-3},
        analysis={**FATIGUE, "reading": "B"},
    ))
    name = "cycles to crack initiation, reading B"
    assert value(spelled, name) == pytest.approx(value(named, name), rel=1e-9)


def test_fatigue_with_dissipation_is_refused():
    out = P.solve(beam(material={"name": "DP600"}, dissipation={"h0": 1e4}, analysis=FATIGUE))
    assert "dissipation" in out["error"]


def test_fatigue_under_end_moments_warns_about_the_ends():
    out = P.solve(beam(material={"name": "DP600"}, loads=[{"type": "end moment", "moment": 7.72}],
                       analysis={**FATIGUE, "reading": "B"}))
    assert "end" in " ".join(out["notes"]).lower()


# ------------------------------------------------------------- along the span, and the values for pictures


def test_along_the_span_takes_the_largest_value_within_half_a_station_spacing():
    points = np.array([[0.0], [0.04], [0.06], [0.5], [1.0]])
    values = np.array([1.0, 3.0, 2.0, 7.0, 5.0])
    found = P.along_the_span(points, values, 1.0)
    assert [x for x, _ in found] == pytest.approx([k / 10 for k in range(11)])
    at = [v for _, v in found]
    assert at[0] == 3.0  # 0 and 0.04 lie within 0.05 of the end
    assert at[1] == 2.0
    assert at[2] == 2.0  # nothing within 0.05: the nearest point stands for it
    assert at[5] == 7.0 and at[10] == 5.0


def test_a_point_on_the_edge_of_two_stretches_counts_in_both():
    points = np.array([[0.0], [0.05 * (1 + 1e-15)], [0.95]])
    at = [v for _, v in P.along_the_span(points, np.array([1.0, 4.0, 1.0]), 1.0)]
    assert at[0] == 4.0 and at[1] == 4.0


def test_the_report_gives_the_stress_along_the_span_and_its_largest_is_the_largest_anywhere():
    out = P.solve(beam())
    report = out["report"]
    table = report[report.index("**Along the span**"):report.index("**Values used**")]
    assert len(re.findall(r"^\| [\d.]+ mm \|", table, re.M)) == P.SPAN_STATIONS
    stress = out["fields"]["maps"]["carried stress (equivalent)"]
    along = [v for _, v in P.along_the_span(out["fields"]["points"], stress, L)]
    assert max(along) == value(out, "largest carried stress")


def test_a_symmetric_beam_gives_a_symmetric_table_along_the_span():
    out = P.solve(beam(shape={"type": "rectangular bar", "length": 7.0, "height": 0.3, "width": 0.3},
                       loads=[{"type": "point", "force": 75000, "direction": "-y", "at": 3.5}]))
    rows = re.findall(r"^\| ([\d.]+) mm \| ([\d.]+) MPa \|$", out["report"], re.M)
    assert [v for _, v in rows] == [v for _, v in rows][::-1]


def test_a_static_solution_keeps_its_stress_at_every_point_and_its_tsi_when_there_is_one():
    plain = P.solve(beam())["fields"]
    assert set(plain["maps"]) == {"carried stress (equivalent)", "axial stress σxx"}
    assert all(len(v) == len(plain["points"]) for v in plain["maps"].values())
    assert plain["maps"]["axial stress σxx"].min() < 0 < plain["maps"]["axial stress σxx"].max()  # bending
    worn = P.solve(beam(phi_k=0.2))
    assert set(worn["fields"]["maps"]) == {"carried stress (equivalent)", "axial stress σxx",
                                          "pristine stress (equivalent)", "TSI"}
    assert "Largest TSI" in worn["report"]


def test_fatigue_keeps_the_tsi_and_stress_of_every_point_and_the_tsi_against_cycles():
    out = P.solve(beam(material={"name": "DP600"}, analysis={**FATIGUE, "max_cycles": 1000}))
    fields = out["fields"]
    assert fields["frequency"] == 30
    for reading in ("A", "B"):
        index = fields["maps"][f"TSI, reading {reading}"]
        assert index.shape == (len(fields["points"]),)
        assert index.max() == value(out, f"largest TSI, reading {reading}")
        cycles, largest = fields["histories"][f"largest TSI, reading {reading}"]
        assert cycles[0] == 0 and cycles[-1] == 1000 and largest[-1] == index.max()
        assert f"carried stress amplitude (equivalent), reading {reading}" in fields["maps"]
        assert f"Largest TSI, reading {reading}" in out["report"]


def test_the_supports_and_a_load_position_read_from_a_figure_say_so_in_the_report():
    # tried live: the model cited "the figure" for both, and the report credited them to the request
    out = P.solve(beam(loads=[{"type": "point", "force": 500, "direction": "-y", "at": L / 2}],
                       sources={"at": "the figure", "supports": "the figure", "force": "the request"}))
    assert "**Supports:** simply supported (from the figure)." in out["report"]
    assert re.search(r"^\| Load: point \| .* \| force: the request; at: the figure \|$", out["report"], re.M)
    plain = P.solve(beam())["report"]
    assert "**Supports:** simply supported." in plain and "| Load: uniform |" in plain and "| the request |" in plain


def test_a_description_can_be_checked_without_solving_it():
    assert P.check(beam()) is None
    assert P.check(json.dumps(beam(material={"name": "DP600"}, analysis=FATIGUE))) is None
    assert "welded" in P.check(beam(supports="welded"))
    assert "frequency" in P.check(beam(material={"name": "DP600"}, analysis={"type": "fatigue"}))
    assert "micro_yield" in P.check(beam(analysis=FATIGUE))
    assert "could not be read" in P.check("{not json")


# ------------------------------------------------------------- from the command line


def run_script(path):
    script = Path(__file__).resolve().parents[1] / "scripts" / "solve_umt.py"
    return subprocess.run([sys.executable, str(script), str(path)], capture_output=True, text=True, timeout=60)


def test_a_description_in_a_file_is_solved_from_the_command_line(tmp_path):
    path = tmp_path / "problem.json"
    path.write_text(json.dumps(beam()))
    done = run_script(path)
    assert done.returncode == 0
    assert "0.0324" in done.stdout and "Formulation, Eq. (14)" in done.stdout


def test_the_command_line_says_when_a_result_is_not_verified(tmp_path):
    path = tmp_path / "problem.json"
    path.write_text(json.dumps(beam(mesh={"along": 2, "across": 2, "order": 1})))
    done = run_script(path)
    assert done.returncode == 1 and "NOT VERIFIED" in done.stdout


def test_the_command_line_gives_the_reason_when_a_description_cannot_be_solved(tmp_path):
    path = tmp_path / "problem.json"
    path.write_text(json.dumps(beam(supports="welded")))
    done = run_script(path)
    assert done.returncode == 2 and "welded" in done.stderr


# ------------------------------------------------------------- descriptions that cannot be solved


@pytest.mark.parametrize(
    "changes, words",
    [
        ({"shape": {"type": "round bar", "length": L}}, "diameter"),
        ({"shape": {"type": "sphere", "length": L}}, "sphere"),
        ({"material": {"E": 210e9}}, "density"),
        ({"analysis": {"type": "guess"}}, "guess"),
        ({"loads": []}, "load"),
        ({"loads": [{"type": "wind"}]}, "wind"),
        ({"supports": "welded"}, "welded"),
        ({"supports": []}, "supports"),
        ({"phi_k": 1.5}, "TSI"),
        ({"phi_k": "1 - exp(-ds)"}, "ds"),
        ({"phi_k": "__import__('os')"}, "formula"),
        ({"parameters": {"a": "b", "b": "a"}, "phi_k": "a"}, "itself"),
        ({"mesh": {"along": 4000, "across": 400}}, "mesh"),
    ],
)
def test_a_description_that_cannot_be_solved_comes_back_as_a_sentence(changes, words):
    out = P.solve(beam(**changes))
    assert words in out["error"]


def test_a_description_that_is_not_readable_comes_back_as_a_sentence():
    assert "error" in P.solve("{not json")
    assert "error" in P.solve("[1, 2]")


def test_a_formula_cannot_reach_anything_but_arithmetic():
    for text in ("().__class__", "open('x')", "x.real", "[i for i in x]", "lambda: 1"):
        with pytest.raises(P.ProblemError):
            P.evaluate(text, {"x": 1.0})


def test_a_formula_may_use_the_coordinates_and_functions():
    assert P.evaluate("2*x + sin(0)", {"x": 3.0}) == pytest.approx(6.0)
    assert P.evaluate("exp(ln(2))", {}) == pytest.approx(2.0)


# ------------------------------------------------------------- 3d meshes the server can solve


def test_a_3d_beam_and_its_finer_check_both_fit_the_limit():
    # 12 across a 7 m beam took two minutes to factor, and its finer check could not be run at all
    shape = P.Shape.read({"type": "rectangular bar", "length": 7.0, "height": 0.3, "width": 0.3})
    first = P.Division.read(shape, "3d", None)
    assert (first.along, first.across) == (40, 8)
    assert (first.finer().along, first.finer().across) == (60, 10)
    assert first.finer().unknowns() <= P.MAX_UNKNOWNS


def test_a_3d_round_bar_keeps_its_rings_and_refines_by_two_across():
    shape = P.Shape.read({"type": "round bar", "length": 0.025, "diameter": 0.0064})
    first = P.Division.read(shape, "3d", None)
    assert (first.along, first.across) == (12, 12)
    assert first.finer().across == 14 and first.finer().unknowns() <= P.MAX_UNKNOWNS


def test_2d_meshes_are_as_before():
    shape = P.Shape.read({"type": "rectangular bar", "length": 7.0, "height": 0.3, "width": 0.3})
    first = P.Division.read(shape, "2d", None)
    assert (first.across, first.finer().across) == (16, 24)


# ------------------------------------------------------------- a pipe, a circular hollow section


def pipe_problem(model="3d", **changes):
    described = {"title": "steel pipe", "shape": {"type": "pipe", "length": 1.0, "outer_diameter": 0.1, "thickness": 0.005},
                 "model": model, "material": {"E": 200e9, "nu": 0.3, "density": 7850}, "supports": "simply supported",
                 "loads": [{"type": "uniform", "per_length": 2000.0, "direction": "-y"}], "analysis": {"type": "static"}}
    return {**described, **changes}


def midspan(out):
    return float(re.search(r"\| Midspan displacement \| ([\d.]+) mm \|", out["report"]).group(1))


def test_a_pipe_in_3d_is_solved_on_hex20_bricks_and_every_check_passes():
    out = P.solve(pipe_problem())
    assert out["passed"] is True
    report = out["report"]
    assert "three-dimensional continuum, 30 elements along, 16 around, 2 through the wall, order 2" in report
    for name in ("Internal forces resist no rigid translation", "The mass matrix is the physical mass", "Equilibrium",
                 "Finer mesh"):
        assert re.search(r"\| " + name + r" \| PASS \|", report), name
    # the sizes he gave, not an area worked out from them (a live report showed only the area)
    assert "| Outer diameter | 100 mm |" in report and "| Wall thickness | 5 mm |" in report and "| Area |" not in report
    mass = float(re.search(r"\| The mass matrix is the physical mass \| PASS \| ([\d.]+) kg", report).group(1))
    assert mass == pytest.approx(7850 * math.pi * (0.1 * 0.005 - 0.005**2) * 1.0, rel=1e-3)


def test_a_pipe_with_a_tiny_bore_bends_as_the_solid_round_bar():
    solid = P.solve(pipe_problem(shape={"type": "round bar", "length": 1.0, "diameter": 0.1}, mesh={"along": 12, "across": 12}))
    bored = P.solve(pipe_problem(shape={"type": "pipe", "length": 1.0, "outer_diameter": 0.1, "thickness": 0.049},
                                 mesh={"along": 12, "across": 16, "wall": 3}))
    assert midspan(bored) == pytest.approx(midspan(solid), rel=0.005)


def test_a_pipe_in_2d_bends_as_it_does_in_3d():
    assert midspan(P.solve(pipe_problem("2d"))) == pytest.approx(
        midspan(P.solve(pipe_problem(mesh={"along": 12, "across": 16, "wall": 2}))), rel=0.02)


@pytest.mark.parametrize("order", [1, 2])
def test_the_size_of_a_pipe_mesh_is_known_before_it_is_built(order):
    shape = P.Shape.read({"type": "pipe", "length": 1.0, "outer_diameter": 0.1, "thickness": 0.005})
    division = P.Division("3d", 6, 12, order, 3)
    assert division.unknowns() == 3 * len(division.build(shape).nodes)


def test_a_thick_wall_gets_more_layers_through_it():
    thin = P.Shape.read({"type": "pipe", "length": 1.0, "outer_diameter": 0.1, "thickness": 0.005})
    thick = P.Shape.read({"type": "pipe", "length": 1.0, "outer_diameter": 0.1, "thickness": 0.049})
    assert (P.Division.read(thin, "3d", None).wall, P.Division.read(thick, "3d", None).wall) == (2, 3)
    first = P.Division.read(thick, "3d", None)
    assert (first.finer().across, first.finer().wall) == (24, 4)


def test_a_pipe_wall_that_cannot_be_is_refused():
    out = P.solve(pipe_problem(shape={"type": "pipe", "length": 1.0, "outer_diameter": 0.1, "thickness": 0.06}))
    assert "thinner than its radius" in out["error"]


def test_a_crack_in_a_one_dimensional_bar_is_reported_where_it_is():
    # the report asked for the crack's y, which a bar of one dimension has not, and the solver stopped
    area = math.pi * 0.0032**2
    out = P.solve({"title": "DP600 specimen", "shape": {"type": "bar", "length": 0.01, "area": area}, "model": "1d",
                   "material": {"name": "DP600"}, "supports": "cantilever",
                   "loads": [{"type": "axial", "force": 300e6 * area}], "analysis": {"type": "fatigue", "frequency": 30}})
    assert out["passed"] is True
    assert re.search(r"\| Where the crack starts, reading A \| x = [\d.]+ mm \|", out["report"])
    assert "139,9" in out["report"].split("Cycles to crack initiation, reading A")[1].split("\n")[0]  # the paper's 1.4e5


@pytest.mark.parametrize("shape, model", [
    ({"type": "round bar", "length": 0.01, "diameter": 0.0064}, "3d"),
    ({"type": "rectangular bar", "length": 0.02, "height": 0.004, "width": 0.004}, "2d"),
    ({"type": "pipe", "length": 0.02, "outer_diameter": 0.0064, "thickness": 0.001}, "3d"),
])
def test_an_axial_specimen_is_free_to_contract_so_its_stress_is_the_nominal_one(shape, model):
    # a cantilever's held end stopped the section contracting: 358 MPa under a nominal 300, and a failed finer mesh
    area = P.Shape.read(shape).area
    out = P.solve({"title": "specimen", "shape": shape, "model": model, "material": {"E": 210e9, "nu": 0.3, "density": 7894},
                   "supports": "axial", "loads": [{"type": "axial", "force": 300e6 * area}], "analysis": {"type": "static"}})
    assert out["passed"] is True
    largest = float(re.search(r"\| Largest carried stress \| ([\d.]+) MPa \|", out["report"]).group(1))
    assert largest == pytest.approx(300.0, rel=2e-3)


# ------------------------------------------------------------- an S-N curve: stress amplitude against cycles


def specimen(**analysis):
    area = math.pi * 0.0032**2
    return {"title": "DP600 specimen", "shape": {"type": "bar", "length": 0.01, "area": area}, "model": "1d",
            "material": {"name": "DP600"}, "supports": "cantilever",
            "analysis": {"type": "sn_curve", "frequency": 30, **analysis}}


def test_an_sn_curve_runs_each_amplitude_and_gives_the_papers_printed_lives():
    out = P.solve(specimen())
    assert out["passed"] is True
    sn = out["fields"]["sn"]
    lives = dict(zip(sn["amplitudes"], sn["lives"]["A"]))
    # Lee & Basaran (2022), Section 4, p. 9: 8.5e4, 1.4e5 and 3.6e5 cycles at 325, 300 and 275 MPa
    assert lives[300e6] == pytest.approx(1.4e5, rel=0.01) and lives[275e6] == pytest.approx(3.6e5, rel=0.03)
    assert sn["lives"]["B"][sn["amplitudes"].index(300e6)] == pytest.approx(1.4e5, rel=0.01)
    assert lives[255e6] is None  # below the micro yield stress nothing degrades: no crack
    report = out["report"]
    assert "**Stress amplitude against cycles to crack initiation**" in report and "| 255 MPa | no crack | no crack |" in report
    assert "| Endurance limit: the micro yield stress, below which no point degrades | 260 MPa |" in report
    assert "| Micro yield stress | 260 MPa |" in report  # the fatigue values used are listed, as for a fatigue run


def test_the_curve_is_fitted_with_a_line_that_meets_the_endurance_limit_at_its_knee():
    out = P.solve(specimen(amplitudes=[330e6, 300e6, 275e6, 265e6], reading="A"))
    a, b = out["fields"]["sn"]["fits"]["A"]
    assert b < 0  # the life grows as the amplitude falls
    knee = next(r["value"] for r in out["results"] if r["name"].startswith("knee"))
    assert 5e5 < knee < 2e6  # Lee & Basaran's Fig. 16 puts the knee near 10^6 cycles
    assert list(out["fields"]["sn"]["lives"]) == ["A"]


def test_the_tests_of_fig_17_go_with_a_dp600_curve_at_30_hz_only():
    assert P.solve(specimen(amplitudes=[300e6, 275e6]))["fields"]["sn"]["reference"]["tests"]
    assert P.solve(specimen(amplitudes=[300e6, 275e6], frequency=20))["fields"]["sn"]["reference"] is None


@pytest.mark.parametrize("change, words", [
    ({"loads": [{"type": "uniform", "per_length": 1.0}]}, "leave the loads out"),
    ({"analysis": {"type": "sn_curve", "frequency": 30, "amplitudes": [300e6]}}, "2 to 20 stress amplitudes"),
    ({"phi_k": 0.2}, "leave phi_k and dissipation out"),
])
def test_an_sn_curve_that_cannot_be_run_says_why(change, words):
    assert words in P.solve({**specimen(), **change})["error"]


def test_an_sn_curve_is_checked_before_it_is_drawn():
    assert P.check(specimen()) is None
    assert "micro_yield" in P.check({**specimen(), "material": {"E": 210e9, "nu": 0.3, "density": 7894}})


# ------------------------------------------------------------- entropy of vacancies against temperature (Figs. 2-3)


def vacancies(**analysis):
    return {"title": "Entropy of the vacancies", "material": {"name": "DP600"},
            "analysis": {"type": "vacancy_entropy", **analysis}}


def test_the_entropy_of_vacancies_is_solved_with_no_body_and_checked_against_eq_14():
    out = P.solve(vacancies(mechanism="configurational"))
    assert out["passed"] is True
    report = out["report"]
    assert "| The vacancy concentrations of Eq. (14) | PASS |" in report
    assert "| Configurational entropy at 398 K, from 298 K | 8.02e-06 J K⁻¹ m⁻³ |" in report
    assert "| Vacancy formation energy for iron | 1.08 eV | Lee & Basaran (2022), Table 1 |" in report
    assert "Table 3 of Lee & Basaran (2022) gives the configurational entropy as about 1e-07" in report  # the gap, said
    assert list(out["fields"]["curve"]["series"]) == ["configurational entropy"]


def test_both_mechanisms_come_by_default_from_room_temperature():
    out = P.solve(vacancies())
    assert list(out["fields"]["curve"]["series"]) == ["configurational entropy", "vibrational entropy"]
    assert out["fields"]["curve"]["x"][0] == 298.0 and out["fields"]["curve"]["x"][-1] == 398.0


@pytest.mark.parametrize("described, words", [
    ({**vacancies(), "material": {"name": "steel"}}, "Table 1"),
    (vacancies(mechanism="diffusion"), "unknown mechanism"),
    (vacancies(**{"from": 400, "to": 300}), "lower one to a higher one"),
])
def test_an_entropy_curve_that_cannot_be_made_says_why(described, words):
    assert words in P.solve(described)["error"]
    assert words in P.check(described)


def test_an_entropy_curve_is_checked_before_it_is_drawn():
    assert P.check(vacancies()) is None
