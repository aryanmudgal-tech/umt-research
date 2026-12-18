"""Figures for the ninth review, from the finished runs of run_review10.py (it runs nothing).

    .venv/bin/python benchmarks/umt_beam/plot_review10.py

writes into figures/ beside this file:
  review10_refinement.png  the cycle's total and microplastic loss against the elements along, both
                           supports, with the limit of the three finest levels where they show one
  review10_profiles.png    microplastic strain, Phi_k and the largest von Mises stress at the fixed
                           points on the top surface, and Phi_k through the depth at x = 20 mm, at the
                           finest level, both supports
  review10_maps.png        Phi_k and the microplastic strain over the x-y plane by the attachment
                           (z = 0), at the finest level, both supports
"""

import csv
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.tri as mtri  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
import run_review10 as r  # noqa: E402

SUPPORTS = {"springs": ("Springs (E/t, G/t)", "#257de0", "o"), "meshed": ("Meshed elastic layer", "#f47230", "s")}
TEXT, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
BLUES = LinearSegmentedColormap.from_list(
    "blue", ["#ffffff", "#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"])

plt.rcParams.update({"font.size": 9, "axes.edgecolor": MUTED, "axes.labelcolor": TEXT, "xtick.color": MUTED,
                     "ytick.color": MUTED, "axes.titlesize": 9.5, "axes.titleweight": "bold",
                     "axes.titlecolor": TEXT, "axes.spines.top": False, "axes.spines.right": False,
                     "legend.frameon": False, "savefig.dpi": 200, "savefig.bbox": "tight"})


def runs():
    keep = HERE / "runs" / r.u.source_sha256()[:16]
    out = {}
    for kind in SUPPORTS:
        for a in r.ALONG:
            f = keep / f"review10_{kind}_{a}.json"
            if f.exists():
                out[kind, a] = json.loads(f.read_text())
    return out


def grid(ax):
    ax.grid(True, color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)


def refinement(data, path):
    fig, axes = plt.subplots(1, 2, figsize=(8.2, 3.3))
    for ax, q, title in zip(axes, ("total loss", "microplastic loss"),
                            ("Total loss of the 12 ms cycle, ΔW_total", "Microplastic loss, ΔW_μ")):
        for kind, (label, colour, marker) in SUPPORTS.items():
            alongs = [a for a in r.ALONG if (kind, a) in data]
            values = [1e3 * data[kind, a]["row"][q] for a in alongs]
            ax.plot(alongs, values, color=colour, linewidth=2, marker=marker, markersize=6,
                    markeredgecolor="white", markeredgewidth=1, label=label, zorder=3)
            fits = [f for f in r.order(alongs, values) if f[1]] if len(alongs) >= 3 else []
            if fits:
                _, p, limit = fits[-1]
                ax.axhline(limit, color=colour, linewidth=1, linestyle=(0, (4, 3)), zorder=2)
                ax.annotate(f"limit {limit:.2f} mJ, order {p:.1f} (levels {'-'.join(map(str, fits[-1][0]))})",
                            (r.ALONG[0], limit), xytext=(0, 3 if kind == "meshed" else -3), textcoords="offset points",
                            ha="left", va="bottom" if kind == "meshed" else "top", color=TEXT, fontsize=7.5)
        ax.set_xscale("log", base=2)
        ax.set_xticks(r.ALONG, [str(a) for a in r.ALONG])
        ax.minorticks_off()
        ax.set_xlabel("Elements along n  (n/2 through the depth, 40 n time steps)")
        ax.set_ylabel("mJ")
        ax.set_title(title, loc="left")
        grid(ax)
    axes[0].legend(loc="lower right")
    fig.suptitle("Joint refinement of the 12 ms cycle; dashed: limit of the three finest levels", x=0.01,
                 ha="left", fontsize=10, fontweight="bold", color=TEXT)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def profiles(data, a, path):
    top = [n for n in r.NAMES if n.startswith("top x")]
    xs = [1e3 * x for x in r.TOP]
    deep = ["top x = 20 mm", *(n for n in r.NAMES if n.startswith("x = 20 mm"))]
    ys = [9.9, *(1e3 * y for y in r.DEEP)]
    fig, axes = plt.subplots(2, 2, figsize=(8.2, 6.0))
    panels = [(axes[0, 0], "microplastic strain", 1e6, "Microplastic strain on the top surface", "× 1e-6"),
              (axes[0, 1], "phi_k", 1e6, "Φk on the top surface", "× 1e-6"),
              (axes[1, 0], "largest von Mises", 1e-6, "Largest von Mises stress on the top surface", "MPa")]
    for ax, q, scale, title, unit in panels:
        for kind, (label, colour, marker) in SUPPORTS.items():
            if (kind, a) not in data:
                continue
            v = [scale * data[kind, a]["points"][n][q] for n in top]
            ax.plot(xs, v, color=colour, linewidth=2, marker=marker, markersize=6, markeredgecolor="white",
                    markeredgewidth=1, label=label)
        ax.set_xscale("log")
        ax.set_xticks(xs, [f"{x:g}" for x in xs])
        ax.minorticks_off()
        ax.set_xlabel("Distance from the attached face x (mm), at y = 9.9 mm, z = 0")
        ax.set_ylabel(unit)
        ax.set_title(title, loc="left")
        grid(ax)
    axes[1, 0].axhline(250, color=MUTED, linewidth=1, linestyle=(0, (4, 3)))
    axes[1, 0].annotate("macroscopic yield, 250 MPa", (xs[-1], 250), xytext=(0, -4), textcoords="offset points",
                        ha="right", va="top", color=MUTED, fontsize=8)
    ax = axes[1, 1]
    for kind, (label, colour, marker) in SUPPORTS.items():
        if (kind, a) not in data:
            continue
        v = [1e6 * data[kind, a]["points"][n]["phi_k"] for n in deep]
        ax.plot(v, ys, color=colour, linestyle="none", marker=marker, markersize=8, markeredgecolor="white",
                markeredgewidth=1, label=label)  # points only: nothing is known between them
    ax.set_xlabel("Φk × 1e-6")
    ax.set_ylabel("Height y (mm), at x = 20 mm, z = 0")
    ax.set_title("Φk through the depth (the points only)", loc="left")
    grid(ax)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper right", ncol=2, bbox_to_anchor=(1.0, 1.0))
    fig.suptitle(f"Fixed points at the end of the 12 ms record, {r.name(a)}", x=0.01, ha="left",
                 fontsize=10, fontweight="bold", color=TEXT)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def field(kind):
    with open(HERE / "histories" / f"{kind}_finest_field.csv") as f:
        rows = list(csv.DictReader(f))
    return {k: np.array([float(row[k]) for row in rows]) for k in rows[0]}


