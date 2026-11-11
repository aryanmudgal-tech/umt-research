"""Offline tests for fatigue by the UMT finite element equations (tools/umt/fatigue.py).

The driver takes Lee & Basaran's entropy source to every Gauss point of a body.
Two earlier models that share none of its mechanics stand against it: the paper's
material point (tools/umt/entropy.py) and the fibre section
(tools/umt/fatigue_beam.py). DP600, d = 6.4 mm, fully reversed at 30 Hz. No API calls.
"""

import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.umt import entropy as E  # noqa: E402
from tools.umt import fatigue as F  # noqa: E402
from tools.umt import fatigue_beam as FB  # noqa: E402
from tools.umt import fem  # noqa: E402
from tools.umt import mesh as msh  # noqa: E402

DIAMETER, LENGTH, RADIUS = 0.0064, 0.025, 0.0032
AREA = math.pi * DIAMETER**2 / 4
DP600 = fem.Elastic(E.DP600.elastic_modulus, E.DP600.poisson_ratio, E.DP600.density)
BAR = FB.RoundSection(DIAMETER)


def chord(X):
    return 2 * np.sqrt(np.maximum(RADIUS**2 - X[:, 1] ** 2, 0.0))


def axial_bar(stress=300e6):
    body = fem.Body(msh.bar(LENGTH, 4, order=1), fem.Elastic(E.DP600.elastic_modulus, 0.0, E.DP600.density), section=AREA)
    supports = fem.Supports(body).fix(body.mesh.sets["left end"], 0)
    return body, body.traction(body.mesh.sets["right end"], [stress]), supports


def bent_bar(moment, nx=8, ny=16):
    """The bar in two dimensions, its width at each depth the chord of the circle, under end moments."""
    body = fem.Body(msh.rectangle(LENGTH, DIAMETER, nx, ny), DP600, section=chord)
    inertia = float((body.points[:, 1] ** 2 * body.volume).sum()) / LENGTH
    pull = lambda sign: (lambda X: np.column_stack([sign * moment * X[:, 1] / inertia, 0 * X[:, 1]]))
    force = body.traction(body.mesh.sets["right end"], pull(-1.0)) + body.traction(body.mesh.sets["left end"], pull(1.0))
    return body, force, fem.simply_supported(body)


def source(reading, **options):
    return F.MicroPlasticSource(E.DP600, reading, **options)


def test_axial_load_under_the_carried_stress_is_the_papers_material_point():
    out = F.fatigue(*axial_bar(), source("A"))
    assert out["cycles_to_failure"] == pytest.approx(E.simulate(E.DP600, 300e6)["cycles_to_failure"], rel=1e-3)


def test_axial_load_under_the_pristine_stress_gives_the_papers_life_with_its_own_seed():
    out = F.fatigue(*axial_bar(), source("B"))
    assert out["cycles_to_failure"] == pytest.approx(1.4e5, rel=0.01)


def test_bending_under_the_pristine_stress_matches_the_fibre_section_at_the_surface():
    moment = 300e6 * BAR.section_modulus
    out = F.fatigue(*bent_bar(moment), source("B"))
    fibres = FB.simulate_section(E.DP600, BAR, FB.bending(BAR, 300e6), "B")
    # the continuum has what the fibres have not: the ends, which take about 2 % off the life
    assert out["cycles_to_failure"] == pytest.approx(fibres["cycles_to_failure"], rel=0.03)
    x, y = out["failed_at"]
    assert abs(y) > 0.99 * RADIUS


def test_bending_under_the_carried_stress_stops_where_the_fibre_section_stops():
    moment = 300e6 * BAR.section_modulus
    body, force, supports = bent_bar(moment)
    out = F.fatigue(body, force, supports, source("A"))
    assert out["cycles_to_failure"] is None
    assert "micro yield" in out["run_out_reason"]
    # away from the ends, whose fixed pattern of end stress cannot shed load as the TSI rises
    middle = np.abs(body.points[:, 0] - LENGTH / 2) < LENGTH / 4
    assert out["final"]["phi_k"][middle].max() == pytest.approx(0.15, abs=0.01)


def test_the_degraded_section_still_carries_the_applied_moment():
    moment = 300e6 * BAR.section_modulus
    body, force, supports = bent_bar(moment)
    out = F.fatigue(body, force, supports, source("B"))
    middle = np.abs(body.points[:, 0] - LENGTH / 2) < LENGTH / 8
    carried = out["final"]["carried"][:, 0]
    measured = float((carried * body.points[:, 1] * body.volume)[middle].sum()) / (LENGTH / 4)
    assert abs(measured) == pytest.approx(moment, rel=0.01)


def test_a_simply_supported_bar_under_a_uniform_load_cracks_at_the_surface_near_midspan():
    q = 8 * 300e6 * BAR.section_modulus / LENGTH**2
    body = fem.Body(msh.rectangle(LENGTH, DIAMETER, 24, 16), DP600, section=chord)
    force = body.body_force([0.0, -q / AREA])
    out = F.fatigue(body, force, fem.simply_supported(body), source("B"))
    x, y = out["failed_at"]
    assert out["cycles_to_failure"] is not None
    assert abs(x - LENGTH / 2) < 0.1 * LENGTH and abs(y) > 0.99 * RADIUS
    index = out["final"]["phi_k"]
    assert index[np.abs(body.points[:, 0] - LENGTH / 2) < LENGTH / 24].max() > 10 * index[body.points[:, 0] < LENGTH / 24].max()


