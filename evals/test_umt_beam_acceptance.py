"""The numerical acceptance of the beam program: what an exploratory run says of itself, what a
strict run studies, and that it fails when a check does."""

import copy
import hashlib
import json
import math
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

import umt_beam
from umt_beam import NotAccepted, benchmark_material, main, run_config


def config(folder, steps=4, force=-500.0, **acceptance):
    """An elastic cantilever under a ramped end load, with its monitor away from any refinement trouble."""
    material = benchmark_material()
    material["relaxation"], material["pinning"] = [], []
    material["micro"]["enabled"] = False
    return {"geometry": {"length": 0.5, "elements_along": 8,
                         "section": {"type": "rectangle", "width": 0.04, "depth": 0.04, "element_size": 0.04}},
            "material": material, "supports": [{"x": 0.0, "type": "fixed"}],
            "loads": [{"kind": "point", "x": 0.5, "force": [0, force, 0], "time": {"type": "ramp", "t_ramp": 1.0},
                       "convention": "physical"}],
            "analysis": {"type": "static", "duration": 1.0, "steps": steps},
            "output": {"monitor": [0.5, 0.0, 0.0], "folder": str(folder)}, "acceptance": acceptance}


def test_an_exploratory_run_says_it_was_not_assessed(tmp_path):
    _, run, text, _ = run_config(config(tmp_path), say=lambda *a: None)
    assert run.acceptance["status"] == "NOT ASSESSED"
    assert "Numerical status: NOT ASSESSED" in text and "do not quote these results as converged" in text
    saved = json.loads((tmp_path / "acceptance.json").read_text())
    assert saved["status"] == "NOT ASSESSED" and saved["program"] == umt_beam.__version__
    digest = hashlib.sha256(Path(umt_beam.__file__).read_bytes()).hexdigest()
    assert saved["source_sha256"] == digest and digest in text
    assert len(saved["manuscripts"]) == 2


def test_a_strict_run_studies_the_step_and_the_mesh_and_is_accepted(tmp_path):
    _, run, text, _ = run_config(config(tmp_path, mode="strict", tolerance=2e-2), say=lambda *a: None)
    assert run.acceptance["status"] == "ACCEPTED" and all(c["passed"] for c in run.acceptance["checks"])
    studies = run.acceptance["studies"]
    assert set(studies) == {"half the time step", "twice the elements along the length",
                            "half the element size across the section"}
    for study in studies.values():
        assert {"largest displacement", "largest stored energy", "mean Phi_c", "mean Phi_k"} <= set(study["whole"])
        assert "largest von Mises stress" in study["local"]
    assert 0 < studies["twice the elements along the length"]["whole"]["largest displacement"] < 2e-2
    assert "Numerical status: ACCEPTED" in text


def test_a_strict_run_that_is_not_converged_fails_but_leaves_its_results_marked(tmp_path):
    c = config(tmp_path / "saved", mode="strict", tolerance=1e-6)
    with pytest.raises(NotAccepted, match="NOT ACCEPTED"):
        run_config(copy.deepcopy(c), say=lambda *a: None)
    assert "Numerical status: NOT ACCEPTED" in (tmp_path / "saved" / "summary.txt").read_text()
    # from the command line: --strict turns an exploratory input strict, and the exit code says it failed
    c["acceptance"] = {"mode": "exploratory", "tolerance": 1e-6}
    (tmp_path / "in.json").write_text(json.dumps(c))
    said = []
    assert main(["--input", str(tmp_path / "in.json"), "--strict", "--output", str(tmp_path / "cli")],
                say=lambda x="": said.append(str(x))) == 1
    assert any("FAIL" in line for line in said)
    assert json.loads((tmp_path / "cli" / "acceptance.json").read_text())["status"] == "NOT ACCEPTED"


def test_a_preparation_that_was_not_checked_or_did_not_converge_cannot_be_accepted(tmp_path):
    c = config(tmp_path)
    c["loads"][0]["time"] = {"type": "constant"}
    # elastic when unchecked, so nothing else fails; viscous when checked, so the preparation matters
    for preload, eta, passed in (({"tolerance": None}, 0.0, None), ({"tolerance": 1e-9, "max_steps": 20}, 1e11, False)):
        c["material"]["eta_lattice"] = eta
        c["analysis"] = {"type": "dynamic", "dt": 1e-4, "steps": 2, "initial": "release", "preload": preload}
        _, run, _, _ = run_config(c, say=lambda *a: None, write=False)
        (check,) = [x for x in run.acceptance["checks"] if x["check"].startswith("preparation")]
        assert check["passed"] is passed
        assert run.acceptance["status"] == ("NOT ACCEPTED" if passed is False else "NOT ASSESSED")


