"""The numerical acceptance of the beam program: what an exploratory run says of itself, what a
strict run studies, and that it fails when a check does."""

import copy
import hashlib
import json
import math
from pathlib import Path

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
    c["material"]["eta_lattice"] = 1e11
    c["loads"][0]["time"] = {"type": "constant"}
    for preload, passed in (({"tolerance": None}, None), ({"tolerance": 1e-9, "max_steps": 20}, False)):
        c["analysis"] = {"type": "dynamic", "dt": 1e-4, "steps": 2, "initial": "release", "preload": preload}
        _, run, _, _ = run_config(c, say=lambda *a: None, write=False)
        (check,) = [x for x in run.acceptance["checks"] if x["check"].startswith("preparation")]
        assert check["passed"] is passed
        assert run.acceptance["status"] == ("NOT ACCEPTED" if passed is False else "NOT ASSESSED")


def test_the_vibration_frequency_is_read_from_the_monitored_motion():
    class Run:
        monitor = 0
        history = [{"time": t, "ux": 0.0, "uy": 2e-3 * math.cos(2 * math.pi * 50 * t) - 1e-3, "uz": 0.0}
                   for t in [i * 1e-4 for i in range(251)]]
    assert umt_beam.vibration_frequency(Run) == pytest.approx(50, rel=1e-4)
    Run.history = Run.history[:80]  # 8 ms of a 20 ms period: one crossing
    assert umt_beam.vibration_frequency(Run) is None