def maps(path, a, reach=0.1):
    fields = {kind: field(kind) for kind in SUPPORTS}
    fig, axes = plt.subplots(2, 2, figsize=(8.2, 4.4), sharex=True, sharey=True)
    for row, (q, scale, label) in enumerate((("phi_k", 1e6, "Φk"), ("microplastic_strain", 1e6, "Microplastic strain"))):
        top = max(scale * f[q][(np.abs(f["z"]) < 1e-6) & (f["x"] <= reach)].max() for f in fields.values())
        for col, (kind, f) in enumerate(fields.items()):
            ax = axes[row, col]
            keep = (np.abs(f["z"]) < 1e-6) & (f["x"] <= reach)
            x, y, v = 1e3 * f["x"][keep], 1e3 * f["y"][keep], scale * f[q][keep]
            shade = ax.tripcolor(mtri.Triangulation(x, y), v, shading="gouraud", cmap=BLUES, vmin=0, vmax=top)
            ax.set_title(f"{label}, {'springs' if kind == 'springs' else 'meshed layer'}", loc="left")
            ax.set_aspect("auto")
            if row == 1:
                ax.set_xlabel("x (mm) from the attached face")
            if col == 0:
                ax.set_ylabel("y (mm)")
        fig.colorbar(shade, ax=axes[row, :], shrink=0.9, pad=0.02).set_label("× 1e-6", color=TEXT)
    fig.suptitle(f"At the end of the 12 ms record, z = 0, the first {1e3 * reach:g} mm, {r.name(a)} "
                 "(Gauss-point values)", x=0.01, ha="left", fontsize=10, fontweight="bold", color=TEXT)
    fig.savefig(path)
    plt.close(fig)


def main():
    data = runs()
    finest = max(a for (kind, a) in data if (("springs", a) in data and ("meshed", a) in data))
    out = HERE / "figures"
    out.mkdir(exist_ok=True)
    refinement(data, out / "review10_refinement.png")
    profiles(data, finest, out / "review10_profiles.png")
    # the fields are written by the kept runs, at 32 x 16 (16 x 8 before those were run)
    maps(out / "review10_maps.png", max(a for a in (16, 32) if ("springs", a) in data))
    print(f"finest level with both supports: {r.name(finest)}; figures in {out}")


if __name__ == "__main__":
    main()
