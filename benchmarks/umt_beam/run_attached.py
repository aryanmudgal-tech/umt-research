"""The microplastic benchmark with a justified support: a beam bonded to an elastic attachment layer.

    .venv/bin/python benchmarks/umt_beam/run_attached.py [processes]

writes results_attached.txt beside this file. attached_beam.json is the case: a 0.4 m beam of 20 x 20 mm
section whose end is bonded to 20 mm of the same steel on a rigid base (springs per unit area, E/t and
G/t), let go from a distributed load of 4 kN/m, 240 MPa nominal at the attachment: between the
microscopic yield stress (155 MPa) and the macroscopic one (250 MPa). A release from a distributed load
excites the higher modes in step with the first, so the stress never passes its value at the release.
The record is 12 ms, one cycle and the start of the next, ending where no microplastic flow is under way.

Every finished run is kept in runs/ under the SHA-256 of umt_beam.py. The longest by far is the third
combined level (32 x 16 x 1 elements, 1280 steps); the seconds each run took are in the tables.
"""

import csv
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from types import SimpleNamespace

for name in ("VECLIB_MAXIMUM_THREADS", "OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ.setdefault(name, "1")

import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1]), str(HERE.parents[1] / "evals")]
import umt_beam as u  # noqa: E402
from run_benchmarks import strict, table  # noqa: E402

RECORD, DEPTH = 0.012, 0.02
LEVELS = ((8, 4, 320), (16, 8, 640), (32, 16, 1280))  # elements along, through the depth, steps
YIELDS = (50e6, 75e6, 100e6, 120e6, 155e6)
KEPT = {("combined", 3): "attached_finest", ("cycles", 3): "attached_three_cycles", ("fixed", 3): "fixed_finest"}


def attached(job):
    """One run of attached_beam.json: mesh (along, depth, width), steps, and what else is replaced."""
    (along, deep, wide), steps, edit, keep = job
    c = json.loads((HERE / "attached_beam.json").read_text())
    c["geometry"]["elements_along"] = along
    c["geometry"]["section"]["element_size"] = [DEPTH / deep, DEPTH / wide]
    record = edit.get("record", RECORD)
    c["analysis"].update(dt=record / steps, steps=steps, **edit.get("analysis", {}))
    if "yield" in edit:
        c["material"]["micro"]["yield_stress"] = edit["yield"]
    if "thickness" in edit:
        c["supports"][0]["thickness"] = edit["thickness"]
    if edit.get("fixed"):
        c["supports"] = [{"x": 0.0, "type": "fixed"}]
    problem, run, _, _ = u.run_config(c, say=lambda *a: None, write=False)
    h, report = run.history, u.mechanism_report(run)
    last = h[-1]
    whole, local = u.outcomes(run)
    cycle = report["cycles"][0]
    row = {"total loss": last["lost"], **{f"{k} loss": v for k, v in report["record"]["heat_J"].items() if v},
           "first cycle: total loss": cycle["mechanical_loss_J"],
           "first cycle: microplastic loss": cycle["heat_J"]["microplastic"],
           "cycle length": cycle["to"] - cycle["from"], "vibration frequency": u.vibration_frequency(run),
           "largest displacement": run.peak["size"], "physical entropy": last["entropy_generated"],
           "int rho0 s_c dV": last["entropy_c"], "int rho0 s_k dV": last["entropy_k"],
           "mean Phi_c": last["phi_c_mean"], "mean Phi_k": last["phi_k_mean"],
           "largest Phi_c": last["phi_c_max"], "largest Phi_k": last["phi_k_max"],
           "largest von Mises stress": report["von_mises"]["max_Pa"],
           "  over macroscopic yield": report["von_mises"]["ratio_to_macroscopic_yield"],
           "  99 % of the volume below": report["von_mises"]["volume_percentiles_Pa"]["99"],
           "microplastic strain, max": report["microplastic"]["accumulated_strain_max"],
           "active volume fraction": report["microplastic"]["active_volume_fraction"],
           **{f"probe {i} {k}": last[f"probe{i}_{k}"] for i in (1, 2)
              for k in ("stress_xx", "phi_c", "phi_k", "s_phys", "s_c", "s_k", "microplastic_strain")},
           **{f"probe {i} largest von Mises": max(r[f"probe{i}_von_mises"] for r in h) for i in (1, 2)},
           "work defect / loss": last["material_work_defect"] / last["lost"],
           "mechanical imbalance / loss": max(abs(r["energy_defect"]) for r in h) / last["lost"]}
    checks = u.assess(c, run)
    if keep:
        folder = HERE / "histories"
        folder.mkdir(exist_ok=True)
        u.write_history(folder / f"{keep}.csv", h)
        (folder / f"{keep}_mechanisms.json").write_text(json.dumps(report, indent=2))
        (folder / f"{keep}_summary.txt").write_text(u.summary(c, problem, run))
    return {"row": row, "report": report, "validity": checks["validity"],
            "failed": [k["check"] for k in checks["checks"] if k["passed"] is False],
            "outcomes": {"whole": whole, "local": local},
            "facts": {"history": h if edit.get("facts") else [], "s": run.s,
                      "unresolved": max([run.unresolved, *(q.unresolved for q in run.probes)]), "preparation": run.preparation, "applied_impulse": run.applied_impulse},
            "left": max([run.unresolved, *(q.unresolved for q in run.probes)]), "identities": report["identities"],
            "substeps": max(r.get("substeps_max", 1) for r in h), "seconds": run.seconds}


