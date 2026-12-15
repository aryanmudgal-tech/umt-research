"""Interior points of the beam program: the stress and the indices at a material point named by its
position, the same point in every mesh, read from the 27 Gauss points of the element that holds it."""

import json
import math

import numpy as np
import pytest

import umt_beam as section
from umt_beam import Model, Probe, benchmark_material, extrude, main, outcomes, run_config, stations


def mesh_and_model():
    mesh = extrude(section.rectangle(0.02, 0.03, 0.01), stations(0.2, 4))
    return mesh, Model(mesh, 7800.0)


def test_a_point_reads_any_quadratic_field_exactly_and_a_gauss_point_as_it_is():
    mesh, model = mesh_and_model()
    gauss = model.points.reshape(-1, 3)
    for point in ([0.031, 0.0042, -0.0071], [0.15, -0.0149, 0.0099], [0.2, 0.015, 0.01]):
        probe = Probe(model, mesh, point)
        assert np.allclose(probe.value(gauss), point, rtol=0, atol=1e-15)
        x, y, z = point
        assert math.isclose(probe.value(gauss[:, 0] * gauss[:, 1] + gauss[:, 2] ** 2), x * y + z ** 2, abs_tol=1e-15)
    probe = Probe(model, mesh, gauss[200])
    values = np.random.default_rng(0).normal(size=(len(gauss), 6))
    assert np.allclose(probe.value(values), values[200], rtol=0, atol=1e-12)
    with pytest.raises(ValueError, match="not inside the body"):
        Probe(model, mesh, [0.1, 0.02, 0.0])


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
    assert "interior points traced" in text and "point 1 at (0.13, 0.007, 0.003) m" in text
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
