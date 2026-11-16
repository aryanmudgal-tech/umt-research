"""Offline tests for drawing a solution (scripts/plot_umt.py).

The pictures are drawn on the professor's computer from the values the solver
keeps, so these check that every value gets its pictures, that the files are
real images, that a body in three dimensions is seen from the side with the
largest value across its width, and that the exit codes are those of
scripts/solve_umt.py. No API calls.
"""

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "scripts" / "plot_umt.py"
SPEC = importlib.util.spec_from_file_location("plot_umt", SCRIPT)
plot = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(plot)

PNG = b"\x89PNG\r\n\x1a\n"
BAR = {
    "title": "DP600 bar",
    "shape": {"type": "round bar", "length": 0.025, "diameter": 0.0064},
    "material": {"name": "DP600"},
    "supports": "simply supported",
    "loads": [{"type": "uniform", "per_length": 98800, "direction": "-y"}],
    "analysis": {"type": "static"},
}


def draw(tmp_path, described, *folder):
    path = tmp_path / "problem.json"
    path.write_text(json.dumps(described))
    return subprocess.run([sys.executable, str(SCRIPT), str(path), *map(str, folder)], cwd=tmp_path,
                          capture_output=True, text=True, timeout=300)


def pictures(folder):
    found = sorted(folder.glob("*.png"))
    for path in found:
        assert path.read_bytes()[:8] == PNG, path
    return [path.name for path in found]


def test_a_static_solution_is_drawn_as_a_map_and_along_the_span_for_each_value(tmp_path):
    done = draw(tmp_path, BAR)
    assert done.returncode == 0, done.stderr[-1500:]
    assert "Checked" in done.stdout  # the report comes first, with its checks
    assert pictures(tmp_path / "plots") == [
        "along_the_span_axial_stress_xx.png", "along_the_span_carried_stress_equivalent.png",
        "map_axial_stress_xx.png", "map_carried_stress_equivalent.png",
    ]
    assert done.stdout.count(".png") == 4


def test_a_given_tsi_is_drawn_too_and_the_pictures_go_where_they_are_told(tmp_path):
    worn = {**BAR, "phi_k": "0.3*sin(pi*x/0.025)", "model": "3d"}
    done = draw(tmp_path, worn, tmp_path / "pictures")
    assert done.returncode == 0, done.stderr[-1500:]
    assert {"map_tsi.png", "along_the_span_tsi.png", "map_pristine_stress_equivalent.png"} <= set(
        pictures(tmp_path / "pictures"))


def test_fatigue_draws_each_reading_and_the_tsi_against_cycles(tmp_path):
    done = draw(tmp_path, {**BAR, "analysis": {"type": "fatigue", "frequency": 30, "max_cycles": 1000}})
    assert done.returncode == 0, done.stderr[-1500:]
    names = pictures(tmp_path / "plots")
    for reading in ("a", "b"):
        assert f"map_tsi_reading_{reading}.png" in names
        assert f"along_the_span_tsi_reading_{reading}.png" in names
        assert f"map_carried_stress_amplitude_equivalent_reading_{reading}.png" in names
    assert "largest_tsi_against_cycles.png" in names


def test_every_picture_is_named_by_what_it_shows(tmp_path):
    # the server draws with this too, and names each picture in its links by these words
    out = plot.problem.solve({**BAR, "analysis": {"type": "fatigue", "frequency": 30, "max_cycles": 1000}})
    saved = plot.draw_all(out["fields"], "DP600 bar", tmp_path)
    shown = [what for what, _ in saved]
    assert shown[:2] == ["TSI, reading A, over the body", "TSI, reading A, along the span"]
    assert shown[-1] == "largest TSI against cycles"
    assert len(shown) == 2 * len(out["fields"]["maps"]) + 1
    assert sorted(path.name for _, path in saved) == pictures(tmp_path)
    vibration = plot.problem.solve({**BAR, "material": {"E": 210e9, "nu": 0.3, "density": 7894},
                                    "analysis": {"type": "vibration", "modes": 1}})
    assert plot.draw_all(vibration["fields"], "DP600 bar", tmp_path / "none") == []


def test_an_analysis_with_nothing_over_the_body_says_so_and_draws_nothing(tmp_path):
    done = draw(tmp_path, {**BAR, "material": {"E": 210e9, "nu": 0.3, "density": 7894},
                           "analysis": {"type": "vibration", "modes": 1}})
    assert done.returncode == 0
    assert "nothing to draw" in done.stdout
    assert not (tmp_path / "plots").exists()


def test_a_result_that_failed_a_check_is_drawn_but_says_so(tmp_path):
    done = draw(tmp_path, {**BAR, "mesh": {"along": 2, "across": 2, "order": 1}})
    assert done.returncode == 1
    assert done.stdout.rstrip().endswith("failed a check in the report above.")


