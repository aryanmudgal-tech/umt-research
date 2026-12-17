"""The ledger of the mechanisms: every physical source of JMPS Eqs. (8) and (57) apart and counted once,
the two histories by what drives them, and the flags that keep convergence apart from validity."""

import json
import math

import numpy as np

import umt_beam
from umt_beam import LOSSES, benchmark_material, run_config


def config(folder=None, force=-2500.0, **material):
    m = benchmark_material()
    for key, value in material.items():
        m[key] = {**m[key], **value} if isinstance(value, dict) else value
    return {"geometry": {"length": 0.2, "elements_along": 4,
                         "section": {"type": "rectangle", "width": 0.02, "depth": 0.02, "element_size": 0.01}},
            "material": m, "supports": [{"x": 0.0, "type": "fixed"}],
            "loads": [{"kind": "point", "x": 0.2, "force": [0, force, 0], "time": {"type": "half_sine", "t_d": 2e-3}}],
            "analysis": {"type": "dynamic", "dt": 1e-4, "steps": 24},
            "output": {"folder": str(folder) if folder else None, "monitor": [0.2, 0, 0], "probes": [[0.03, 0.009, 0.003]]}}


def test_every_source_is_counted_once_and_drives_the_histories_it_should():
    """Every mechanism on at once, with the temperature solved: Snoek C and N, the reduced relaxation,
    magnetic and dislocation pinning, microplasticity, both viscosities, the release and the structural
    reaction. The entropies of the sources, summed apart, are the change of the states' own."""
    c = config(eta_lattice=2e3, eta_eddy=1e3, thermal={"enabled": True},
               reaction={"enabled": True, "driving_force": 1e6, "curvature": 1e6, "mobility": 1e-5})
    _, run, _, _ = run_config(c, say=lambda *a: None, write=False)
    first, last = run.history[0], run.history[-1]
    report = umt_beam.mechanism_report(run)
    heat, entropy = report["record"]["heat_J"], report["record"]["entropy_J_per_K"]
    assert all(heat[name] > 0 for name in ("Snoek C", "Snoek N", "cyclic relaxation", "magnetic walls",
                                           "dislocation breakaway", "microplastic", "lattice viscosity",
                                           "eddy viscosity", "stiffness release", "structural reaction"))
    for group, names in (("relaxation", ("Snoek C", "Snoek N", "cyclic relaxation")),
                         ("pinning", ("magnetic walls", "dislocation breakaway")), ("microplastic", ("microplastic",)),
                         ("release", ("stiffness release",))):
        assert math.isclose(sum(heat[n] for n in names), last[f"loss_{group}"], rel_tol=1e-12)
    assert math.isclose(sum(heat.values()) - heat["structural reaction"], sum(last[f"loss_{k}"] for k in LOSSES), rel_tol=1e-12)
    # Eq. (57), by hand: release and reaction do not drive s_c; only microplasticity and the reaction drive s_k
    change = {k: last[k] - first[k] for k in ("entropy_generated", "entropy_c", "entropy_k")}
    assert math.isclose(sum(entropy.values()), change["entropy_generated"], rel_tol=1e-9)
    skipped = entropy["stiffness release"] + entropy["structural reaction"] + entropy["Fourier conduction"]
    assert math.isclose(sum(entropy.values()) - skipped, change["entropy_c"], rel_tol=1e-9)
    assert math.isclose(entropy["microplastic"] + entropy["structural reaction"], change["entropy_k"], rel_tol=1e-9)
    assert max(report["identities"].values()) < 1e-9
    assert report["drives"]["microplastic"] == ["s_c", "s_k"] and report["drives"]["stiffness release"] == []


def test_a_source_counted_twice_fails_the_ledger():
    _, run, _, _ = run_config(config(), say=lambda *a: None, write=False)
    name = next(k for k in run.acceptance["checks"] if k["check"].startswith("entropy ledger"))
    assert name["passed"]
    run.history[-1]["entropy_from_microplastic"] *= 2
    ledger = next(k for k in umt_beam.assess({}, run)["checks"] if k["check"].startswith("entropy ledger"))
    assert not ledger["passed"]


def test_convergence_and_validity_are_separate_flags(tmp_path):
    """A run can be converged and outside the model, or inside it and not converged."""
    _, strong, _, _ = run_config(config(tmp_path, -4000.0), say=lambda *a: None)
    _, weak, _, _ = run_config(config(force=-500.0), say=lambda *a: None, write=False)
    names = ("half the time step", "twice the elements along the length", "half the element size across the section")
    agree = {n: {"whole": {"total loss": 1e-3}, "local": {}} for n in names}
    differ = {**agree, names[1]: {"whole": {"total loss": 0.2}, "local": {}}}
    cases = {(run, flag): umt_beam.assess({}, run, studies)
             for run in (strong, weak) for flag, studies in (("CONVERGED", agree), ("NOT CONVERGED", differ), ("NOT STUDIED", None))}
    for (run, flag), result in cases.items():
        assert result["convergence"] == flag
        assert result["validity"]["status"] == ("OUTSIDE" if run is strong else "WITHIN")
        lines = umt_beam.acceptance_lines(result)
        assert any(line.startswith(f"Convergence: {flag}") for line in lines)
    text = (tmp_path / "summary.txt").read_text()
    assert "Physical model: OUTSIDE its range of validity" in text and "Convergence: NOT STUDIED" in text
    saved = json.loads((tmp_path / "mechanisms.json").read_text())
    assert saved["von_mises"]["ratio_to_macroscopic_yield"] > 1
    assert saved["von_mises"]["volume_fraction_above_macroscopic_yield"] > 0
    header = (tmp_path / "history.csv").read_text().splitlines()[0].split(",")
    for column in ("heat_snoek_c", "heat_magnetic_walls", "entropy_from_microplastic", "entropy_c", "entropy_k",
                   "volume_microplastic", "probe1_s_phys", "probe1_microplastic_strain"):
        assert column in header


def test_the_cycles_of_a_released_motion_run_from_extreme_to_extreme():
    class Run:
        monitor, s = 0, {"type": "dynamic", "initial": "release"}
        pb = type("P", (), {"loads": type("L", (), {"items": [{"time": {"type": "constant"}}]})})
        history = [{"time": t, "ux": 0.0, "uy": -2e-3 * math.exp(-3 * t) * math.cos(2 * math.pi * 50 * t), "uz": 0.0}
                   for t in [i * 2e-4 for i in range(231)]]
    ends = umt_beam.cycle_ends(Run)
    assert np.allclose(ends, [0.0, 0.02, 0.04], atol=1e-4)
