"""The attachment layer: a support whose springs per unit area replace the rigid clamp, so that the end
of the beam has no singular stress and the loss there has a limit the mesh can reach."""

import json
import math

import numpy as np
import pytest

import umt_beam as section
from umt_beam import Microplastic, Problem, SteelParameters, benchmark_material, extrude, main, run_config, solve, stations

LAYER = {"x": 0.0, "type": "layer", "thickness": 0.02, "E": 200e9, "nu": 0.3}


def pulled(force, support, along=8, size=0.01):
    mesh = extrude(section.rectangle(0.02, 0.02, size), stations(0.4, along))
    loads = [{"kind": "point", "x": 0.4, "force": force, "time": {"type": "ramp", "t_ramp": 1.0}}]
    pb = Problem(mesh, SteelParameters(micro=Microplastic(enabled=False)), [support], loads)
    return solve(pb, {"type": "static", "duration": 1.0, "steps": 1}, monitor=[0.4, 0, 0])


def test_the_layer_gives_way_by_its_springs_and_carries_the_load():
    """Under an axial force the end face moves F t / (E A); under a force across the tip it turns by
    F L t / (E I); and the springs return the whole load."""
    A, I, L, t = 0.02 ** 2, 0.02 ** 4 / 12, 0.4, 0.02
    run = pulled([1000.0, 0, 0], LAYER)
    face = run.pb.mesh.station_nodes(0)
    assert math.isclose(run.d.reshape(-1, 3)[face, 0].mean(), 1000 * t / (200e9 * A), rel_tol=1e-2)
    assert math.isclose(run.history[-1]["support1_Fx"], -1000.0, rel_tol=1e-9)
    run = pulled([0, -100.0, 0], LAYER)
    held, u = run.history[-1], run.d.reshape(-1, 3)[face]
    assert math.isclose(np.polyfit(run.pb.mesh.nodes[face, 1], u[:, 0], 1)[0], 100 * L * t / (200e9 * I), rel_tol=2e-2)
    assert math.isclose(held["support1_Fy"], 100.0, rel_tol=1e-9)
    # its energy, elastic, is in the balance: the work of the load is what the beam and the layer store
    assert 0 < held["stored_in_supports"] < held["stored"]
    assert math.isclose(held["work"], held["stored"], rel_tol=1e-9) and abs(held["energy_defect"]) < 1e-9 * held["work"]


def test_a_vanishing_layer_is_a_clamp():
    thin = pulled([0, -100.0, 0], {**LAYER, "thickness": 1e-7}).history[-1]
    fixed = pulled([0, -100.0, 0], {"x": 0.0, "type": "fixed"}).history[-1]
    assert math.isclose(thin["uy"], fixed["uy"], rel_tol=1e-4)


def test_a_layer_sits_on_an_end_and_has_a_stiffness():
    with pytest.raises(ValueError, match="on an end of the beam"):
        pulled([0, -100.0, 0], {**LAYER, "x": 0.2})
    with pytest.raises(ValueError, match="positive thickness"):
        pulled([0, -100.0, 0], {**LAYER, "thickness": 0.0})


def test_a_rectangle_takes_a_size_for_its_depth_and_one_for_its_width():
    s = section.build_section({"type": "rectangle", "width": 0.02, "depth": 0.02, "element_size": [0.0025, 0.02]})
    assert len(s.quads) == 8 and math.isclose(s.properties()["I_z"], 0.02 ** 4 / 12, rel_tol=1e-12)
    with pytest.raises(ValueError, match="only a rectangle"):
        section.build_section({"type": "circle", "diameter": 0.02, "element_size": [0.0025, 0.02]})


