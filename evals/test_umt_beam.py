"""Offline tests for the 3d Timoshenko beam elements with fibre sections (tools/umt/beam.py).

The element is checked the way the continuum is: rigid motions strain nothing,
the mass is the physical mass with its rotary inertia, a uniform TSI softens the
beam by exactly 1 - Phi, and the supports stop every rigid motion. Against exact
answers of linear elasticity, which stay in these tests and never reach the
professor: a cantilever under a tip load (bending and shear), an axial pull, a
twist, and a slender beam that must not lock in shear. No API calls.
"""

import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.umt import beam, fem  # noqa: E402

STEEL = fem.Elastic(200e9, 0.3, 7850.0)
G = STEEL.modulus / (2 * (1 + STEEL.poisson))


def rectangle(length=2.0, height=0.2, width=0.1, elements=8, order=2, across=16):
    section = beam.rectangle_section(height, width, STEEL.poisson, across)
    return beam.BeamBody(length, elements, section, STEEL, order)


def solve(body, force, supports, phi=0.0):
    return fem.static(body, force, supports, phi).d


def tip(body, unknown, amount):
    f = np.zeros(body.ndof)
    f[body.mesh.sets["right end"][0] * beam.PER_NODE + unknown] = amount
    return f


def section_inertia(body):
    s = body.section
    return float((s.y**2 * s.area).sum()), float((s.z**2 * s.area).sum()), float(s.area.sum())


@pytest.mark.parametrize("order", [1, 2])
def test_rigid_motions_strain_nothing_and_the_supports_stop_them(order):
    body = rectangle(order=order)
    modes = body.rigid_modes()
    assert modes.shape[1] == 6
    assert np.abs(body.B @ modes).max() < 1e-9
    assert np.abs(body.stiffness() @ modes).max() < 1e-6 * abs(body.stiffness()).max()
    assert beam.simply_supported(body).restrains_the_body()
    loose = fem.Supports(body)
    for unknown in (0, 1, 2):  # a pin that leaves the beam free to twist
        loose.fix(body.mesh.sets["left end"], unknown)
    loose.fix(body.mesh.sets["right end"], 1).fix(body.mesh.sets["right end"], 2)
    assert not loose.restrains_the_body()


def test_the_mass_is_the_physical_mass_with_its_rotary_inertia():
    body = rectangle()
    M = body.mass()
    Iy, Iz, A = section_inertia(body)
    for direction in range(3):
        r = body.translation(direction)
        assert r @ M @ r == pytest.approx(STEEL.density * A * 2.0, rel=1e-12)
    twist = np.zeros(body.ndof)
    twist[3::6] = 1.0
    assert twist @ M @ twist == pytest.approx(STEEL.density * (Iy + Iz) * 2.0, rel=1e-12)


@pytest.mark.parametrize("height, length", [(0.2, 2.0), (0.4, 1.0)])
def test_a_cantilever_under_a_tip_load_bends_and_shears_as_elasticity_says(height, length):
    body = rectangle(length=length, height=height)
    I, _, A = section_inertia(body)
    P = 1e4
    d = solve(body, tip(body, 1, -P), beam.cantilever(body))
    exact = P * length**3 / (3 * STEEL.modulus * I) + P * length / (body.section.shear * G * A)
    assert -d[body.mesh.sets["right end"][0] * 6 + 1] == pytest.approx(exact, rel=1e-6)


def test_a_slender_beam_does_not_lock_in_shear():
    body = rectangle(length=200.0, elements=20)
    I, _, A = section_inertia(body)
    d = solve(body, tip(body, 1, -1.0), beam.cantilever(body))
    exact = 200.0**3 / (3 * STEEL.modulus * I) + 200.0 / (body.section.shear * G * A)
    assert -d[body.mesh.sets["right end"][0] * 6 + 1] == pytest.approx(exact, rel=1e-6)


def test_an_axial_pull_and_a_twist_of_a_round_bar():
    section = beam.round_section(0.05, STEEL.poisson)
    body = beam.BeamBody(1.0, 6, section, STEEL)
    A, polar = float(section.area.sum()), float(((section.y**2 + section.z**2) * section.area).sum())
    end = body.mesh.sets["right end"][0] * 6
    stretch = solve(body, tip(body, 0, 1e5), beam.cantilever(body))
    assert stretch[end] == pytest.approx(1e5 * 1.0 / (STEEL.modulus * A), rel=1e-9)
    turn = solve(body, tip(body, 3, 1e3), beam.cantilever(body))
    assert turn[end + 3] == pytest.approx(1e3 * 1.0 / (G * polar), rel=1e-9)  # a circle twists with j = 1


