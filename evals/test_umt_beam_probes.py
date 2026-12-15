"""Interior points of the beam program: the stress and the indices at a material point named by its
position, the same point in every mesh, integrated there as a material point of its own. And where in
the body the stress passes the macroscopic yield stress, and how much of the loss lies by a support."""

import json
import math

import numpy as np
import pytest

import umt_beam as section
from umt_beam import Probe, benchmark_material, main, outcomes, run_config


def test_a_point_is_a_material_point_of_its_own():
    """A point placed on a Gauss point follows the same strain and the same law: the same state, to
    the substep tolerance. A point outside the body is refused."""
    c = config(None, probes=())
    problem = section.build(c)
    model = problem.model
    gauss = model.points.reshape(-1, 3)
    run = section.solve(problem, c["analysis"])
    k = int(np.argmax(1 - run.state["gk"]))  # the point of most microplastic flow
    assert 1 - run.state["gk"][k] > 1e-6
    traced = section.solve(problem, c["analysis"], probes=[gauss[k]])
    last = traced.history[-1]
    for name, key in (("phi_k", "gk"), ("phi_c", "gc")):
        assert math.isclose(last[f"probe1_{name}"], 1 - traced.state[key][k], rel_tol=2e-2)
    assert math.isclose(last["probe1_von_mises"], section.von_mises(traced.stress)[k], rel_tol=2e-2)
    with pytest.raises(ValueError, match="not inside the body"):
        Probe(model, problem.mesh, [0.1, 0.02, 0.0], problem.material)


def test_a_localized_field_keeps_every_point_bounded_and_on_its_entropy_map():
    """The review's case: Gauss points with 0.99 <= g_k <= 1 gave, through the 27-point polynomial,
    g_k = 1.0043 at a point. The weights of that polynomial are negative near the faces, so any field
    that jumps between Gauss points overshoots. A material point cannot: its g_k is its own."""
    g = np.polynomial.legendre.leggauss(3)[0]
    face = [np.prod([(0.98 - b) / (a - b) for b in g if b != a]) for a in g]
    assert min(face) < 0  # the polynomial's weight on the far Gauss point, near a face
    points = [(0.004, 0.0099, 0.0099), (0.004, -0.0099, 0.0), (0.012, 0.009, -0.006), (0.05, 0.005, 0.0049),
              (0.0005, 0.0099, -0.0099)]
    c = config(None, probes=points)
    c["loads"][0]["force"] = [0, -3200.0, 0]
    _, run, _, _ = run_config(c, say=lambda *a: None, write=False)
    alpha = run.pb.params.alpha
    assert run.history[-1]["probe1_phi_k"] > 1e-6  # flow at the clamped edge, nothing far from it
    assert run.history[-1]["probe4_phi_k"] < run.history[-1]["probe1_phi_k"]
    for row in run.history:
        for i in range(1, len(points) + 1):
            for phi, s in (("phi_c", "s_c"), ("phi_k", "s_k")):
                assert 0 <= row[f"probe{i}_{phi}"] < 1
                assert math.isclose(row[f"probe{i}_{phi}"], -math.expm1(-alpha * row[f"probe{i}_{s}"]),
                                    rel_tol=1e-9, abs_tol=1e-13)  # g is stored near 1: 1 - g to rounding


def config(folder, along=4, probes=((0.13, 0.007, 0.003),)):
    material = benchmark_material()
    return {"geometry": {"length": 0.2, "elements_along": along,
                         "section": {"type": "rectangle", "width": 0.02, "depth": 0.02, "element_size": 0.01}},
            "material": material, "supports": [{"x": 0.0, "type": "fixed"}],
            "loads": [{"kind": "point", "x": 0.2, "force": [0, -2500.0, 0], "time": {"type": "ramp", "t_ramp": 1.0},
                       "convention": "physical"}],
            "analysis": {"type": "static", "duration": 1.0, "steps": 4},
            "output": {"monitor": [0.2, 0.0, 0.0], "folder": str(folder), "probes": [list(p) for p in probes]}}


