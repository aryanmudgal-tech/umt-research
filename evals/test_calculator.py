"""Offline tests for the agent's calculator (agent/calculator.py): arithmetic only, done by Python."""

import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agent.calculator import calculate  # noqa: E402


@pytest.mark.parametrize(
    "expression, value",
    [
        # the chapter quiz's own checks: Eq. 4.38's spring, TSI at m_s ds / R = ln 2, a plastic strain
        ("200 * 0.01 * (1 - 0.25)", 1.5),
        ("1 - exp(-ln(2))", 0.5),
        ("0.010 - 400e6 / 200e9", 0.008),
        ("300e6 * 0.001 / (7800 * 300)", 300e6 * 0.001 / (7800 * 300)),
        # as people write it
        ("2^3 × 1.5", 12.0),
        ("6.1×10^-18 · 2", 1.22e-17),
        ("−4 ÷ 2", -2.0),
        ("π * 0.0064^3 / 32 * 300e6", math.pi * 0.0064**3 / 32 * 300e6),
        ("sqrt(2) * log10(100)", math.sqrt(2) * 2),
    ],
)
def test_arithmetic_is_evaluated(expression, value):
    out = calculate(expression)
    assert out["value"] == pytest.approx(value, rel=1e-12)
    assert out["value_6_figures"] == f"{value:.6g}"


@pytest.mark.parametrize(
    "expression",
    ["__import__('os').system('ls')", "open('x')", "x + 1", "[1, 2]", "lambda: 1", "(1).real", "'a' * 3"],
)
def test_anything_but_arithmetic_is_refused(expression):
    assert "error" in calculate(expression)


def test_runaway_expressions_are_refused():
    assert "error" in calculate("9 ** 9 ** 9")
    assert "error" in calculate("10.0 ** 1000")
    assert "error" in calculate("1 / 0")
    assert "error" in calculate("1" * 600)
