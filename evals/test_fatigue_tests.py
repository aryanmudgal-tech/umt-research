"""Offline tests for the DP600 fatigue tests read off Lee & Basaran (2022), Fig. 17 (tools/umt/fatigue_tests.py).

The points were read off the figure's image, so these check that they stay inside
its axes, that each kind is there in the number the figure shows, that they say
where they came from and that they are approximate, and that they agree with the
paper's own description of the figure. No API calls.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.umt import fatigue_tests as T  # noqa: E402


def test_the_points_lie_inside_the_axes_of_fig_17():
    for stress, cycles, kind in T.DP600_TESTS:
        assert 250e6 <= stress <= 340e6 and 1e4 <= cycles <= 1e11, (stress, cycles)
        assert kind in ("single crack", "multiple cracks", "run-out")


def test_each_kind_is_there_as_often_as_the_figure_shows_it():
    kinds = [kind for _, _, kind in T.DP600_TESTS]
    assert (kinds.count("single crack"), kinds.count("multiple cracks"), kinds.count("run-out")) == (13, 8, 5)


def test_they_agree_with_the_papers_description_of_the_figure():
    # "failures ... between about 330 MPa at about 4 x 10^4 cycles and about 265 MPa at a few times 10^6 cycles;
    # the run-outs sit at about 262-270 MPa near 10^7 cycles"
    failed = [(s, n) for s, n, kind in T.DP600_TESTS if kind != "run-out"]
    outs = [(s, n) for s, n, kind in T.DP600_TESTS if kind == "run-out"]
    assert max(s for s, _ in failed) > 328e6 and min(n for _, n in failed) < 5e4
    assert min(s for s, _ in failed) < 266e6 and max(n for _, n in failed) > 2e6
    assert all(261e6 <= s <= 270e6 and 7e6 <= n <= 1.3e7 for s, n in outs)


def test_they_say_where_they_came_from_and_that_they_are_approximate():
    assert "read off Lee & Basaran (2022), Fig. 17" in T.SOURCE and "approximate" in T.SOURCE
    found = T.for_test("DP600", 30)
    assert found["tests"] is T.DP600_TESTS and found["printed_source"] == "Lee & Basaran (2022), Section 4, p. 9"
    assert T.for_test("DP600", 20) is None and T.for_test("steel", 30) is None