def test_a_run_traces_its_points_at_every_step_and_studies_them(tmp_path):
    _, run, text, _ = run_config(config(tmp_path), say=lambda *a: None)
    assert all(f"probe1_{k}" in r for r in run.history for k in ("von_mises", "stress_xx", "phi_c", "phi_k", "s_c", "s_k"))
    last = run.history[-1]
    assert last["probe1_stress_xx"] > 0 and last["probe1_von_mises"] > 0 and last["probe1_phi_c"] > 0
    assert math.isclose(1 - last["probe1_phi_c"], math.exp(-run.pb.params.alpha * last["probe1_s_c"]), rel_tol=1e-6)
    assert "interior material points traced" in text and "point 1 at (0.13, 0.007, 0.003) m" in text
    assert "probe1_phi_k" in (tmp_path / "history.csv").read_text().splitlines()[0]
    whole, local = outcomes(run)
    assert {"probe 1 largest von Mises stress", "probe 1 Phi_c", "probe 1 Phi_k"} <= set(whole)
    # the same material point as the mesh is refined along the length: its stress settles
    stress = [last["probe1_stress_xx"]] + [run_config(config(tmp_path / str(n), along=n), say=lambda *a: None,
                                                      write=False)[1].history[-1]["probe1_stress_xx"] for n in (8, 16)]
    assert abs(stress[2] - stress[1]) < 0.5 * abs(stress[1] - stress[0]) < 0.03 * stress[0]


def test_a_released_beam_whose_preparation_is_checked_keeps_its_points(tmp_path):
    c = config(tmp_path)
    c["loads"][0]["time"] = {"type": "constant"}
    c["analysis"] = {"type": "dynamic", "dt": 1e-4, "steps": 3, "initial": "release",
                     "preload": {"ramp": 1.0, "hold": 0.0, "steps": 4, "tolerance": 1e-2}}
    _, run, _, _ = run_config(c, say=lambda *a: None, write=False)
    assert run.preparation["check"] and len(run.probes) == 1
    assert all("probe1_von_mises" in r for r in run.history) and run.history[0]["probe1_stress_xx"] > 0


def test_the_points_are_asked_for_among_the_advanced_settings(tmp_path):
    answers = {"Change any of these": "y", "Interior points whose stress": "2", "Point 1 x": "0.5",
               "Point 1 y": "0.01", "Point 1 z": "0", "Point 2 x": "1.0", "Point 2 y": "-0.005", "Point 2 z": "0.005",
               "Run the analysis now": "n"}

    def ask(prompt):
        return next((v for k, v in answers.items() if k in prompt), "")

    assert main(["--output", str(tmp_path)], ask=ask, say=lambda *a: None) == 0
    saved = json.loads((tmp_path / "inputs.json").read_text())
    assert saved["output"]["probes"] == [[0.5, 0.01, 0.0], [1.0, -0.005, 0.005]]


def test_the_summary_says_where_the_stress_passes_the_macroscopic_yield_and_where_the_loss_lies():
    """A cantilever loaded to 2500 N: about 375 MPa nominal at the clamp. With A36's 250 MPa the
    summary warns, and says how far from the support; with 1 GPa it does not. The loss beyond one
    section size of the clamp is reported, and tested as an outcome."""
    c = config(None, probes=())
    _, run, _, _ = run_config(c, say=lambda *a: None, write=False)
    text = section.summary(c, run.pb, run)
    assert "macroscopic yield stress 250 MPa" in text and "WARNING: above it in" in text
    last = run.history[-1]
    assert 0 < last["volume_above_yield"] and last["lost"] > last["lost_beyond_end_zones"] > 0
    assert "loss within one section size (0.02 m) of a support" in text
    assert outcomes(run)[0]["bulk loss"] == last["lost_beyond_end_zones"]
    c["material"]["macro_yield"] = 1e9
    _, run, _, _ = run_config(c, say=lambda *a: None, write=False)
    assert "below it everywhere" in section.summary(c, run.pb, run)
    c["material"]["macro_yield"] = -1.0
    with pytest.raises(ValueError, match="macro_yield must be positive"):
        run_config(c, say=lambda *a: None, write=False)