def face(job):
    """A reference force through a face whose g_c changes sharply (evals/test_umt_beam_faces.py): the
    impulse it transmits by the face's own points, and by the polynomial of versions before 6.3."""
    import test_umt_beam_faces as f
    along, size, steps, molar_mass = job
    f.SHARP["molar_mass"] = molar_mass
    kept = {"old": [], "low": 1.0, "high": 0.0}
    commit = u.Run._commit

    def watch(self, *a, **k):
        commit(self, *a, **k)
        s = self.pb.mesh.station_index(0.05)
        g = f.polynomial(self.state["gc"], self.pb.model, s)
        traction = self.pb.loads.items[1]["traction"]
        kept["old"].append(self.pb.model.section_force(s, traction, np.clip(g, 1e-12, 1.0)).sum())
        kept["low"], kept["high"] = min(kept["low"], float(g.min())), max(kept["high"], float(g.max()))

    u.Run._commit = watch
    rectangle = u.rectangle
    u.rectangle = lambda w, d, _: rectangle(w, d, size)  # the case's own section, with another element size
    try:
        run, _ = f.bent(0.05, along=along, duration=2.0, steps=steps)
    finally:
        u.Run._commit, u.rectangle = commit, rectangle
    own = run.faces[run.pb.mesh.station_index(0.05)]
    old = float(np.trapezoid([100.0, *kept["old"]], dx=2.0 / steps))
    new = float(run.J_tr[0])
    return {"J_ref": float(run.J_ref[0]), "J_tr, the face's own points": new, "J_tr, polynomial, clipped": old,
            "their difference over J_tr": abs(old - new) / new,
            "g_c of the face, smallest": float(own.gc().min()), "g_c of the face, largest": float(own.gc().max()),
            "polynomial, smallest": kept["low"], "polynomial, largest": kept["high"],
            "polynomial above 1 by": max(kept["high"] - 1, 0.0), "left": own.unresolved, "seconds": run.seconds}