def test_a_large_chemical_ledger_cannot_hide_a_mechanical_error():
    """The numbers of the reacting benchmark: 211 J of chemical work against 0.019 J of mechanical loss.
    An imbalance of 1 mJ is nothing to the whole body's first law and 5 % of the damping: the
    mechanical energy and the work defect of Eq. (64) are each tested against the mechanical loss,
    and every energy check gives its imbalance in joules too."""
    row = {"time": 1.0, "kinetic": 0.0, "stored": 0.05, "work": 0.07, "lost": 0.019, "energy_defect": 1e-3,
           "path_work_beyond_steps": 0.0, "material_work_defect": 1e-4, "chemical_work": 211.0,
           "chemical_defect": 0.0, "first_law_defect": 1e-3, "heat_stored": 211.0, "entropy_generated": 1.0,
           "entropy_defect": 0.0}
    run = SimpleNamespace(history=[row], s={"type": "static"}, unresolved=0.0, preparation=None, applied_impulse=None,
                          thermal=object(), _sphys0=0.0)
    checks = {c["check"].split(",")[0].split(":")[0]: c for c in umt_beam.assess({}, run)["checks"]}
    law, mechanical = checks["first law of the whole body"], checks["mechanical energy"]
    assert law["passed"] and math.isclose(law["value"], 1e-3 / 211.0) and law["absolute"] == 1e-3
    assert not mechanical["passed"] and math.isclose(mechanical["value"], 1e-3 / 0.019)
    assert mechanical["absolute"] == 1e-3 and "over the mechanical loss" in mechanical["check"]
    defect = checks["material work defect"]
    assert defect["passed"] and math.isclose(defect["value"], 1e-4 / 0.019)
    row["material_work_defect"] = 1e-3
    assert umt_beam.assess({}, run)["status"] == "NOT ACCEPTED"
    lines = umt_beam.acceptance_lines(umt_beam.assess({}, run))
    assert any(line.startswith("  [FAIL] mechanical energy") and "1.000e-03 J" in line for line in lines)


def test_the_vibration_frequency_is_read_from_the_monitored_motion():
    class Run:
        monitor = 0
        history = [{"time": t, "ux": 0.0, "uy": 2e-3 * math.cos(2 * math.pi * 50 * t) - 1e-3, "uz": 0.0}
                   for t in [i * 1e-4 for i in range(251)]]
    assert umt_beam.vibration_frequency(Run) == pytest.approx(50, rel=1e-4)
    Run.history = Run.history[:80]  # 8 ms of a 20 ms period: one crossing
    assert umt_beam.vibration_frequency(Run) is None


def test_every_accepted_update_meets_the_work_defect_of_eq_64_at_every_point(monkeypatch):
    """JMPS Section 8.4: an update is accepted only when, at every point, the absolute substep work
    defects of Eq. (64) are within the tolerance of the update's loss. A released cantilever whose
    pinning branches reverse inside the steps, at 20 steps a cycle: without the test the defects add up
    to 1.6 times the loss of the run; with it, to under a percent."""
    c = config(None, force=-4000.0)
    c["material"] = benchmark_material()
    c["material"]["micro"]["enabled"] = False
    c["analysis"] = {"type": "dynamic", "dt": 5e-4, "steps": 12, "initial": "release", "max_substeps": 256}
    seen, worst = [0.0], []
    commit = umt_beam.Run._commit

    def checked(self, t, d, v, a, trial, *rest):
        losses, stored = trial[4], trial[5]
        total = sum(losses[k] for k in umt_beam.LOSSES)
        seen[0] = max(seen[0], float(total.max()))
        scale = total + 1e-2 * seen[0] + 1e-10 * float(np.abs(stored).max())
        worst.append(float((losses["defect_abs"] / scale).max()))
        return commit(self, t, d, v, a, trial, *rest)

    monkeypatch.setattr(umt_beam.Run, "_commit", checked)
    _, run, _, _ = run_config(c, say=lambda *a: None, write=False)
    assert run.history[-1]["loss_pinning"] > 0 and run.unresolved == 0
    assert max(worst) <= 1e-2 and run.substep_check["substeps_max"] > 64
    assert run.history[-1]["material_work_defect"] < 1e-2 * run.history[-1]["lost"]


def test_a_negative_heat_admitted_anywhere_fails_the_run():
    """JMPS Eq. (8): every source's heat in every accepted update is non-negative, at the Gauss points
    and at the traced points. A run that admitted -1 J/m^3 against 10 J/m^3 a step is not accepted."""
    _, run, _, _ = run_config(config(None), say=lambda *a: None, write=False)
    check = lambda r: next(c for c in umt_beam.assess({}, r)["checks"] if c["check"].startswith("admitted dissipation"))
    assert check(run)["passed"] and check(run)["value"] == 0
    run.negative_heat, run._largest = 1.0, {"loss": 10.0}
    assert not check(run)["passed"] and check(run)["value"] == 0.1
