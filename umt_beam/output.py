"""Results of a run: a CSV of the history, a plain-text summary, PNG plots and VTK files
(ParaView opens result.vtk and peak.vtk as quadratic hexahedra, with displacement, von
Mises stress, Phi_c and Phi_k)."""

import csv
import json
import math
from pathlib import Path

import numpy as np

SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
TEXT, MUTED, GRID = "#191919", "#666666", "#e6e6e6"


def write_all(folder, config, problem, run):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "inputs.json").write_text(json.dumps(config, indent=2))
    write_history(folder / "history.csv", run.history)
    write_vtk(folder / "result.vtk", problem, run.d, run.fields(), f"t = {run.history[-1]['time']:.6g} s")
    if run.peak is not None:
        write_vtk(folder / "peak.vtk", problem, run.peak["d"], run.peak["fields"],
                  f"largest monitor displacement, t = {run.peak['time']:.6g} s")
    text = summary(config, problem, run)
    (folder / "summary.txt").write_text(text)
    plots = []
    try:
        plots = plot_all(folder, problem, run)
    except ImportError:  # matplotlib is optional
        pass
    return text, plots


def write_history(path, history):
    keys = list(dict.fromkeys(k for row in history for k in row))
    with open(path, "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=keys)
        writer.writeheader()
        writer.writerows(history)


def write_vtk(path, problem, d, fields, title):
    mesh = problem.mesh
    u = d.reshape(-1, 3)
    lines = ["# vtk DataFile Version 3.0", f"UMT beam: {title}", "ASCII", "DATASET UNSTRUCTURED_GRID",
             f"POINTS {len(mesh.nodes)} double"]
    lines += [f"{x:.9g} {y:.9g} {z:.9g}" for x, y, z in mesh.nodes]
    lines.append(f"CELLS {len(mesh.elements)} {21 * len(mesh.elements)}")
    lines += ["20 " + " ".join(map(str, e)) for e in mesh.elements]
    lines.append(f"CELL_TYPES {len(mesh.elements)}")
    lines += ["25"] * len(mesh.elements)
    lines += [f"POINT_DATA {len(mesh.nodes)}", "VECTORS displacement double"]
    lines += [f"{a:.9g} {b:.9g} {c:.9g}" for a, b, c in u]
    lines.append(f"CELL_DATA {len(mesh.elements)}")
    for name, values in fields.items():
        lines += [f"SCALARS {name} double 1", "LOOKUP_TABLE default"]
        lines += [f"{v:.9g}" for v in values]
    Path(path).write_text("\n".join(lines) + "\n")


def _fmt(value, unit=""):
    return f"{value:.4g} {unit}".strip()


def summary(config, problem, run):
    pb, h = problem, run.history
    last = h[-1]
    props = pb.props
    p = pb.params
    lines = ["UMT 3-D beam analysis (Galerkin, 20-node hexahedra, 27 Gauss points)", ""]
    g = config["geometry"]
    lines += ["Geometry",
              f"  length {_fmt(g['length'], 'm')}, section {pb.mesh.section.name}",
              f"  area {_fmt(props['area'], 'm^2')}, I_z {_fmt(props['I_z'], 'm^4')}, "
              f"I_y {_fmt(props['I_y'], 'm^4')}, polar {_fmt(props['polar'], 'm^4')}",
              f"  the section was moved by (y, z) = ({pb.mesh.section.shift[0]:.6g}, {pb.mesh.section.shift[1]:.6g}) m "
              "so that its centroid lies on the beam axis",
              f"  mesh: {len(pb.mesh.elements)} elements, {len(pb.mesh.nodes)} nodes, {pb.model.ndof} unknowns, "
              f"{len(pb.mesh.section.quads)} cells across the section, {len(pb.mesh.stations) - 1} along the length",
              ""]
    lines += ["Material (all values as entered)",
              f"  E0 {_fmt(p.E0, 'Pa')}, nu {p.nu}, rho0 {_fmt(p.rho0, 'kg/m^3')}, T {_fmt(p.temperature, 'K')}, "
              f"T_ref {_fmt(p.T_ref, 'K')}, M_s {_fmt(p.molar_mass, 'kg/mol')}",
              f"  mu0 {_fmt(p.mu0, 'Pa')}, mu_b {_fmt(p.mu_b, 'Pa')}, K0 {_fmt(p.K0, 'Pa')}"]
    for b in p.relaxation:
        lines.append(f"  relaxation '{b.name}': mu {_fmt(b.strength, 'Pa')}, tau_ref {_fmt(b.tau_ref, 's')}, "
                     f"H {_fmt(b.enthalpy, 'J/mol')}, q {b.exponent}")
    for b in p.pinning:
        lines.append(f"  pinning '{b.name}': G {_fmt(b.strength, 'Pa')}, r0 {_fmt(b.threshold, 'Pa')}, "
                     f"Z {b.saturation:.4g}, q {b.exponent}")
    m = p.micro
    lines.append(f"  microplasticity: {'on' if m.enabled else 'off'}" + (
        f", sigma_y {_fmt(m.yield_stress, 'Pa')}, H {_fmt(m.hardening, 'Pa')}, f_max {m.f_max}, a0 {m.seed}, "
        f"{m.activation} activation" if m.enabled else ""))
    lines += [f"  lattice viscosity {_fmt(p.eta_lattice, 'Pa s')}, eddy viscosity {_fmt(p.eta_eddy, 'Pa s')}, "
              f"reaction power {_fmt(p.reaction_power, 'W/m^3')}",
              f"  initial Phi_c {p.phi_c0}, initial Phi_k {p.phi_k0}", ""]
    a = config["analysis"]
    lines += ["Analysis", "  " + ", ".join(f"{k} {v}" for k, v in a.items()),
              f"  {len(h) - 1} steps in {run.seconds:.1f} s, {run.newton_iterations} Newton iterations, "
              f"{run.factorizations} factorizations", ""]
    lines += [f"Results at t = {last['time']:.6g} s"]
    if "uy" in last:
        monitor = pb.mesh.nodes[run.monitor]
        lines.append(f"  monitor node at ({monitor[0]:.4g}, {monitor[1]:.4g}, {monitor[2]:.4g}) m: "
                     f"u = ({last['ux']:.4e}, {last['uy']:.4e}, {last['uz']:.4e}) m")
        if run.peak is not None:
            lines.append(f"  largest monitor displacement {run.peak['size']:.4e} m at t = {run.peak['time']:.6g} s")
    for i, s in enumerate(pb.supports):
        lines.append(f"  support {i + 1} ({s['type']} at x = {s['x']} m): reaction "
                     f"({last[f'support{i + 1}_Fx']:.4e}, {last[f'support{i + 1}_Fy']:.4e}, "
                     f"{last[f'support{i + 1}_Fz']:.4e}) N")
    lines += [f"  largest von Mises stress {_fmt(last['von_mises_max'] / 1e6, 'MPa')} (at a Gauss point)",
              f"  Phi_c: largest {last['phi_c_max']:.4e}, volume mean {last['phi_c_mean']:.4e}",
              f"  Phi_k: largest {last['phi_k_max']:.4e}, volume mean {last['phi_k_mean']:.4e}",
              f"  physical entropy generated {_fmt(last['entropy_generated'], 'J/K')}", ""]
    lines += ["Energy balance, spec Eq. (18)",
              f"  kinetic {_fmt(last['kinetic'], 'J')}, stored {_fmt(last['stored'], 'J')}, "
              f"external work {_fmt(last['work'], 'J')}, dissipated {_fmt(last['lost'], 'J')}"]
    for k in ("relaxation", "pinning", "microplastic", "lattice", "eddy", "release"):
        if last[f"loss_{k}"]:
            lines.append(f"    {k}: {_fmt(last[f'loss_{k}'], 'J')}")
    scale = max(abs(last["work"]), last["stored"] + last["kinetic"], last["lost"], 1e-300)
    worst = max(abs(r["energy_defect"]) for r in h)
    lines += [f"  largest imbalance over the run {worst:.3e} J ({worst / scale:.2e} of the energy in play)"]
    if any(r.get(f"J_ref_{c}") for r in h for c in "xyz"):
        lines += ["", "Reference impulse channels, spec Eq. (3)",
                  f"  J_ref = ({last['J_ref_x']:.4e}, {last['J_ref_y']:.4e}, {last['J_ref_z']:.4e}) N s, "
                  f"transmitted gc J_ref = ({last['J_tr_x']:.4e}, {last['J_tr_y']:.4e}, {last['J_tr_z']:.4e}) N s"]
    lines += ["", "Files: history.csv (every step), result.vtk and peak.vtk (ParaView), plots/*.png, "
              "inputs.json (rerun with: python -m umt_beam --input inputs.json)"]
    return "\n".join(lines) + "\n"


# ------------------------------------------------------------------ plots

def _style(ax, xlabel, ylabel):
    ax.set_xlabel(xlabel, color=MUTED)
    ax.set_ylabel(ylabel, color=MUTED)
    ax.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color("#bbbbbb")
    ax.tick_params(colors=MUTED)


def _lines(ax, t, series, dashed=()):
    """Draw named series in fixed slot order with a legend; up to four also get a label at their
    line's end, unless two of those labels would sit on top of each other."""
    ends = []
    for i, (name, values) in enumerate(series):
        values = np.asarray(values, float)
        ax.plot(t, values, color=SERIES[i % len(SERIES)], linewidth=2, label=name,
                linestyle="--" if name in dashed else "-")
        ends.append((name, values[-1]))
    if len(series) > 1:
        ax.legend(frameon=False, labelcolor=TEXT)
        lo, hi = ax.get_ylim()
        heights = sorted(v for _, v in ends)
        apart = all(b - a > 0.06 * (hi - lo) for a, b in zip(heights[:-1], heights[1:]))
        if len(series) <= 4 and apart:
            for name, value in ends:
                ax.annotate(name, (t[-1], value), xytext=(4, 0), textcoords="offset points", va="center",
                            color=TEXT, fontsize=8, annotation_clip=False)


def plot_all(folder, problem, run):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    out = Path(folder) / "plots"
    out.mkdir(exist_ok=True)
    h = run.history
    t = np.array([r["time"] for r in h])
    files = []

    def save(fig, name):
        fig.tight_layout()
        path = out / name
        fig.savefig(path, dpi=150)
        plt.close(fig)
        files.append(path)

    if "uy" in h[0]:
        fig, ax = plt.subplots(figsize=(7, 4))
        _lines(ax, t, [(f"u{c}", 1e3 * np.array([r[f"u{c}"] for r in h])) for c in "xyz"])
        node = problem.mesh.nodes[run.monitor]
        ax.set_title(f"Displacement of the node at x = {node[0]:.3g} m, y = {node[1]:.3g} m, z = {node[2]:.3g} m",
                     color=TEXT, loc="left", fontsize=10)
        _style(ax, "time (s)", "displacement (mm)")
        save(fig, "displacement.png")

    fig, (top, bottom) = plt.subplots(2, 1, figsize=(7, 6), sharex=True, gridspec_kw={"height_ratios": [3, 1]})
    energies = [("kinetic", [r["kinetic"] for r in h]), ("stored", [r["stored"] for r in h]),
                ("external work", [r["work"] for r in h]), ("dissipated", [r["lost"] for r in h])]
    # a series that is zero throughout (kinetic energy in a static run) is left out; external work is
    # dashed because, with little loss, it lies on top of the stored energy
    _lines(top, t, [(n, v) for n, v in energies if np.any(np.asarray(v) != 0)], dashed=("external work",))
    top.set_title("Energy (spec Eq. 18)", color=TEXT, loc="left", fontsize=10)
    _style(top, "", "energy (J)")
    bottom.plot(t, [r["energy_defect"] for r in h], color=SERIES[6], linewidth=2)
    bottom.set_title("imbalance: kinetic + stored change - work + dissipated", color=MUTED, loc="left", fontsize=9)
    _style(bottom, "time (s)", "J")
    save(fig, "energy.png")

    losses = [(k, [r[f"loss_{k}"] for r in h]) for k in ("relaxation", "pinning", "microplastic", "lattice",
                                                         "eddy", "release") if h[-1][f"loss_{k}"] > 0]
    if losses:
        fig, ax = plt.subplots(figsize=(7, 4))
        _lines(ax, t, losses)
        ax.set_title("Energy dissipated, by mechanism (cumulative)", color=TEXT, loc="left", fontsize=10)
        _style(ax, "time (s)", "energy (J)")
        save(fig, "losses.png")

    fig, (left, right) = plt.subplots(1, 2, figsize=(10, 4))
    _lines(left, t, [("largest", [r["phi_c_max"] for r in h]), ("volume mean", [r["phi_c_mean"] for r in h])])
    left.set_title("Impulse index Phi_c", color=TEXT, loc="left", fontsize=10)
    _style(left, "time (s)", "Phi_c")
    _lines(right, t, [("largest", [r["phi_k_max"] for r in h]), ("volume mean", [r["phi_k_mean"] for r in h])])
    right.set_title("Stiffness index Phi_k", color=TEXT, loc="left", fontsize=10)
    _style(right, "time (s)", "Phi_k")
    save(fig, "tsi.png")

    if problem.supports:
        fig, ax = plt.subplots(figsize=(7, 4))
        series = []
        for c in "xyz":
            total = np.array([sum(r[f"support{i + 1}_F{c}"] for i in range(len(problem.supports))) for r in h])
            if np.abs(total).max() > 0:
                series.append((f"F{c}", total / 1e3))
        _lines(ax, t, series or [("Fy", np.zeros_like(t))])
        ax.set_title("Sum of the support reactions", color=TEXT, loc="left", fontsize=10)
        _style(ax, "time (s)", "force (kN)")
        save(fig, "reactions.png")

    files.append(plot_section(out / "section.png", problem.mesh, plt))
    files.append(plot_deformed(out / "deformed.png", problem, run, plt))
    return files


def plot_section(path, mesh, plt):
    from matplotlib.collections import PolyCollection
    s = mesh.section
    fig, ax = plt.subplots(figsize=(5, 5))
    polys = [s.points[q][:, ::-1] for q in s.quads]  # draw z across, y up
    ax.add_collection(PolyCollection(polys, facecolors="#dceafa", edgecolors=SERIES[0], linewidths=0.6))
    ax.plot([0], [0], marker="+", color=TEXT, markersize=12)
    ax.set_aspect("equal")
    ax.autoscale()
    ax.set_title(f"Cross-section: {s.name}, {len(s.quads)} cells", color=TEXT, loc="left", fontsize=10)
    ax.annotate("+ centroid (the beam axis)", (0.0, -0.13), xycoords="axes fraction", color=MUTED, fontsize=8)
    _style(ax, "z (m)", "y (m)")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def plot_deformed(path, problem, run, plt):
    from matplotlib import cm, colors
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection

    mesh = problem.mesh
    d = run.peak["d"] if run.peak is not None else run.d
    fields = run.peak["fields"] if run.peak is not None else run.fields()
    when = run.peak["time"] if run.peak is not None else run.history[-1]["time"]
    u = d.reshape(-1, 3)
    span = np.ptp(mesh.nodes, axis=0).max()
    biggest = np.abs(u).max()
    scale = 0.1 * span / biggest if biggest > 0 else 1.0
    X = mesh.nodes + scale * u
    corners = mesh.elements[:, :8]
    faces = np.array([[0, 1, 2, 3], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]])
    every = corners[:, faces].reshape(-1, 4)
    owner = np.repeat(np.arange(len(corners)), 6)
    _, first, counts = np.unique(np.sort(every, axis=1), axis=0, return_index=True, return_counts=True)
    outside = first[counts == 1]
    vm = fields["von_mises"] / 1e6
    norm = colors.Normalize(vmin=0, vmax=max(vm.max(), 1e-12))
    cmap = plt.get_cmap("Blues")
    fig = plt.figure(figsize=(9, 4.5))
    ax = fig.add_subplot(projection="3d")
    polys = X[every[outside]][..., [0, 2, 1]]  # x along, z across, y up
    ax.add_collection3d(Poly3DCollection(polys, facecolors=cmap(norm(vm[owner[outside]])), edgecolors="#4a4a4a",
                                         linewidths=0.15))
    lo, hi = X.min(axis=0), X.max(axis=0)
    pad = 0.02 * (hi - lo).max()
    ax.set_xlim(lo[0] - pad, hi[0] + pad)
    ax.set_ylim(lo[2] - pad, hi[2] + pad)
    ax.set_zlim(lo[1] - pad, hi[1] + pad)
    extent = hi - lo + 2 * pad
    ax.set_box_aspect((extent[0], max(extent[2], 0.08 * extent[0]), max(extent[1], 0.08 * extent[0])))
    ax.set_xlabel("x (m)")
    ax.set_ylabel("z (m)", labelpad=8)
    ax.set_zlabel("y (m)")
    ax.set_yticks([round(lo[2], 3), round(hi[2], 3)])
    ax.set_zticks([round(lo[1], 3), round(hi[1], 3)])
    ax.view_init(elev=20, azim=-60)
    bar = fig.colorbar(cm.ScalarMappable(norm=norm, cmap=cmap), ax=ax, shrink=0.7)
    bar.set_label("von Mises stress, element mean (MPa)")
    ax.set_title(f"Deformed shape at t = {when:.4g} s, displacements x {scale:.3g}", color=TEXT, fontsize=10)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path
