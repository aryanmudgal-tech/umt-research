"""The studies of version 6.4 on the attached beam (attached_beam.json), for the ninth review.

    .venv/bin/python benchmarks/umt_beam/run_review10.py [processes]

writes results_review10.txt beside this file, and fields and histories of the finest runs in histories/.

1. The attachment checked: the springs per unit area (E/t, G/t) against the layer meshed in elements of
   its own, linear elastic and lossless, held at its base. Static and elastic first (deflection, turn of
   the end face, reaction, stresses by the attachment), then the cycle of the benchmark itself.
2. Joint refinement of mesh and time step at six levels, n x n/2 elements and 40 n steps for n = 4, 8,
   12, 16, 24 and 32, with both supports, and 17 points fixed in space: along the top surface, through
   the depth at x = 20 mm, and at corners. The value at each point apart from the largest over the body.
   From each three successive levels, the observed order of convergence and the limit it implies.
3. The microscopic yield stress: 50, 100, 150, 200, 220 and 240 MPa, each at up to five levels; when and
   where the microplastic increment first becomes nonzero; 100 and 220 MPa over three cycles, whether it
   persists.
4. The attachment's thickness: the cycle with layers of 10, 20 and 40 mm, springs and meshed, at 16 x 8,
   to tell the support's own effect from the error of the springs.

Every finished run is kept in runs/ under the SHA-256 of umt_beam.py.
"""

import csv
import json
import math
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