def test_a_uniform_tsi_softens_the_beam_by_exactly_one_minus_phi():
    body = rectangle()
    force = tip(body, 1, -1e4)
    pristine = solve(body, force, beam.cantilever(body))
    worn = solve(body, force, beam.cantilever(body), phi=0.3)
    assert np.abs(worn - pristine / 0.7).max() <= 1e-9 * np.abs(pristine).max() / 0.7  # rounding of the solve


def test_degraded_outer_fibres_soften_bending_more_than_the_middle_ones():
    body = rectangle()
    force = tip(body, 1, -1e4)
    outer = np.where(np.abs(body.points[:, 1]) > 0.08, 0.5, 0.0)
    middle = np.where(np.abs(body.points[:, 1]) < 0.02, 0.5, 0.0)
    end = body.mesh.sets["right end"][0] * 6 + 1
    deflection = lambda phi: -solve(body, force, beam.cantilever(body), phi)[end]
    assert deflection(outer) > 1.2 * deflection(middle) > 1.2 * deflection(0.0) * 0.99


def test_a_traction_on_an_end_section_is_its_force_and_moment():
    body = rectangle()
    I, _, A = section_inertia(body)
    pull = body.traction(body.mesh.sets["right end"], lambda X: np.column_stack([1e6 * X[:, 1] / I, 0 * X[:, 1], 0 * X[:, 1]]))
    end = body.mesh.sets["right end"][0] * 6
    assert pull[end + 5] == pytest.approx(-1e6, rel=1e-12) and abs(pull[end]) < 1e-6
    with pytest.raises(ValueError, match="end sections only"):
        body.traction(np.array([3]), [0.0, 1.0, 0.0])


def test_the_sections_hold_their_areas_and_elastic_factors():
    nu = STEEL.poisson
    square = beam.rectangle_section(0.3, 0.3, nu)
    assert square.area.sum() == pytest.approx(0.09, rel=1e-12)
    assert square.shear == pytest.approx(10 * 1.3 / (12 + 11 * 0.3))
    assert square.twist == pytest.approx(0.1406 * 0.3**4 / (0.3**4 / 6), rel=1e-3)  # J of a square, 0.1406 a^4
    circle = beam.round_section(0.0064, nu)
    assert circle.area.sum() == pytest.approx(math.pi * 0.0064**2 / 4, rel=1e-12)
    assert circle.twist == 1.0
    assert np.abs(square.y).max() > 0.99 * 0.15  # the outer fibres lie close to the faces, where fatigue starts


# ------------------------------------------------------------- fatigue, fibre by fibre


def test_pure_bending_fatigue_matches_the_fibre_section_it_is_built_from():
    # the same entropy source on the same fibres: the beam adds only the span, which pure bending leaves uniform
    from tools.umt import entropy, fatigue, fatigue_beam

    bar = fatigue_beam.RoundSection(0.0064)
    section = beam.round_section(0.0064, entropy.DP600.poisson_ratio, rings=bar.rings, sectors=bar.sectors)
    elastic = fem.Elastic(entropy.DP600.elastic_modulus, entropy.DP600.poisson_ratio, entropy.DP600.density)
    body = beam.BeamBody(0.025, 4, section, elastic)
    moment = 300e6 * bar.section_modulus
    force = np.zeros(body.ndof)
    force[body.mesh.sets["left end"][0] * 6 + 5] = moment
    force[body.mesh.sets["right end"][0] * 6 + 5] = -moment
    supports = beam.simply_supported(body)
    fibres = fatigue_beam.simulate_section(entropy.DP600, bar, fatigue_beam.bending(bar, 300e6), "B")
    out = fatigue.fatigue(body, force, supports, fatigue.MicroPlasticSource(entropy.DP600, "B"))
    assert out["cycles_to_failure"] == pytest.approx(fibres["cycles_to_failure"], rel=0.01)
    assert np.hypot(*out["failed_at"][1:]) > 0.99 * 0.0032  # at the surface
    carried = fatigue.fatigue(body, force, supports, fatigue.MicroPlasticSource(entropy.DP600, "A"))
    assert carried["cycles_to_failure"] is None and carried["final"]["phi_k"].max() == pytest.approx(0.15, abs=0.01)
