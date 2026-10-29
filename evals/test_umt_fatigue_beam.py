"""Offline tests for beam fatigue by unified mechanics theory (tools/umt/fatigue_beam.py).

The bar is the professor's first case: DP600, d = 6.4 mm, fully reversed at
30 Hz, 300 MPa nominal, axially and in bending. The tests hold the fibre model
to the paper's material point where the two must agree (axial load), to the
section's equilibrium, and to the two readings of the driving stress. No API calls.
"""

import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.umt import entropy as E  # noqa: E402
from tools.umt import fatigue_beam as F  # noqa: E402

BAR = F.RoundSection(0.0064)


def test_the_fibres_fill_the_circle_and_reach_its_surface():
    y, z, area = BAR.fibres()
    assert area.sum() == pytest.approx(BAR.area, rel=1e-12)
    radius = BAR.diameter / 2
    assert z.max() > 0.998 * radius  # within 0.2 % of the surface, where a crack starts
    assert np.isclose(y[np.argmax(z)], 0.0, atol=1e-12)  # that fibre is on the axis
    assert BAR.section_modulus == pytest.approx(math.pi * 0.0064**3 / 32)


def test_axial_load_under_reading_a_is_the_papers_material_point():
    # every fibre degrades alike and carries N/A whatever its TSI
    out = F.simulate_section(E.DP600, BAR, F.axial(BAR, 300e6), "A")
    assert out["cycles_to_failure"] == pytest.approx(E.simulate(E.DP600, 300e6)["cycles_to_failure"], rel=1e-3)


def test_each_reading_has_a_starting_tsi_that_gives_the_papers_life():
    assert F.calibrated_seed(E.DP600, "A") == pytest.approx(E.PAPER_SEED, rel=0.01)
    assert F.calibrated_seed(E.DP600, "B") == pytest.approx(F.SEED_B, rel=0.01)
    out = F.simulate_section(E.DP600, BAR, F.axial(BAR, 300e6), "B")
    assert out["cycles_to_failure"] == pytest.approx(1.4e5, rel=0.01)


def test_bending_under_reading_a_stops_where_the_carried_stress_reaches_micro_yield():
    out = F.simulate_section(E.DP600, BAR, F.bending(BAR, 300e6), "A")
    assert out["cycles_to_failure"] is None
    assert "micro yield" in out["run_out_reason"]
    last = out["history"][-1]
    assert last["max_index"] == pytest.approx(0.15, abs=0.01)
    assert last["max_carried"] == pytest.approx(E.DP600.micro_yield, rel=1e-3)


def test_bending_under_reading_b_starts_a_crack_at_the_surface():
    out = F.simulate_section(E.DP600, BAR, F.bending(BAR, 300e6), "B")
    assert out["cycles_to_failure"] == pytest.approx(2.05e5, rel=0.02)
    y, z = out["failed_at"]
    assert abs(z) > 0.998 * BAR.diameter / 2 and abs(y) < 1e-9


@pytest.mark.parametrize("reading", F.READINGS)
def test_the_degraded_section_still_carries_the_applied_moment(reading):
    out = F.simulate_section(E.DP600, BAR, F.bending(BAR, 300e6), reading)
    _, _, area = BAR.fibres()
    final = out["final"]
    moment = float((final["carried"] * final["z"] * area).sum())
    assert moment == pytest.approx(F.bending(BAR, 300e6)[1], rel=1e-9)
    assert abs(float((final["carried"] * area).sum())) < 1e-6  # and no axial force


def test_the_life_does_not_depend_on_the_block_size_or_the_fibre_count():
    base = F.simulate_section(E.DP600, BAR, F.bending(BAR, 300e6), "B")["cycles_to_failure"]
    half = F.simulate_section(E.DP600, BAR, F.bending(BAR, 300e6), "B", max_step=0.005)["cycles_to_failure"]
    fine_bar = F.RoundSection(0.0064, rings=48, sectors=192)
    fine = F.simulate_section(E.DP600, fine_bar, F.bending(fine_bar, 300e6), "B")["cycles_to_failure"]
    assert half == pytest.approx(base, rel=0.005)
    assert fine == pytest.approx(base, rel=0.005)


def test_below_the_micro_yield_stress_nothing_degrades():
    out = F.simulate_section(E.DP600, BAR, F.bending(BAR, 250e6), "B")
    assert out["cycles_to_failure"] is None and out["history"][-1]["cycles"] == 0


def test_a_result_outside_the_elastic_assumption_says_so():
    assert F.simulate_section(E.DP600, BAR, F.bending(BAR, 300e6), "B")["beyond_yield"] is False
    assert F.simulate_section(E.DP600, BAR, F.bending(BAR, 500e6), "A")["beyond_yield"] is True


def test_an_unknown_reading_is_refused():
    with pytest.raises(ValueError):
        F.simulate_section(E.DP600, BAR, F.axial(BAR, 300e6), "C")