for name in ("VECLIB_MAXIMUM_THREADS", "OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ.setdefault(name, "1")

import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
import umt_beam as u  # noqa: E402
from run_benchmarks import table  # noqa: E402

RECORD, DEPTH = 0.012, 0.02
ALONG = (4, 8, 12, 16, 24, 32)  # elements along; n/2 through the depth and 40 n steps over the 12 ms
TOP = (0.001, 0.005, 0.01, 0.02, 0.04, 0.08, 0.16, 0.3)  # x of the points on the top surface, y = 9.9 mm
DEEP = (0.008, 0.006, 0.004, 0.0, -0.0099)  # y of the points through the depth at x = 20 mm
CORNERS = ((0.001, 0.0099, 0.0099), (0.02, 0.0099, 0.0099))
# the two points of the earlier versions first, then the surface, the depth and the corners
PROBES = [(0.02, 0.009, 0.003), (0.21, 0.004, 0.003), *((x, 0.0099, 0.0) for x in TOP),
          *((0.02, y, 0.0) for y in DEEP), *CORNERS]
NAMES = ["P1 (20, 9, 3) mm", "P2 (210, 4, 3) mm", *(f"top x = {1e3 * x:g} mm" for x in TOP),
         *(f"x = 20 mm, y = {1e3 * y:g} mm" for y in DEEP), "corner x = 1 mm", "corner x = 20 mm"]
YIELDS = {50: (4, 8, 16), 100: (4, 8, 16), 150: (4, 8, 16), 200: (4, 8, 16, 24, 32),
          220: (4, 8, 16, 24, 32), 240: (4, 8, 16)}  # sigma_y^mu, MPa: the levels run (155 MPa is B3)
CYCLES = ((100, 8), (220, 8), (200, 16), (220, 16))  # three cycles: sigma_y^mu and the level
THICK = (0.01, 0.02, 0.04)  # the layer's thickness in B8, m, at 16 x 8
KEPT = {("springs", 32): "springs_finest", ("meshed", 32): "meshed_finest"}


def level(along):
    return along, along // 2, 40 * along


def name(along):
    a, d, s = level(along)
    return f"{a}x{d}, {s} st"


def config(along, edit):
    along, deep, steps = level(along)
    c = json.loads((HERE / "attached_beam.json").read_text())
    c["geometry"]["elements_along"] = along
    c["geometry"]["section"]["element_size"] = [DEPTH / deep, DEPTH]
    record = edit.get("record", RECORD)
    steps = int(round(steps * record / RECORD))
    c["analysis"].update(dt=record / steps, steps=steps)
    c["output"]["probes"] = [list(p) for p in PROBES]
    if "yield" in edit:
        c["material"]["micro"]["yield_stress"] = edit["yield"] * 1e6
    thick = edit.get("thickness", 0.02)
    c["supports"][0]["thickness"] = thick
    if edit.get("meshed"):  # elements through the layer, about the beam's along: 1, 1, 1, 2, 3, 4 for 20 mm
        c["supports"][0]["meshed"] = max(1, round(along * thick * 1e3) // 160)
    return c


def cyclic(job):
    """One run of the benchmark: (elements along, edit, kept name or None)."""
    along, edit, keep = job
    c = config(along, edit)
    onset = {}
    commit, step = u.Run._commit, u.Run.static_step

    def watch(self, t, d, v, a, trial, *rest):  # where and when the first microplastic increment appears
        slip = trial[4]["slip"]
        phase = "preload" if self.preparation is None else "record"
        if phase not in onset and slip.max() > 0:
            i = int(slip.argmax())
            onset[phase] = {"at": [float(q) for q in self.pb.model.points.reshape(-1, 3)[i]],
                            "points": int((slip > 0).sum()),
                            **({"load_fraction": self._scale} if phase == "preload" else {"time": float(t)})}
        return commit(self, t, d, v, a, trial, *rest)

    def scaled(self, *args, scale=None, **kw):
        self._scale = scale
        return step(self, *args, scale=scale, **kw)

    u.Run._commit, u.Run.static_step = watch, scaled
    try:
        problem, run, _, _ = u.run_config(c, say=lambda *a: None, write=False)
    finally:
        u.Run._commit, u.Run.static_step = commit, step
    h, report = run.history, u.mechanism_report(run)
    last, names = h[-1], u._slugs(u.source_names(problem.params))
    heat = report["record"]["heat_J"]
    entropy = {k: last[f"entropy_from_{s}"] for k, s in zip(heat, names)}
    row = {"total loss": last["lost"], **{f"{k} loss": v for k, v in heat.items() if v},
           **{f"{k} entropy": v for k, v in entropy.items() if v},
           "physical entropy": last["entropy_generated"], "int rho0 s_c dV": last["entropy_c"],
           "int rho0 s_k dV": last["entropy_k"], "vibration frequency": u.vibration_frequency(run),
           "largest von Mises stress": report["von_mises"]["max_Pa"],
           "  over macroscopic yield": report["von_mises"]["ratio_to_macroscopic_yield"],
           "largest Phi_c": last["phi_c_max"], "largest Phi_k": last["phi_k_max"],
           "mean Phi_c": last["phi_c_mean"], "mean Phi_k": last["phi_k_mean"],
           "microplastic strain, max": report["microplastic"]["accumulated_strain_max"],
           "active volume fraction": report["microplastic"]["active_volume_fraction"],
           "stored in the support": last.get("stored_in_supports", 0.0),
           "largest stress in the layer": run.layer_peak}
    points = {}
    for i, name in enumerate(NAMES, 1):
        points[name] = {"phi_c": last[f"probe{i}_phi_c"], "phi_k": last[f"probe{i}_phi_k"],
                        "microplastic strain": last[f"probe{i}_microplastic_strain"],
                        "largest von Mises": max(r[f"probe{i}_von_mises"] for r in h),
                        "s_phys": last[f"probe{i}_s_phys"], "heat": last[f"probe{i}_heat"]}
    # the ledger: the heats of the sources close on the mechanical loss; their entropy, counted once, on
    # int rho0 s_phys dV; the drives of s_c and s_k; Phi on its map at every point (ledger_identities)
    ledger = {"sum of the heats - loss, over the loss": (sum(heat.values()) - last["lost"]) / last["lost"],
              **{f"identity: {k}": v for k, v in report["identities"].items()},
              "work defect of Eq. (64), over the loss": last["material_work_defect"] / last["lost"],
              "mechanical imbalance, largest, over the loss": max(abs(r["energy_defect"]) for r in h) / last["lost"],
              "most negative heat admitted, over the largest of a point in a step":
                  next(k["value"] for k in run.acceptance["checks"] if k["check"].startswith("admitted"))}
    cycles = [{"loss": cy["mechanical_loss_J"], "microplastic": cy["heat_J"].get("microplastic", 0.0),
               "physical entropy": cy["entropy_physical_J_per_K"], "s_c": cy["entropy_c_J_per_K"],
               "s_k": cy["entropy_k_J_per_K"], "microplastic strain max": cy["microplastic_strain_max"]}
              for cy in report["cycles"]]
    if keep:
        folder = HERE / "histories"
        folder.mkdir(exist_ok=True)
        u.write_history(folder / f"{keep}.csv", h)
        (folder / f"{keep}_mechanisms.json").write_text(json.dumps(report, indent=2))
        (folder / f"{keep}_summary.txt").write_text(u.summary(c, problem, run))
        fields(folder / f"{keep}_field.csv", run)
    checks = run.acceptance["checks"]
    return {"row": row, "points": points, "ledger": ledger, "cycles": cycles, "onset": onset,
            "validity": u.model_validity(run)["status"], "failed": [k["check"] for k in checks if k["passed"] is False],
            "substeps": max(r.get("substeps_max", 1) for r in h),
            "left": max([run.unresolved, *(q.unresolved for q in run.probes)]), "seconds": run.seconds,
            "elements": len(problem.mesh.elements), "steps": c["analysis"]["steps"]}


def fields(path, run):
    """Every Gauss point of the specimen at the end of the record: position, microplastic strain, Phi_c,
    Phi_k, the largest von Mises stress it saw, s_phys and the heat it gave, per unit volume."""
    pb = run.pb
    x = pb.model.points.reshape(-1, 3)
    keep = pb.specimen
    cols = {"x": x[:, 0], "y": x[:, 1], "z": x[:, 2], "microplastic_strain": math.sqrt(2 / 3) * run.slip,
            "phi_c": 1 - run.state["gc"], "phi_k": 1 - run.state["gk"], "largest_von_mises": run.peak_stress,
            "s_phys": run.state["sphys"], "heat_J_per_m3": run.loss_density}
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for i in np.flatnonzero(keep):
            w.writerow([f"{cols[k][i]:.6e}" for k in cols])


def static(job):
    """The attachment alone, static and elastic, under the benchmark's 4 kN/m ramped on: (elements
    along, thickness, elements through the layer, 0 for the springs)."""
    along, thickness, meshed = job
    c = config(along, {})
    c["material"].update(relaxation=[], pinning=[])
    c["material"]["micro"]["enabled"] = False
    c["supports"][0]["thickness"] = thickness
    if meshed:
        c["supports"][0]["meshed"] = meshed
    c["loads"][0]["time"] = {"type": "ramp", "t_ramp": 1.0}
    c["analysis"] = {"type": "static", "duration": 1.0, "steps": 1}
    c["output"]["probes"] = [[x, 0.0099, 0.0] for x in TOP[:4]]
    problem, run, _, _ = u.run_config(c, say=lambda *a: None, write=False)
    last, mesh = run.history[-1], problem.mesh
    face = mesh.station_nodes(mesh.station_index(0.0))
    d = run.d.reshape(-1, 3)[face]
    return {"tip deflection": last["uy"], "face deflection": float(d[:, 1].mean()),
            "face rotation": float(-np.polyfit(mesh.nodes[face, 1], d[:, 0], 1)[0]),
            "reaction Fy": last["support1_Fy"], "largest von Mises": float(run.peak_stress.max()),
            **{f"stress_xx at top x = {1e3 * x:g} mm": last[f"probe{i}_stress_xx"] for i, x in enumerate(TOP[:4], 1)},
            "stored": last["stored"], "stored in the support": last.get("stored_in_supports", 0.0),
            "largest von Mises in the layer": run.layer_peak, "energy defect / work": last["energy_defect"] / last["work"]}


def main():
    lines = []

    def out(text=""):
        lines.append(text)
        print(text, flush=True)

    jobs = {}
    for a in ALONG:
        jobs["springs", a] = (a, {}, KEPT.get(("springs", a)))
        jobs["meshed", a] = (a, {"meshed": True}, KEPT.get(("meshed", a)))
    for y, alongs in YIELDS.items():
        for a in alongs:
            jobs["yield", y, a] = (a, {"yield": y}, None)
    for t in (0.01, 0.04):
        jobs["thick", "springs", t] = (16, {"thickness": t}, None)
        jobs["thick", "meshed", t] = (16, {"thickness": t, "meshed": True}, None)
    for y, a in CYCLES:
        jobs["cycles", y, a] = (a, {"yield": y, "record": 3 * RECORD}, None)
    statics = {("static", a, t, n): (a, t, n) for a in (4, 8, 16, 32) for t in (0.01, 0.02, 0.04) for n in (0, 4)}
    statics.update({("static", 16, 0.02, n): (16, 0.02, n) for n in (1, 2, 8)})

    keep = HERE / "runs" / u.source_sha256()[:16]
    keep.mkdir(parents=True, exist_ok=True)
    work = {**{k: (cyclic, v) for k, v in jobs.items()}, **{k: (static, v) for k, v in statics.items()}}
    files = {k: keep / ("review10_" + "_".join(map(str, k)) + ".json") for k in work}

    def cost(k):  # elements x steps: the long ones first
        fn, v = work[k]
        if fn is static:
            return 0
        along, deep, steps = level(v[0])
        return along * deep * steps * v[1].get("record", RECORD) / RECORD

    started = time.time()
    with ProcessPoolExecutor(int(sys.argv[1]) if len(sys.argv) > 1 else 4, max_tasks_per_child=1) as pool:
        futures = {pool.submit(work[k][0], work[k][1]): k for k in sorted(work, key=cost, reverse=True)
                   if not files[k].exists()}
        for done in as_completed(futures):
            k = futures[done]
            try:
                files[k].write_text(json.dumps(done.result(), default=float))
                print(f"{time.time() - started:7.0f} s  {k}", file=sys.stderr, flush=True)
            except Exception as e:  # report it and go on with the others
                print(f"{time.time() - started:7.0f} s  {k} FAILED: {e!r}", file=sys.stderr, flush=True)
    r = {k: json.loads(f.read_text()) for k, f in files.items()}
    report(out, r)
    (HERE / "results_review10.txt").write_text("\n".join(lines) + "\n")


def order(alongs, values):
    """The observed order p and the limit of each three successive levels: Q(h) = Q0 + C h^p with h =
    1/n, solved exactly through the three values. None where the changes are not of one sign (no
    monotone trend), or p would lie outside (0.2, 8)."""
    out = []
    for i in range(len(alongs) - 2):
        (h1, h2, h3), (q1, q2, q3) = (1 / a for a in alongs[i:i + 3]), values[i:i + 3]
        if (q1 - q2) * (q2 - q3) <= 0:
            out.append((alongs[i:i + 3], None, None))
            continue
        ratio = (q1 - q2) / (q2 - q3)
        f = lambda p: (h1 ** p - h2 ** p) / (h2 ** p - h3 ** p) - ratio  # increases with p
        lo, hi = 0.2, 8.0
        if f(lo) > 0 or f(hi) < 0:
            out.append((alongs[i:i + 3], None, None))
            continue
        for _ in range(100):
            mid = 0.5 * (lo + hi)
            lo, hi = (mid, hi) if f(mid) < 0 else (lo, mid)
        p = 0.5 * (lo + hi)
        out.append((alongs[i:i + 3], p, q3 + (q3 - q2) * h3 ** p / (h2 ** p - h3 ** p)))
    return out


def trend(out, title, alongs, values):
    for (a, p, limit) in order(alongs, values):
        out(f"   {title}, levels {a[0]}-{a[1]}-{a[2]}: " + (f"order {p:.2f}, limit {limit:.6e}, last level "
                                                        f"{abs(values[alongs.index(a[2])] - limit) / abs(limit):.2%} from it"
                                                        if p else "no monotone trend"))


def filled(rows):
    """Rows with every quantity any of them has: a source that gave no heat on one level is 0 there."""
    names = list(dict.fromkeys(k for row in rows for k in row))
    return names, [{k: row.get(k, 0.0) for k in names} for row in rows]


def report(out, r):
    out("The studies of version 6.4 on the attached beam (benchmarks/umt_beam/run_review10.py). SI units.")
    out(f"umt_beam.py {u.__version__}, SHA-256 {u.source_sha256()}")
    for paper, digest in u.MANUSCRIPTS.items():
        out(f"compared with {paper}, SHA-256 {digest}")

    def meta(runs):
        out(f"   validity {[x['validity'] for x in runs]}, failed checks {[len(x['failed']) for x in runs]}, "
            f"largest substeps {[x['substeps'] for x in runs]}, disagreement left {[x['left'] for x in runs]}, "
            f"seconds {[round(x['seconds']) for x in runs]}")

    # 1. static
    for t in (0.01, 0.02, 0.04):
        rows = [r["static", a, t, n] for a in (4, 8, 16, 32) for n in (0, 4)]
        table(out, f"B1 static, elastic: layer {1e3 * t:g} mm, springs (S) and meshed in 4 elements (M), n elements along",
              list(rows[0]), rows, [f"{s} n={a}" for a in (4, 8, 16, 32) for s in ("S", "M")])
    rows = [r["static", 16, 0.02, 0]] + [r["static", 16, 0.02, n] for n in (1, 2, 4, 8)]
    table(out, "B2 static, elastic, level 3 (16 x 8), 20 mm: springs, then the layer meshed in 1, 2, 4 and 8 elements",
          list(rows[0]), rows, ["springs", "M 1", "M 2", "M 4", "M 8"])

    # 2. the cycle, both supports, six levels
    levels = [name(a) for a in ALONG]
    for kind in ("springs", "meshed"):
        runs = [r[kind, a] for a in ALONG]
        table(out, f"B3 the benchmark cycle (12 ms), {kind}: joint refinement", *filled([x["row"] for x in runs]), levels)
        meta(runs)
        out("   observed order and limit, from each three successive levels:")
        for q in ("total loss", "microplastic loss", "largest von Mises stress", "largest Phi_k", "microplastic strain, max"):
            trend(out, q, list(ALONG), [x["row"][q] for x in runs])
        table(out, f"B3 ledger, {kind}", list(runs[-1]["ledger"]), [x["ledger"] for x in runs], levels)
    for a in (16, 32):
        diff = {k: abs(r["meshed", a]["row"][k] - r["springs", a]["row"][k]) / abs(r["springs", a]["row"][k])
                for k in r["springs", a]["row"] if r["springs", a]["row"][k]}
        out(f"\nB4 the meshed layer against the springs at {name(a)}: relative difference")
        for k, v in diff.items():
            out(f"  {k:40s} {v:10.2e}")

    # fixed points: each quantity at each point, six levels
    for kind in ("springs", "meshed"):
        for q in ("microplastic strain", "phi_k", "phi_c", "largest von Mises", "s_phys", "heat"):
            rows = [{n: r[kind, a]["points"][n][q] for n in NAMES} for a in ALONG]
            table(out, f"B5 {kind}: {q} at the fixed points", NAMES, rows, levels)
        out(f"   observed order and limit at the fixed points, {kind}:")
        for n in ("P1 (20, 9, 3) mm", "top x = 1 mm", "top x = 20 mm", "corner x = 1 mm", "x = 20 mm, y = 8 mm"):
            for q in ("microplastic strain", "phi_k", "largest von Mises"):
                trend(out, f"{n}, {q}", list(ALONG), [r[kind, a]["points"][n][q] for a in ALONG])

    # 3. the microscopic yield stress
    for y, alongs in YIELDS.items():
        runs = [r["yield", y, a] for a in alongs]
        table(out, f"B6 sigma_y^mu = {y} MPa", *filled([x["row"] for x in runs]), [name(a) for a in alongs])
        meta(runs)
        if len(alongs) > 2:
            for q in ("total loss", "microplastic loss"):
                trend(out, q, list(alongs), [x["row"].get(q, 0.0) for x in runs])
        for x, a in zip(runs, alongs):
            o, said = x["onset"], []
            if "preload" in o:
                said.append(f"in the preload at {o['preload']['load_fraction']:.0%} of the load, at "
                            f"{[round(1e3 * v, 2) for v in o['preload']['at']]} mm, in {o['preload']['points']} Gauss points")
            if "record" in o:
                said.append(f"after the release at t = {1e3 * o['record']['time']:.3f} ms, at "
                            f"{[round(1e3 * v, 2) for v in o['record']['at']]} mm, in {o['record']['points']} Gauss points")
            out(f"   {name(a)}: first microplastic increment " + ("; ".join(said) if said else "never"))
        for point in NAMES[2:6]:
            out(f"   {point}: microplastic strain {[x['points'][point]['microplastic strain'] for x in runs]}")
    # 4. the attachment's thickness
    quantities = ["total loss", "microplastic loss", "vibration frequency", "largest von Mises stress",
                  "largest Phi_k", "microplastic strain, max", "physical entropy"]
    pick = {"P1 Phi_k": ("P1 (20, 9, 3) mm", "phi_k"), "top x = 1 mm Phi_k": ("top x = 1 mm", "phi_k"),
            "top x = 20 mm Phi_k": ("top x = 20 mm", "phi_k")}

    def row(x):
        return {**{q: x["row"][q] for q in quantities}, **{k: x["points"][n][q] for k, (n, q) in pick.items()}}

    cases = {(kind, t): r[kind, 16] if t == 0.02 else r["thick", kind, t] for t in THICK for kind in ("springs", "meshed")}
    table(out, "B8 the attachment's thickness, 16 x 8, 640 steps: springs (S) and meshed (M)", list(row(cases["springs", 0.02])),
          [row(cases[k]) for k in cases], [f"{'S' if kind == 'springs' else 'M'} {1e3 * t:g} mm" for (kind, t) in cases])
    meta([r["thick", kind, t] for t in (0.01, 0.04) for kind in ("springs", "meshed")])
    for t in THICK:
        s_, m_ = row(cases["springs", t]), row(cases["meshed", t])
        out(f"   {1e3 * t:g} mm, meshed against springs: " + ", ".join(
            f"{k} {abs(m_[k] - s_[k]) / abs(s_[k]):.2%}" for k in s_ if s_[k]))
    for kind in ("springs", "meshed"):
        a, b = row(cases[kind, 0.02]), row(cases[kind, 0.04])
        out(f"   {kind}, 20 -> 40 mm: " + ", ".join(f"{k} {(b[k] - a[k]) / abs(a[k]):+.2%}" for k in a if a[k]))

    out("\nB7 three cycles (36 ms, three times the steps of the level): each cycle")
    for y, a in CYCLES:
        out(f"  sigma_y^mu = {y} MPa, {name(a)} a 12 ms")
        for i, c in enumerate(r["cycles", y, a]["cycles"], 1):
            out(f"   cycle {i}: " + ", ".join(f"{k} {v:.4e}" for k, v in c.items()))
        meta([r["cycles", y, a]])


if __name__ == "__main__":
    main()
