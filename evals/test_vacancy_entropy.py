"""Offline tests for the entropy of vacancies against temperature (tools/umt/vacancy_entropy.py).

Lee & Basaran (2022), Eqs. (9), (11) and (13) with the values of its Table 1: these
check that Eq. (13) gives back the concentrations the paper prints in Eq. (14), that
both entropies start at zero at room temperature and rise ever faster with it, as its
Figs. 2 and 3 draw them, and the sizes the printed equations give. No API calls.
"""

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.umt import vacancy_entropy as V  # noqa: E402


def test_eq_13_gives_back_the_concentrations_printed_in_eq_14():
    assert V.concentration(298.0) == pytest.approx(6.1e-18, rel=0.01)
    assert V.concentration(398.0) == pytest.approx(2.35e-13, rel=0.005)


def test_both_entropies_start_at_zero_and_rise_ever_faster_with_temperature():
    T = np.linspace(298.0, 398.0, 101)
    for mechanism in (V.configurational, V.vibrational):
        values = mechanism(T)
        assert abs(values[0]) < 1e-20
        assert np.all(np.diff(values) > 0) and np.all(np.diff(values, 2) > 0)


def test_the_printed_equations_give_these_sizes_at_398_k():
    # Table 3 gives about 1e-7 and 1e-8; the printed equations give some sixty times more, which the report says
    assert V.configurational(398.0) == pytest.approx(8.02e-6, rel=0.01)
    assert V.vibrational(398.0) == pytest.approx(6.62e-7, rel=0.01)
    assert V.sites() == pytest.approx(8.513e28, rel=1e-3)  # N_A rho / A_w, in a cubic metre
