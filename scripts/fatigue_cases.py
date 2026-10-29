"""Run the professor's first fatigue cases under both readings and draw them.

From the repository root:

    .venv/bin/python scripts/fatigue_cases.py

DP600 round bar, d = 6.4 mm, fully reversed at 30 Hz: axial and bending at
300 MPa nominal (M_a = pi d^3 / 32 x 300 MPa = 7.72 N m), then bending across
a range of nominal stresses. Each under reading A (driving stress = the stress
a fibre carries) and reading B (= the pristine stress at its strain). Writes
results/fatigue_cases.md and results/fatigue_cases.png (git ignores results/).
Offline: no model calls.
"""

import math
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from tools.umt import entropy as E  # noqa: E402
from tools.umt import fatigue_beam as F  # noqa: E402

BAR = F.RoundSection(0.0064)
NAMES = {"A": "Reading A: carried stress (1 - Phi) sigma0", "B": "Reading B: pristine stress sigma0"}


def life(out):
    if out["cycles_to_failure"] is not None:
        return f"{out['cycles_to_failure']:,.0f} cycles"
    last = out["history"][-1]
    if "still short" in (out["run_out_reason"] or ""):
        return f"no crack in {last['cycles']:.0e} cycles (TSI {last['max_index']:.2f}, still rising)"
    return f"no crack (TSI stops at {last['max_index']:.2f})"


def main() -> int:
    runs = {
        (load, reading): F.simulate_section(E.DP600, BAR, make(BAR, 300e6), reading)
        for load, make in (("axial", F.axial), ("bending", F.bending))
        for reading in F.READINGS
    }
    sweep = np.arange(275e6, 501e6, 25e6)
    curves = {
        reading: [F.simulate_section(E.DP600, BAR, F.bending(BAR, s), reading, max_cycles=1e8) for s in sweep]
        for reading in F.READINGS
    }

    figure, (left, middle, right) = plt.subplots(1, 3, figsize=(16, 4.8))
    for reading, colour in (("A", "tab:blue"), ("B", "tab:red")):
        history = runs[("bending", reading)]["history"]
        left.plot([h["cycles"] for h in history], [h["max_index"] for h in history], color=colour, label=NAMES[reading])
    left.axhline(E.PAPER_CRITICAL, color="grey", ls=":", lw=1)
    left.set(xlabel="cycles", ylabel="TSI of the outer fibre", title="Bending, 300 MPa nominal (M_a = 7.72 N m)",
             xlim=(0, 4e5))  # reading A levels off long before it stops, at about 3.6e7 cycles
    left.legend(fontsize=8)

    radius = BAR.diameter / 2
    for reading, colour in (("A", "tab:blue"), ("B", "tab:red")):
        final = runs[("bending", reading)]["final"]
        on_axis = np.abs(final["y"]) < 1e-12
        order = np.argsort(final["z"][on_axis])
        z = final["z"][on_axis][order] / radius
        middle.plot(z, np.abs(final["carried"][on_axis][order]) / 1e6, color=colour, label=f"{reading}: carried stress")
    middle.axhline(E.DP600.micro_yield / 1e6, color="grey", ls=":", lw=1)
    middle.text(-0.98, E.DP600.micro_yield / 1e6 + 5, "micro yield 260 MPa", fontsize=8, color="grey")
    middle.set(xlabel="z / R across the section", ylabel="stress amplitude, MPa",
               title="Where each run ends: stress across the bar")
    middle.legend(fontsize=8)

    for reading, colour in (("A", "tab:blue"), ("B", "tab:red")):
        points = [(out["cycles_to_failure"], s / 1e6) for out, s in zip(curves[reading], sweep) if out["cycles_to_failure"]]
        if points:
            right.semilogx(*zip(*points), "o-", color=colour, label=NAMES[reading])
    right.axhline(F.MACRO_YIELD_DP600 / 1e6, color="grey", ls=":", lw=1)
    right.text(right.get_xlim()[0] * 1.05, F.MACRO_YIELD_DP600 / 1e6 + 4, "macro yield 440 MPa: above it the model's elastic assumption fails",
               fontsize=7, color="grey")
    right.set(xlabel="cycles to crack initiation", ylabel="nominal bending stress amplitude, MPa",
              title="Bending S-N curve (no point = no crack)")
    right.legend(fontsize=8)
    figure.tight_layout()
    out_dir = REPO / "results"
    out_dir.mkdir(exist_ok=True)
    figure.savefig(out_dir / "fatigue_cases.png", dpi=150)

    lines = ["# DP600 bar, d = 6.4 mm, fully reversed at 30 Hz, 300 MPa nominal", "",
             "| Load | Reading A (carried stress) | Reading B (pristine stress) |", "|---|---|---|"]
    for load in ("axial", "bending"):
        lines.append(f"| {load} | {life(runs[(load, 'A')])} | {life(runs[(load, 'B')])} |")
    lines += ["", "Bending, nominal stress sweep:", "", "| Nominal stress | A | B |", "|---|---|---|"]
    for i, s in enumerate(sweep):
        flags = ["" if not curves[r][i]["beyond_yield"] else " (beyond macro yield)" for r in "AB"]
        lines.append(f"| {s / 1e6:.0f} MPa | {life(curves['A'][i])}{flags[0]} | {life(curves['B'][i])}{flags[1]} |")
    (out_dir / "fatigue_cases.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"\nwrote {out_dir / 'fatigue_cases.png'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