def main():
    lines = []

    def out(text=""):
        lines.append(text)
        print(text, flush=True)

    jobs = {}
    for steps in (160, 320, 640, 1280, 2560):
        jobs["time", steps] = ((16, 8, 1), steps, {"facts": steps == 640})
    for steps in (640, 1280):  # the substep tolerance a tenth of its default
        jobs["tolerance", steps] = ((16, 8, 1), steps, {"analysis": {"substep_tolerance": 1e-3}})
    for along in (8, 32, 64):
        jobs["along", along] = ((along, 8, 1), 320, {})
    for deep in (4, 16, 32):
        jobs["deep", deep] = ((16, deep, 1), 320, {})
    jobs["wide", 2] = ((16, 8, 2), 320, {})
    jobs["strict", "along"] = ((32, 8, 1), 640, {})
    jobs["strict", "across"] = ((16, 16, 2), 640, {})
    for k in (1, 3):  # the second level is the time study's 640 steps
        a, d, steps = LEVELS[k - 1]
        jobs["combined", k] = ((a, d, 1), steps, {})
    for k, (a, d, _) in enumerate(LEVELS, 1):  # the support compared at one step, 320 steps
        jobs["fixed", k] = ((a, d, 1), 320, {"fixed": True})
        if k != 2:
            jobs["layer", k] = ((a, d, 1), 320, {})
    for t in (0.01, 0.04):
        jobs["thickness", t] = ((16, 8, 1), 320, {"thickness": t})
    for y in YIELDS:
        for k, (a, d, _) in enumerate(LEVELS[:2], 1):
            if not (y == 155e6 and k == 2):
                jobs["yield", y / 1e6, k] = ((a, d, 1), 320, {"yield": y})
    jobs["cycles", 3] = ((16, 8, 1), 960, {"record": 0.036})
    jobs = {k: (*v, KEPT.get(k)) for k, v in jobs.items()}
    faces = {("face", v[0], v[3], v[2]): v for v in  # along, element size, steps, molar mass
             ((4, 0.01, 48, 1e3), (8, 0.005, 48, 1e3), (16, 0.0025, 48, 1e3), (8, 0.005, 96, 1e3),
              (4, 0.01, 48, 0.05585), (8, 0.005, 48, 0.05585))}

    keep = HERE / "runs" / u.source_sha256()[:16]
    keep.mkdir(parents=True, exist_ok=True)
    work = {**{k: (attached, v) for k, v in jobs.items()}, **{k: (face, v) for k, v in faces.items()}}
    files = {k: keep / ("attached_" + "_".join(map(str, k)) + ".json") for k in work}

    def cost(k):  # elements x steps: the long ones first
        (fn, v) = work[k]
        return np.prod(v[0]) * v[1] if fn is attached else 0

    started = time.time()
    with ProcessPoolExecutor(int(sys.argv[1]) if len(sys.argv) > 1 else 5) as pool:
        futures = {pool.submit(work[k][0], work[k][1]): k for k in sorted(work, key=cost, reverse=True)
                   if not files[k].exists()}
        for done in as_completed(futures):
            k = futures[done]
            files[k].write_text(json.dumps(done.result(), default=float))
            print(f"{time.time() - started:7.0f} s  {k}", file=sys.stderr, flush=True)
    r = {k: json.loads(f.read_text()) for k, f in files.items()}
    r["combined", 2] = r["time", 640]
    for key in (("along", 16), ("deep", 8), ("wide", 1), ("layer", 2), ("thickness", 0.02), ("yield", 155.0, 2)):
        r[key] = r["time", 320]

    out("The microplastic benchmark with an attachment layer (benchmarks/umt_beam/run_attached.py). SI units.")
    out(f"umt_beam.py {u.__version__}, SHA-256 {u.source_sha256()}")
    for name, digest in u.MANUSCRIPTS.items():
        out(f"compared with {name}, SHA-256 {digest}")

    def show(title, keys, columns):
        runs = [r[k] for k in keys]
        names = [n for n in runs[-1]["row"] if all(n in x["row"] for x in runs)]
        table(out, title, names, [x["row"] for x in runs], columns)
        out(f"   validity {[x['validity']['status'] for x in runs]}, failed checks {[len(x['failed']) for x in runs]}, "
            f"largest substeps {[x['substeps'] for x in runs]}, disagreement left {[x['left'] for x in runs]}, "
            f"seconds {[round(x['seconds']) for x in runs]}")

    show("A1. Time step alone (16 x 8 x 1 elements: along, depth, width)",
         [("time", s) for s in (160, 320, 640, 1280, 2560)], ["160", "320", "640", "1280", "2560"])
    show("A1b. The same at 640 and 1280 steps with the substep tolerance a tenth of its default (1e-3)",
         [("tolerance", 640), ("tolerance", 1280)], ["640", "1280"])
    show("A2a. Elements along the beam alone (8 through the depth, 320 steps)",
         [("along", n) for n in (8, 16, 32, 64)], ["8", "16", "32", "64"])
    show("A2b. Elements through the depth alone (16 along, 320 steps)",
         [("deep", n) for n in (4, 8, 16, 32)], ["4", "8", "16", "32"])
    show("A2c. Elements across the width alone (16 x 8, 320 steps)", [("wide", 1), ("wide", 2)], ["1", "2"])
    show("A3. Combined: " + ", ".join(f"{a} x {d} x 1 and {n} steps" for a, d, n in LEVELS),
         [("combined", k) for k in (1, 2, 3)], ["level 1", "level 2", "level 3"])
    meshes = ["8 x 4", "16 x 8", "32 x 16"]
    show("A4a. The layer, mesh refined at 320 steps", [("layer", k) for k in (1, 2, 3)], meshes)
    show("A4b. The ideal fixed face under the same load, mesh refined at 320 steps", [("fixed", k) for k in (1, 2, 3)], meshes)
    show("A5. Thickness of the layer (16 x 8, 320 steps): 10, 20 and 40 mm of steel",
         [("thickness", t) for t in (0.01, 0.02, 0.04)], ["10 mm", "20 mm", "40 mm"])

    out("\nA6. Microscopic yield stress as a declared assumption (not a fit, and not the microyield of a test): the heat of "
        "each source over the first cycle, J, on 8 x 4 and then 16 x 8 elements at 320 steps")
    for y in YIELDS:
        for k in (1, 2):
            x = r["yield", y / 1e6, k]
            heat = x["report"]["cycles"][0]["heat_J"]
            storage = next(c for c in x["validity"]["checks"] if c["check"].startswith("positive storage"))
            out(f"   {y / 1e6:5.0f} MPa, {meshes[k - 1]:>7s}: total {x['report']['cycles'][0]['mechanical_loss_J']:.4e}; "
                + ", ".join(f"{n} {v:.3e}" for n, v in heat.items() if v)
                + f"; active volume {x['row']['active volume fraction']:.2%}, largest von Mises over macroscopic yield "
                f"{x['row']['  over macroscopic yield']:.3f}, Eq. (22) {storage['value']:.3f} < 1, {x['validity']['status']}")
        a, b = (r["yield", y / 1e6, k]["report"]["cycles"][0] for k in (1, 2))
        out(f"          change with the mesh: total {abs(a['mechanical_loss_J'] / b['mechanical_loss_J'] - 1):.1%}, "
            f"microplastic {abs(a['heat_J']['microplastic'] / b['heat_J']['microplastic'] - 1):.1%}")

    three = r["cycles", 3]
    out("\nA7. Cycle by cycle over 36 ms (16 x 8 x 1 elements, 960 steps): heat of each source, J, and the histories it drives")
    for i, c in enumerate(three["report"]["cycles"], 1):
        out(f"   cycle {i}, {c['from'] * 1e3:.3f} to {c['to'] * 1e3:.3f} ms, {c['stored_at_start_J']:.4e} J at its start: "
            f"total {c['mechanical_loss_J']:.4e}; " + ", ".join(f"{n} {v:.3e}" for n, v in c["heat_J"].items() if v))
        out(f"      int rho0 ds_phys {c['entropy_physical_J_per_K']:.4e}, ds_c {c['entropy_c_J_per_K']:.4e}, ds_k "
            f"{c['entropy_k_J_per_K']:.4e} J/K; mean Phi_c +{c['phi_c_mean']:.3e}, mean Phi_k +{c['phi_k_mean']:.3e}; "
            f"largest microplastic strain +{c['microplastic_strain_max']:.3e}")

    best = r["combined", 3]
    m, v = best["report"]["microplastic"], best["report"]["von_mises"]
    out("\nA8. The ledger of the finest combined level")
    for n, q in best["report"]["record"]["heat_J"].items():
        if q:
            out(f"   {n:24s} {q:.5e} J, {best['report']['record']['entropy_J_per_K'][n]:.5e} J/K, drives "
                f"{' and '.join(best['report']['drives'][n]) or 'the physical entropy only'}")
    out(f"   sources summed once against the states: {', '.join(f'{k} {x:.1e}' for k, x in best['identities'].items())}")
    out(f"   largest accumulated microplastic strain {m['accumulated_strain_max']:.4e} at {[round(x, 5) for x in m['at']]} m, "
        f"active in {m['active_volume_fraction']:.3%} of the volume, up to x = {m['active_up_to_x']:.4f} m")
    out(f"   von Mises: largest {v['max_Pa'] / 1e6:.2f} MPa ({v['ratio_to_macroscopic_yield']:.3f} of the macroscopic yield) at "
        f"{[round(x, 5) for x in v['at']]} m; 50, 90, 99 % of the volume below "
        f"{', '.join(f'{x / 1e6:.1f}' for x in v['volume_percentiles_Pa'].values())} MPa")

    out("\nA9. The program's own strict acceptance, from 16 x 8 x 1 elements and 640 steps (each study one run of --strict)")
    base = {"outcomes": r["time", 640]["outcomes"], "facts": r["time", 640]["facts"],
            "validity": r["time", 640]["validity"]}
    text = strict(base, r["time", 1280], r["strict", "along"], r["strict", "across"])
    for line in text:
        out("   " + line)

    sharp = [r["face", 4, 1e3, 48], r["face", 8, 1e3, 48], r["face", 16, 1e3, 48], r["face", 8, 1e3, 96]]
    names = [n for n in sharp[0] if n not in ("left", "seconds")]
    table(out, "A10. A reference force through a face with a sharp g_c (an exponent m_s/R far above steel's): impulse "
          "transmitted, by mesh, and the middle mesh with half the time step", names, sharp[:3],
          ["4 x 2 x 2", "8 x 4 x 4", "16 x 8 x 8"])
    out("   half the time step on 8 x 4 x 4: " + ", ".join(f"{n} {sharp[3][n]:.6e}" for n in names[1:3]))
    table(out, "A11. The same with steel's exponent (molar mass 0.05585 kg/mol)", names,
          [r["face", 4, 0.05585, 48], r["face", 8, 0.05585, 48]], ["4 x 2 x 2", "8 x 4 x 4"])
    (HERE / "results_attached.txt").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
