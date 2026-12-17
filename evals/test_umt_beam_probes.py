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


def front_run(**settings):
    """A clamped bar of a material with a large active fraction and one strong pinning branch, held at a
    state where the step to come turns the strain from tension into shear: the front of the flow
    reaches a point in mid step. Returns (the run, the two displacement increments)."""
    params = section.SteelParameters(
        pinning=[section.Pinning("pins", 20e9, 2e7, 1.0)],
        micro=section.Microplastic(True, 155e6, 1.0e9, 0.25, 1.0, "seeded"))
    mesh = section.extrude(section.rectangle(0.02, 0.02, 0.02), section.stations(0.1, 2))
    pb = section.Problem(mesh, params, [{"x": 0.0, "type": "fixed"}], [])
    run = section.Run(pb, {"type": "static", "duration": 1.0, "steps": 2, **settings}, probes=[[0.03, 0.004, 0.002]])
    x, y = mesh.nodes[:, 0], mesh.nodes[:, 1]
    pull, shear = np.zeros((len(x), 3)), np.zeros((len(x), 3))
    pull[:, 0], shear[:, 1] = 7e-4 * x, 1.5e-3 * x
    return run, pull.ravel(), shear.ravel()


def errors(a, b, before, loss_a, loss_b, travel):
    """(the largest disagreement of the losses and entropies against the body's scale, of p, xi, zeta)."""
    entropies = max(abs(a[k][0] - b[k][0]) / (abs(b[k][0] - before[k][0]) + 1e-2 * BODY[k]) for k in ("sc", "sk", "sphys"))
    losses = max(abs(loss_a[k][0] - loss_b[k][0]) / (loss_b[k][0] + 1e-2 * BODY["loss"]) for k in section.LOSSES)
    variables = max(float(np.linalg.norm((a[k] - b[k]).reshape(-1, 6), axis=1).max()) / travel for k in ("zeta", "pbar"))
    return max(entropies, losses), variables


# the largest changes of a point of the body in a step so far: another mechanism, elsewhere, dissipates far more
BODY = {"loss": 3e7, "sc": 3e7 / (7850 * 298), "sk": 3e7 / (7850 * 298), "sphys": 3e7 / (7850 * 298), "travel": 1e-4}


def test_a_front_that_crosses_a_point_is_resolved_in_its_internal_variables():
    """The review's case: the flow reaches the point inside a step, its plastic and pinned strains turn,
    and its loss and entropy stay small beside the body's. Losses and entropies alone agree to a tenth
    of the tolerance between one substep and two, with the internal variables three times it apart. The
    point is held to the Gauss points' own acceptance, and follows the finely integrated state."""
    run, pull, shear = front_run()
    probe, material = run.probes[0], run.pb.material
    probe.advance(run, pull, None, 1.0)
    assert np.linalg.norm(probe.state["pbar"]) == 0  # still below its microscopic yield
    run._largest = dict(BODY)
    before, eps0 = probe.state, probe.eps
    path = section.StrainPath(eps0, eps0 + probe.strains(shear), 1.0)
    one, two, fine = (material.integrate(before, path, 1.0, np.array([n])) for n in (1, 2, 4096))
    travel = float(fine[2]["travel"][0])
    small, variables = errors(one[1], two[1], before, one[2], two[2], travel)
    assert small < 2e-3 and variables > 3e-2  # what the points were tested on before, and what they were not
    probe.advance(run, shear, None, 1.0)
    assert probe.used[0] > 1 and not probe.unresolved
    assert errors(probe.state, fine[1], before, two[2], fine[2], travel)[1] < 2e-2
    assert errors(two[1], fine[1], before, two[2], fine[2], travel)[1] > 5e-2  # the old acceptance would have kept this


def test_a_point_that_stays_apart_at_the_limit_is_reported_and_not_accepted():
    run, pull, shear = front_run(max_substeps=2)
    run.probes[0].advance(run, pull, None, 1.0)
    run._largest = dict(BODY)
    run.probes[0].advance(run, shear, None, 1.0)
    assert run.probes[0].unresolved > 1e-2 and run.probes[0].unresolved_points == 1
    c = config(None)
    _, whole, _, _ = run_config(c, say=lambda *a: None, write=False)
    at = "material substeps at the traced points"
    assert next(k for k in section.assess(c, whole)["checks"] if k["check"].startswith(at))["passed"]
    whole.probes[0].unresolved = run.probes[0].unresolved
    result = section.assess(c, whole)
    assert not next(k for k in result["checks"] if k["check"].startswith(at))["passed"]
    assert result["status"] == "NOT ACCEPTED"
    assert "WARNING: traced point 1 did not meet the same acceptance" in section.summary(c, whole.pb, whole)