def test_a_description_that_cannot_be_solved_gives_its_reason(tmp_path):
    done = draw(tmp_path, {**BAR, "supports": "welded"})
    assert done.returncode == 2 and "welded" in done.stderr


def test_a_body_in_three_dimensions_is_seen_from_the_side_with_the_largest_value_across_its_width():
    # two slices along x, each with points at two heights and three places across the width
    points = np.array([[x, y, z] for x in (0.0, 1.0) for y in (-0.5, 0.5) for z in (-1.0, 0.0, 1.0)])
    values = np.arange(len(points), dtype=float)
    seen, largest = plot.side_view(points, values, 1.0, rows=2)
    assert seen == pytest.approx(np.array([[0.0, -0.25], [0.0, 0.25], [1.0, -0.25], [1.0, 0.25]]))
    assert largest.tolist() == [2.0, 5.0, 8.0, 11.0]


def test_a_compressive_stress_seen_from_the_side_shows_its_largest_compression():
    # it showed the least compression, so a beam in 3d drew -26 MPa on top against +28 MPa below
    points = np.array([[x, y, z] for x in (0.0, 1.0) for y in (-0.5, 0.5) for z in (-1.0, 0.0, 1.0)])
    values = np.array([1.0, 2.0, 3.0, -4.0, -6.0, -5.0, 7.0, 8.0, 9.0, -2.0, -1.0, -3.0])
    seen, largest = plot.side_view(points, values, 1.0, rows=2)
    assert largest.tolist() == [3.0, -6.0, 9.0, -3.0]


@pytest.mark.parametrize("values", [np.full(5, 1.769e-4), np.array([1.0, 2.0, 3.0, 4.0, 5.0])])
def test_the_colour_levels_hold_every_value_even_one_that_is_the_same_everywhere(values):
    levels = plot._levels(values)
    assert levels[0] < values.min() and values.max() < levels[-1]
    assert np.all(np.diff(levels) > 0)


def test_a_pipe_in_3d_is_drawn_from_its_wall(tmp_path):
    pipe = {**BAR, "shape": {"type": "pipe", "length": 0.025, "outer_diameter": 0.0064, "thickness": 0.001},
            "model": "3d", "mesh": {"along": 6, "across": 12, "wall": 2}}
    out = plot.problem.solve(pipe)
    saved = plot.draw_all(out["fields"], "DP600 pipe", tmp_path)
    assert len(saved) == 4 and pictures(tmp_path) == sorted(path.name for _, path in saved)


def test_an_sn_curve_is_drawn_with_the_tests_of_fig_17_beside_it(tmp_path):
    out = plot.problem.solve({"title": "DP600 specimen", "shape": {"type": "bar", "length": 0.01, "area": 3.2e-5},
                              "model": "1d", "material": {"name": "DP600"}, "supports": "cantilever",
                              "analysis": {"type": "sn_curve", "frequency": 30, "amplitudes": [330e6, 300e6, 275e6, 255e6]}})
    saved = plot.draw_all(out["fields"], "DP600 specimen", tmp_path)
    assert [what for what, _ in saved] == ["stress amplitude against cycles to crack initiation"]
    assert pictures(tmp_path) == ["stress_amplitude_against_cycles.png"]


def test_an_sn_curve_is_drawn_from_the_command_line(tmp_path):
    done = draw(tmp_path, {"title": "DP600 specimen", "shape": {"type": "bar", "length": 0.01, "area": 3.2e-5},
                           "model": "1d", "material": {"name": "DP600"}, "supports": "cantilever",
                           "analysis": {"type": "sn_curve", "frequency": 30, "amplitudes": [300e6, 275e6]}})
    assert done.returncode == 0, done.stderr[-1500:]
    assert pictures(tmp_path / "plots") == ["stress_amplitude_against_cycles.png"]


def test_the_entropy_of_vacancies_is_drawn_one_mechanism_to_a_picture(tmp_path):
    out = plot.problem.solve({"title": "Vacancies", "material": {"name": "DP600"},
                              "analysis": {"type": "vacancy_entropy", "mechanism": "both"}})
    saved = plot.draw_all(out["fields"], "Vacancies", tmp_path)
    assert [what for what, _ in saved] == ["configurational entropy against temperature",
                                           "vibrational entropy against temperature"]
    assert pictures(tmp_path) == ["configurational_entropy_against_temperature.png",
                                  "vibrational_entropy_against_temperature.png"]


def test_the_entropy_of_vacancies_is_drawn_from_the_command_line(tmp_path):
    done = draw(tmp_path, {"title": "Vacancies", "material": {"name": "DP600"},
                           "analysis": {"type": "vacancy_entropy", "mechanism": "configurational"}})
    assert done.returncode == 0, done.stderr[-1500:]
    assert pictures(tmp_path / "plots") == ["configurational_entropy_against_temperature.png"]