def test_the_program_asks_for_the_layer_and_for_two_element_sizes(tmp_path):
    answers = {"Element size": "0.005, 0.02", "width": "0.02", "depth": "0.02", "Thickness t": "10 mm", "Young's modulus of the layer": "70 GPa", "Beam length": "0.4",
               "Run the analysis": "n"}
    shown = []

    def ask(prompt):
        if prompt.startswith("  choose"):
            title = next(line for line in reversed(shown) if line and not line.startswith("  "))
            return {"Cross-section:": "rectangle", "Supports:": "attached"}.get(title, "")
        return next((v for k, v in answers.items() if v and k in prompt), "")

    assert main(["--output", str(tmp_path)], ask=ask, say=shown.append) == 0
    saved = json.loads((tmp_path / "inputs.json").read_text())
    assert saved["supports"] == [{"x": 0.0, "type": "layer", "thickness": 0.01, "E": 70e9, "nu": 0.3}]
    assert saved["geometry"]["section"]["element_size"] == [0.005, 0.02]


def test_an_attached_beam_dissipates_by_microplasticity_below_its_macroscopic_yield():
    """One slow cycle of a distributed load, 240 MPa nominal at the attachment: the microscopic yield
    stress of 155 MPa is passed, the macroscopic 250 MPa is not. Every source is counted once, and
    the microplastic strain lies in the outer fibres by the support."""
    c = {"geometry": {"length": 0.4, "elements_along": 8,
                      "section": {"type": "rectangle", "width": 0.02, "depth": 0.02, "element_size": [0.005, 0.02]}},
         "material": benchmark_material(), "supports": [LAYER],
         "loads": [{"kind": "line", "x1": 0.0, "x2": 0.4, "force_per_length": [0, -4000.0, 0],
                    "time": {"type": "harmonic", "frequency": 1.0}}],
         "analysis": {"type": "static", "duration": 1.25, "steps": 30}, "output": {"monitor": [0.4, 0, 0]}}
    _, run, _, _ = run_config(c, say=lambda *a: None, write=False)
    last, report = run.history[-1], section.mechanism_report(run)
    assert last["loss_microplastic"] > 0 and last["volume_above_yield"] == 0
    assert 155e6 < run.peak_stress.max() < 250e6
    assert run.acceptance["validity"]["status"] == "WITHIN" and run.acceptance["convergence"] == "NOT STUDIED"
    assert len(report["cycles"]) == 1 and report["cycles"][0]["heat_J"]["microplastic"] > 0
    assert max(report["identities"].values()) < 1e-9
    sites = report["microplastic"]
    assert 0 < sites["active_volume_fraction"] < 0.2 and abs(sites["at"][1]) > 0.008 and sites["at"][0] < 0.05
    text = section.summary(c, run.pb, run)
    assert "Physical model: WITHIN" in text and "elastic layer 0.02 m thick" in text and "cycle 1 (" in text
    assert "singular" not in text.split("Energy balance")[1]
    assert np.isclose(sum(report["record"]["heat_J"].values()), last["lost"], rtol=1e-12)


# ---------------------------------------------------------------- the layer meshed in elements of its own

def bent(support, along=16, deep=8, material=None):
    """The attached beam's 0.4 m bar under 4 kN/m, static, elastic unless a material is given."""
    c = {"geometry": {"length": 0.4, "elements_along": along,
                      "section": {"type": "rectangle", "width": 0.02, "depth": 0.02, "element_size": [0.02 / deep, 0.02]}},
         "material": material or {**benchmark_material(), "relaxation": [], "pinning": [], "micro": {"enabled": False}},
         "supports": [support],
         "loads": [{"kind": "line", "x1": 0.0, "x2": 0.4, "force_per_length": [0, -4000.0, 0], "time": {"type": "ramp", "t_ramp": 1.0}}],
         "analysis": {"type": "static", "duration": 1.0, "steps": 1}, "output": {"monitor": [0.4, 0, 0]}}
    return run_config(c, say=lambda *a: None, write=False)[1]


