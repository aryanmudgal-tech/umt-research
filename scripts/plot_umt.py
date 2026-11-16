"""Draw the stress and the TSI of one UMT finite element problem, from a description in a file.

From the folder that holds tools and scripts:

    python scripts/plot_umt.py problem.json

It solves the problem with tools/umt/problem.py, with every check its report
lists, prints that report, and saves the pictures as PNG files in a folder named
plots beside the description, or in a folder named after it:

    python scripts/plot_umt.py problem.json pictures

For every value the solver keeps at the Gauss points (the TSI, the stress a point
carries, the pristine stress, and in a static solution the axial stress sigma_xx
with its sign) there are two pictures: a map over the body, and the largest value
over the section at stations along the span. In fatigue a third picture shows the
largest TSI in the body against the cycles, and the seconds they take, at the
points where the solver stepped. A static solution with a TSI given as a formula
draws that TSI; a vibration or a time history keeps nothing over the body to draw.

A slender body is drawn with its depth stretched so that it can be seen; the axes
give the true sizes in mm. A three-dimensional body is seen from the side, each
place showing the value of largest size across the width, with its sign. Needs matplotlib as well as numpy
and scipy. The exit code is that of scripts/solve_umt.py: 0 if every check that
ran has passed, 1 if the result is not verified, 2 if the description could not
be solved. Offline: no model calls.
"""

import json
import re
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # files only: no window opens

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.tri import Triangulation  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.umt import problem  # noqa: E402

STATIONS = 101  # for the curves along the span; the report's table has 11


def _units(name, values):
    """A stress in MPa, a TSI as it is."""
    if "stress" in name:
        return values / 1e6, f"{name} (MPa)"
    return values, name


def _levels(values):
    """The colour levels of a map; a value that is the same everywhere still gets one."""
    low, high = float(values.min()), float(values.max())
    if high - low <= 1e-12 * max(abs(low), abs(high), 1e-300):
        pad = max(abs(low) * 1e-6, 1e-300)
        return np.array([low - pad, high + pad])
    # a little room at both ends, so that a plateau at the largest value is not left out of the top band
    pad = 1e-6 * (high - low)
    return np.linspace(low - pad, high + pad, 25)