def test_inertia_is_kept_in_the_steady_response():
    # M d'' + K_k d = F sin(wt) has the amplitude F / (K_k - w^2 M) with nothing dropped
    body = fem.Body(msh.bar(0.5, 1, order=1), fem.Elastic(210e9, 0.0, 7894.0), section=3e-4)
    supports = fem.Supports(body).fix(body.mesh.sets["left end"], 0)
    K, M = 210e9 * 3e-4 / 0.5, 7894.0 * 3e-4 * 0.5 / 3
    natural = math.sqrt(K / M) / (2 * math.pi)
    stress = 100e6  # below micro yield, so it stays at its first state
    out = F.fatigue(body, np.array([0.0, stress * 3e-4]), supports, source("A"), frequency=0.5 * natural)
    expected = stress * 3e-4 / (K * (1 - E.PAPER_SEED) - (2 * math.pi * 0.5 * natural) ** 2 * M)
    assert out["history"][0]["peak_displacement"] == pytest.approx(expected, rel=1e-6)


def test_below_the_micro_yield_stress_nothing_degrades():
    out = F.fatigue(*axial_bar(250e6), source("B"))
    assert out["cycles_to_failure"] is None and out["history"][-1]["cycles"] == 0


def test_the_life_does_not_depend_on_the_block_size():
    moment = 300e6 * BAR.section_modulus
    base = F.fatigue(*bent_bar(moment), source("B"))["cycles_to_failure"]
    half = F.fatigue(*bent_bar(moment), source("B"), max_step=0.005)["cycles_to_failure"]
    assert half == pytest.approx(base, rel=0.01)


def test_the_life_settles_as_the_mesh_is_refined():
    moment = 300e6 * BAR.section_modulus
    coarse = F.fatigue(*bent_bar(moment, ny=16), source("B"))["cycles_to_failure"]
    fine = F.fatigue(*bent_bar(moment, ny=24), source("B"))["cycles_to_failure"]
    assert fine == pytest.approx(coarse, rel=0.02)


def test_a_time_limit_stops_the_run_and_says_so():
    out = F.fatigue(*bent_bar(300e6 * BAR.section_modulus), source("A"), max_seconds=0.0)
    assert out["cycles_to_failure"] is None and "time" in out["run_out_reason"]


def test_a_result_beyond_macro_yield_says_so():
    assert F.fatigue(*axial_bar(300e6), source("A"))["beyond_yield"] is False
    assert F.fatigue(*axial_bar(500e6), source("A"))["beyond_yield"] is True


def test_supports_that_move_are_refused():
    body, force, supports = axial_bar()
    supports.values = supports.values + 1e-6
    with pytest.raises(ValueError, match="at rest"):
        F.fatigue(body, force, supports, source("A"))


def test_an_unknown_reading_is_refused():
    with pytest.raises(ValueError):
        F.fatigue(*axial_bar(), source("C"))


# ------------------------------------------------------------- reusing a factorization


def nearby_systems(count=6, step=0.01, seed=0):
    """A stiffness-like matrix and copies of it a little softer at random places, as K_k between blocks."""
    rng = np.random.default_rng(seed)
    body, force, supports = bent_bar(1.0)
    free = supports.free
    systems = []
    index = np.zeros(body.volume.shape)
    for _ in range(count):
        A = fem._part(body.stiffness(index), free, free)
        systems.append(A)
        index = np.minimum(index + step * rng.random(index.shape), 0.9)
    return systems, rng.standard_normal(len(free))


def solve_with(solver, A, b):
    return solver.solve(lambda x: A @ x, lambda: A, b)


def test_a_reused_factorization_gives_the_direct_answer_with_few_factorizations():
    systems, b = nearby_systems()
    solver = F.Nearby()
    for A in systems:
        direct = fem._factor(A).solve(b)
        assert np.linalg.norm(solve_with(solver, A, b) - direct) <= 1e-9 * np.linalg.norm(direct)
    assert solver.factored == 1  # the first matrix's factorization served all six


def test_a_matrix_that_moved_too_far_is_factored_again():
    systems, b = nearby_systems(count=2)
    solver = F.Nearby()
    solve_with(solver, systems[0], b)
    far = systems[0] * 3.0  # every correction would shrink the error by only two thirds
    direct = fem._factor(far).solve(b)
    assert np.linalg.norm(solve_with(solver, far, b) - direct) <= 1e-9 * np.linalg.norm(direct)
    assert solver.factored == 2


def test_the_assembled_matrix_is_asked_for_only_to_be_factored():
    systems, b = nearby_systems()
    assembled = []
    solver = F.Nearby()
    for A in systems:
        solver.solve(lambda x, A=A: A @ x, lambda A=A: assembled.append(A) or A, b)
    assert len(assembled) == solver.factored == 1


def test_reusing_the_factorization_changes_no_life(monkeypatch):
    body, force, supports = bent_bar(7.72, nx=8, ny=8)
    reused = F.fatigue(body, force, supports, source("B"))

    class EveryTime(F.Nearby):
        def solve(self, times, assemble, b):
            self.lu = None  # factor afresh for every block, as before the reuse
            return super().solve(times, assemble, b)

    monkeypatch.setattr(F, "Nearby", EveryTime)
    direct = F.fatigue(body, force, supports, source("B"))
    # D agrees to a part in 1e10, and a life answers about twenty times as strongly to the stress
    assert reused["cycles_to_failure"] == pytest.approx(direct["cycles_to_failure"], rel=1e-8)
    # the odds of the TSI grow exponentially with the work, which magnifies it again; the report shows 3 figures
    assert np.allclose(reused["final"]["phi_k"], direct["final"]["phi_k"], rtol=1e-6, atol=1e-12)
    assert reused["factorizations"] < direct["factorizations"] == 2 * len(direct["history"]) - 1