def test_a_meshed_layer_is_elastic_lossless_and_held_at_its_base():
    run = bent({**LAYER, "meshed": 4})
    pb, last = run.pb, run.history[-1]
    assert np.isclose(pb.mesh.stations[0], -0.02) and pb.in_layer.sum() == 4 * 8 * 27
    assert math.isclose(last["support1_Fy"], 1600.0, rel_tol=1e-7)  # the base returns the whole load
    # the layer's energy is elastic and in the balance, and none of the specimen's reports includes it
    assert 0 < last["stored_in_supports"] < last["stored"] and abs(last["energy_defect"]) < 1e-7 * last["work"]
    assert run.layer_peak > run.peak_stress.max() == run.peak_stress[pb.specimen].max()
    assert not run.peak_stress[pb.in_layer].any()


def test_the_springs_and_the_meshed_layer_agree_for_a_thin_layer():
    """Deflection, the turn of the end face, the reaction and the largest stress of the specimen: the
    springs E/t and G/t against the layer meshed in 4 elements, at 20 mm, the benchmark's layer."""
    springs, meshed = bent(LAYER), bent({**LAYER, "meshed": 4})
    a, b = springs.history[-1], meshed.history[-1]
    assert math.isclose(a["uy"], b["uy"], rel_tol=1.5e-2)
    assert math.isclose(a["support1_Fy"], b["support1_Fy"], rel_tol=1e-9)
    assert math.isclose(springs.peak_stress.max(), meshed.peak_stress.max(), rel_tol=3e-2)
    thin = bent({**LAYER, "thickness": 0.005}).history[-1]["uy"], bent({**LAYER, "thickness": 0.005, "meshed": 2}).history[-1]["uy"]
    # thinner, the base holding the layer's sides makes it a little stiffer than E/t: 0.2 % at 5 mm
    assert math.isclose(*thin, rel_tol=3e-3)


@pytest.mark.xfail(strict=True, reason="the springs E/t and G/t miss the layer's own bending, which grows with t: "
                                       "at 40 mm the tip deflections differ by 4 %")
def test_the_springs_hold_for_a_thick_layer_to_one_percent():
    thick = {**LAYER, "thickness": 0.04}
    assert math.isclose(bent(thick).history[-1]["uy"], bent({**thick, "meshed": 4}).history[-1]["uy"], rel_tol=1e-2)


def test_a_meshed_layer_loses_nothing_while_the_steel_by_it_does():
    """One slow cycle past the microscopic yield stress: the layer's points keep their initial state and
    dissipate nothing, the steel next to them does, and every heat admitted is positive."""
    c = {"geometry": {"length": 0.4, "elements_along": 8,
                      "section": {"type": "rectangle", "width": 0.02, "depth": 0.02, "element_size": [0.005, 0.02]}},
         "material": benchmark_material(), "supports": [{**LAYER, "meshed": 2}],
         "loads": [{"kind": "line", "x1": 0.0, "x2": 0.4, "force_per_length": [0, -4000.0, 0],
                    "time": {"type": "harmonic", "frequency": 1.0}}],
         "analysis": {"type": "static", "duration": 1.0, "steps": 24}, "output": {"monitor": [0.4, 0, 0]}}
    _, run, _, _ = run_config(c, say=lambda *a: None, write=False)
    inside = run.pb.in_layer
    assert not run.loss_density[inside].any() and not run.slip[inside].any() and run.slip[~inside].any()
    assert np.all(run.state["gc"][inside] == 1) and np.all(run.state["gk"][inside] == 1)
    assert run.history[-1]["loss_microplastic"] > 0
    admitted = next(c for c in run.acceptance["checks"] if c["check"].startswith("admitted dissipation"))
    assert admitted["passed"] and admitted["value"] <= 1e-9
    assert max(section.mechanism_report(run)["identities"].values()) < 1e-9
    assert "meshed in 2 elements" in section.summary(c, run.pb, run)
    with pytest.raises(ValueError, match="lies in the meshed attachment layer"):
        run_config({**c, "output": {"monitor": [0.4, 0, 0], "probes": [[-0.01, 0.0, 0.0]]}}, say=lambda *a: None, write=False)