def _file(folder, name):
    return folder / (re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_") + ".png")


def _save(figure, path):
    figure.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(figure)
    return path


def side_view(points, values, length, rows=24):
    """A body in three dimensions seen from the side: at each station and height, the value of largest size across the width.

    The value keeps its sign, so that a compressive stress shows its largest compression rather than
    its smallest. The meshes here are built along x, so the Gauss points of a slice share their x.
    """
    station = np.round(points[:, 0] / (1e-9 * length)).astype(np.int64)
    stations, column = np.unique(station, return_inverse=True)
    edges = np.linspace(points[:, 1].min(), points[:, 1].max(), rows + 1)
    row = np.clip(np.digitize(points[:, 1], edges) - 1, 0, rows - 1)
    largest, smallest = np.full((len(stations), rows), -np.inf), np.full((len(stations), rows), np.inf)
    np.maximum.at(largest, (column, row), values)
    np.minimum.at(smallest, (column, row), values)
    seen = np.isfinite(largest)
    largest = np.where(np.abs(smallest) > np.abs(largest), smallest, largest)
    x = np.broadcast_to((stations * 1e-9 * length)[:, None], largest.shape)
    y = np.broadcast_to(0.5 * (edges[:-1] + edges[1:])[None, :], largest.shape)
    return np.column_stack([x[seen], y[seen]]), largest[seen]


def draw_map(fields, name, title, folder):
    """The value at every Gauss point, over the body."""
    points, length = fields["points"], fields["length"]
    values, label = _units(name, fields["maps"][name])
    if points.shape[1] == 3:
        points, values = side_view(points, values, length)
        title += " (seen from the side: the largest in size across the width)"
    x = points[:, 0] * 1e3
    figure, axes = plt.subplots(figsize=(11, 3.6))
    if points.shape[1] == 1:
        order = np.argsort(x)
        axes.plot(x[order], values[order], color="tab:blue")
        axes.set_ylabel(label)
    else:
        # triangles found on the body's own proportions, then drawn at its true sizes
        y = points[:, 1] * 1e3
        span, depth = np.ptp(x) or 1.0, np.ptp(y) or 1.0
        triangles = Triangulation(x / span, y / depth).triangles
        shown = axes.tricontourf(Triangulation(x, y, triangles), values, levels=_levels(values), cmap="viridis")
        figure.colorbar(shown, ax=axes, label=label)
        axes.set_ylabel("y, up from the centre line (mm)")
    axes.set_xlabel("x along the body (mm)")
    axes.set_xlim(0, length * 1e3)
    axes.set_title(title)
    return _save(figure, _file(folder, f"map {name}"))


def draw_along(fields, name, title, folder):
    """The largest value over the section at stations along the span."""
    found = problem.along_the_span(fields["points"], fields["maps"][name], fields["length"], STATIONS)
    values, label = _units(name, np.array([value for _, value in found]))
    figure, axes = plt.subplots(figsize=(11, 3.6))
    axes.plot(np.array([x for x, _ in found]) * 1e3, values, color="tab:red", marker=".", markersize=3)
    axes.set_xlabel("x along the body (mm)")
    axes.set_ylabel(f"largest over the section:\n{label}")
    axes.set_xlim(0, fields["length"] * 1e3)
    axes.grid(alpha=0.3)
    axes.set_title(title)
    return _save(figure, _file(folder, f"along the span {name}"))


def draw_history(fields, title, folder):
    """The largest TSI in the body against the cycles, at the points where the solver stepped."""
    frequency = fields["frequency"]
    figure, axes = plt.subplots(figsize=(9, 4.8))
    for name, (cycles, index) in fields["histories"].items():
        axes.plot(cycles, index, marker="o", markersize=4, label=name)
    axes.set_yscale("log")
    axes.set_xlabel("cycles")
    axes.set_ylabel("largest TSI in the body")
    seconds = axes.secondary_xaxis("top", functions=(lambda n: n / frequency, lambda s: s * frequency))
    seconds.set_xlabel(f"seconds, at {frequency:.4g} Hz")
    axes.grid(alpha=0.3, which="both")
    axes.legend()
    axes.set_title(title, pad=28)
    return _save(figure, _file(folder, "largest TSI against cycles"))


def draw_sn(fields, title, folder):
    """Stress amplitude against cycles to crack initiation, as Figs. 16 and 17 of Lee & Basaran (2022) draw it.

    Each reading's lives, and a straight line through them that turns flat at the endurance
    limit; beside them, for DP600 at 30 Hz, the tests of Torabian et al. (2017) read off that
    paper's Fig. 17 (approximate) and the three lives it prints.
    """
    sn = fields["sn"]
    amplitudes = np.array(sn["amplitudes"]) / 1e6
    endurance = sn["endurance"] / 1e6
    figure, axes = plt.subplots(figsize=(10, 6))
    looks = {"A": dict(marker="o", color="tab:blue"), "B": dict(marker="s", color="tab:orange", mfc="none")}
    for reading, lives in sn["lives"].items():
        cracked = [(n, a) for n, a in zip(lives, amplitudes) if n is not None]
        if cracked:
            axes.semilogx(*zip(*cracked), ls="none", ms=7, label=f"UMT, reading {reading}", **looks[reading])
        fit = sn["fits"].get(reading)
        if fit:
            a, b = fit[0] / 1e6, fit[1] / 1e6
            knee = 10 ** ((endurance - a) / b)
            start = min(n for n, _ in cracked)
            axes.semilogx([start, knee, 1e11], [a + b * np.log10(start), endurance, endurance],
                          color=looks[reading]["color"], lw=1.6, ls="-" if reading == "A" else "--",
                          label=f"line through the lives, reading {reading}; knee at {knee:.3g} cycles")
    reference = sn.get("reference")
    if reference:
        kinds = {"single crack": dict(marker="^", color="navy", mfc="navy"),
                 "multiple cracks": dict(marker="^", color="navy", mfc="white"),
                 "run-out": dict(marker="^", color="cornflowerblue", mfc="lightsteelblue")}
        for kind, look in kinds.items():
            points = [(n, s / 1e6) for s, n, k in reference["tests"] if k == kind]
            axes.semilogx(*zip(*points), ls="none", ms=8, label=f"30 Hz test, {kind}", **look)
        printed = np.array(reference["printed"])
        axes.semilogx(printed[:, 1], printed[:, 0] / 1e6, "k*", ms=12,
                      label="lives printed by Lee & Basaran (2022), Section 4, p. 9")
        axes.text(0.01, -0.13, f"Tests: {reference['tests_source']}. {reference['conditions']}.",
                  transform=axes.transAxes, fontsize=8, color="0.3")
    axes.axhline(endurance, color="tab:red", lw=0.8, ls=":")
    axes.text(2e9, endurance + 1.2, f"endurance limit {endurance:.4g} MPa: no degradation below it",
              color="tab:red", fontsize=9, ha="center")
    low = min(float(amplitudes.min()), endurance)
    axes.set_xlim(1e4, 1e11)
    axes.set_ylim(min(250.0, low - 5), max(340.0, float(amplitudes.max()) + 5))
    axes.set_xlabel("cycles to crack initiation, N")
    axes.set_ylabel("stress amplitude (MPa)")
    axes.grid(alpha=0.3, which="both")
    axes.legend(fontsize=8, loc="upper right")
    axes.set_title(f"{title}\nstress amplitude against cycles to crack initiation, at {sn['frequency']:.4g} Hz")
    return _save(figure, _file(folder, "stress amplitude against cycles"))


def draw_curve(fields, name, title, folder):
    """One quantity against another, as Lee & Basaran (2022) draw the entropy of vacancies in Figs. 2 and 3."""
    curve = fields["curve"]
    figure, axes = plt.subplots(figsize=(8, 5))
    axes.plot(curve["x"], curve["series"][name], color="tab:blue", lw=2)
    axes.ticklabel_format(axis="y", style="sci", scilimits=(0, 0), useMathText=True)
    axes.set_xlabel(curve["x_label"])
    axes.set_ylabel(curve["y_label"])
    axes.set_xlim(float(curve["x"][0]), float(curve["x"][-1]))
    axes.grid(alpha=0.3)
    axes.set_title(f"{title}\n{name} against {curve['x_label'].split(' (')[0]}")
    return _save(figure, _file(folder, f"{name} against {curve['x_label'].split(' (')[0]}"))


def draw_all(fields, title, folder):
    """Every picture of a solution, saved in folder: [(what it shows, path)], or [] if it keeps nothing to draw."""
    saved = []
    for name in fields["maps"]:
        saved.append((f"{name}, over the body", draw_map(fields, name, f"{title}\n{name}", folder)))
        saved.append((f"{name}, along the span", draw_along(fields, name, f"{title}\n{name}, along the span", folder)))
    if fields["histories"]:
        history = draw_history(fields, f"{title}\nlargest TSI against cycles", folder)
        saved.append(("largest TSI against cycles", history))
    if fields.get("sn"):
        saved.append(("stress amplitude against cycles to crack initiation", draw_sn(fields, title, folder)))
    for name in (fields.get("curve") or {}).get("series", {}):
        against = fields["curve"]["x_label"].split(" (")[0]
        saved.append((f"{name} against {against}", draw_curve(fields, name, title, folder)))
    return saved


def main() -> int:
    if len(sys.argv) not in (2, 3):
        print(__doc__, file=sys.stderr)
        return 2
    description = Path(sys.argv[1])
    text = description.read_text()
    out = problem.solve(text)
    if "error" in out:
        print(out["error"], file=sys.stderr)
        return 2
    print(out["report"])
    fields = out["fields"]
    if not fields["maps"] and not fields.get("sn") and not fields.get("curve"):
        print("\nThis analysis keeps no stress or TSI over the body, so there is nothing to draw: "
              "pictures are made for static, fatigue and S-N solutions.")
        return 0 if out["passed"] else 1
    folder = Path(sys.argv[2]) if len(sys.argv) == 3 else description.parent / "plots"
    folder.mkdir(parents=True, exist_ok=True)
    title = json.loads(text).get("title") or "UMT finite element solution"
    print("\nPictures saved:")
    for _, path in draw_all(fields, title, folder):
        print(f"  {path}")
    if not out["passed"]:
        print("\nNOT VERIFIED: these pictures show a result that failed a check in the report above.")
    return 0 if out["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
