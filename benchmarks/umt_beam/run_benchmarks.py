"""Numerical benchmarks of umt_beam.py: convergence in time step, mesh and material substeps.

    .venv/bin/python benchmarks/umt_beam/run_benchmarks.py

writes results.txt beside this file (about forty minutes on an idle machine with eight cores; give
another number of processes as an argument). Each finished run is kept in runs/ under the SHA-256 of
umt_beam.py, so a run that was interrupted picks up where it stopped, and never with another version's
numbers. Every beam case is an
ordinary input file of the program, also run by hand with python umt_beam.py --input <case>.json;
the script changes only the time step, the mesh or the preparation, as each table says.
"""

import json
import math
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from types import SimpleNamespace

for name in ("VECLIB_MAXIMUM_THREADS", "OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ.setdefault(name, "1")  # one thread a run: the runs themselves go side by side

import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
import umt_beam as u  # noqa: E402

BEAM = ["uy", "kinetic", "stored", "loss_relaxation", "loss_pinning", "loss_microplastic", "loss_release", "lost",
        "entropy_generated", "phi_c_max", "phi_c_mean", "phi_k_max", "phi_k_mean"]


def beam(job):
    """One run of an input file with some of its values replaced: the last row of its history, its
    outcomes for the convergence studies, and what the program's acceptance reads of it."""
    case, changes = job
    config = json.loads((HERE / f"{case}.json").read_text())
    for path, value in changes.items():
        target = config
        *parents, last = path.split(".")
        for key in parents:
            target = target[key]
        target[last] = value
    problem, run, _, _ = u.run_config(config, say=lambda *a: None, write=False)
    h = run.history
    row = dict(h[-1])
    whole, local = u.outcomes(run)
    row["outcomes"] = {"whole": whole, "local": local}
    if case == "ring_down":
        row["facts"] = {"history": h, "s": run.s, "unresolved": run.unresolved, "preparation": run.preparation,
                        "applied_impulse": run.applied_impulse}
    row.update({k: v for k, v in {**whole, **local}.items()
                if k.startswith(("largest", "probe")) or k == "vibration frequency"})
    state = run.state
    row.update({"s_c max": state["sc"].max(), "s_k max": state["sk"].max(),
                **{f"|{k}| max": np.linalg.norm(state[k], axis=-1).max() for k in ("xi", "zeta", "pbar") if state[k].size},
                "substeps": max(r.get("substeps_max", 1) for r in h), "unresolved": run.unresolved,
                "energy defect max": max(abs(r["energy_defect"]) for r in h), "seconds": run.seconds})
    if row["lost"] > 0:  # the two energy checks of the numerical status, on the scale of the mechanical loss
        row["work defect / loss"] = row["material_work_defect"] / row["lost"]
        row["mechanical imbalance / loss"] = row["energy defect max"] / row["lost"]
    if run.preparation:
        row["preparation"] = {k: v for k, v in run.preparation.items()}
    if run.thermal is not None:
        row["first law max"] = max(abs(r["first_law_defect"]) for r in h)
        row["net loss per cycle"] = list(u.cycle_losses(run))
        row["stored peak"] = max(r["stored"] for r in h)
        row["attribution"] = run.attribution
    if run.applied_impulse:
        row["impulse"] = [{k: v for k, v in r.items() if k != "resultant"} for r in run.applied_impulse]
        row["rows"] = len(h) - 1
    return row


# the 900 N ring-down refined in time step, length and section together: (along, element size, steps); the
# middle level is the input file as it stands. A fourth, 32 x 8 x 8 and 1280 steps (30,051 unknowns), takes
# some 6 s a step on one core, two hours
PLASTIC_LEVELS = ((4, 0.02, 160), (8, 0.01, 320), (16, 0.005, 640))
COMBINED = (1, 3)


def table(out, title, names, rows, columns):
    """Rows of numbers, quantities down and refinements across, with the change between the last two
    and the ratio of the last two changes (2: first order, 4: second)."""
    out(f"\n{title}")
    out(f"{'':26s}" + "".join(f"{c:>15s}" for c in columns) + f"{'last change':>13s}{'ratio':>8s}")
    for name in names:
        v = [float(r[name]) for r in rows]
        if not any(v):
            continue
        line = f"{name:26s}" + "".join(f"{x:15.7e}" for x in v)
        if len(v) > 1 and v[-1]:
            line += f"{abs(v[-1] - v[-2]) / abs(v[-1]):13.1e}"
            if len(v) > 2 and v[-1] != v[-2]:
                line += f"{abs(v[-2] - v[-3]) / abs(v[-1] - v[-2]):8.2f}"
        out(line)


def strict(base, half, along, across):
    """The program's strict acceptance, from the four runs it makes itself under --strict."""
    studies = {name: {kind: u.changes(base["outcomes"][kind], finer["outcomes"][kind]) for kind in ("whole", "local")}
               for name, finer in (("half the time step", half), ("twice the elements along the length", along),
                                   ("half the element size across the section", across))}
    run = SimpleNamespace(**base["facts"], thermal=None)
    result = u.assess({"acceptance": {"mode": "strict", "tolerance": 1e-2}}, run, studies)
    result["validity"] = base.get("validity")
    lines = u.acceptance_lines(result)
    for name, study in studies.items():
        lines.insert(-1, f"  every outcome, {name}: " + ", ".join(f"{k} {v:.1e}" for k, v in study["whole"].items() if v))
    return lines


def point_path(substeps):
    """One material point: axial strain out and back with shear a quarter period behind, with
    relaxation, pinning, microplastic flow and a reaction moving Phi_k together."""
    p = u.benchmark_parameters()
    p.micro = u.Microplastic(True, 155e6, 1e9, 0.10, 0.20, "seeded")
    p.reaction_power = 2e7
    point = u.SteelPoint(p)
    angles = np.linspace(0, 2 * math.pi, 13)
    corners = [np.array([[1.5e-3 * math.sin(a), -4.5e-4 * math.sin(a), -4.5e-4 * math.sin(a), 0, 0,
                          2e-3 * (1 - math.cos(a))]]) for a in angles]
    state, row = point.initial_state(1), {}
    for a, b in zip(corners[:-1], corners[1:]):
        _, state, losses, stored = point.integrate(state, u.StrainPath(a, b, 0.01), 0.01, np.array([substeps]))
        for k in (*u.LOSSES, "defect_abs"):
            row[k] = row.get(k, 0.0) + losses[k][0]
    row.update({"stored": stored[0], "s physical": state["sphys"][0], "s_c": state["sc"][0], "s_k": state["sk"][0],
                "Phi_c": 1 - state["gc"][0], "Phi_k": 1 - state["gk"][0],
                **{f"|{k}|": np.linalg.norm(state[k]) for k in ("xi", "zeta", "pbar")}})
    return row


def midpoint_entropy(substeps, power=1e6, rise=100.0):
    """The physical entropy of a point heated by a prescribed power while its temperature rises
    linearly: (the program's, at each substep's middle; the sum at each substep's end, as version 6.0
    took it; the exact integral)."""
    p = u.SteelParameters(micro=u.Microplastic(enabled=False), reaction_power=power)
    point = u.SteelPoint(p)
    path = u.StrainPath(np.zeros((1, 6)), np.zeros((1, 6)), 1.0, u0=np.zeros(1), u1=np.full(1, rise), T0=298.0)
    state = point.integrate(point.initial_state(1), path, 1.0, np.array([substeps]))[1]
    ends = 298.0 + rise * np.arange(1, substeps + 1) / substeps
    return (state["sphys"][0], float(np.sum(power / substeps / (p.rho0 * ends))),
            power / (p.rho0 * rise) * math.log((298.0 + rise) / 298.0))


def main():
    lines = []

    def out(text):
        lines.append(text)
        print(text, flush=True)

    jobs = {}
    for steps in (20, 40, 80, 160, 320, 640, 1280, 2560):
        jobs["ring", steps] = ("ring_down", {"analysis.dt": 0.01 / steps, "analysis.steps": steps})
    for n in (8, 32):
        jobs["along", n] = ("ring_down", {"geometry.elements_along": n})
    for size in (0.02, 0.005):
        jobs["across", size] = ("ring_down", {"geometry.section.element_size": size})
    for steps in (160, 320, 640, 1280, 2560, 5120):
        jobs["plastic", steps] = ("ring_down_microplastic", {"analysis.dt": 0.01 / steps, "analysis.steps": steps})
    jobs["plastic_along", 16] = ("ring_down_microplastic", {"geometry.elements_along": 16})
    jobs["plastic_across", 0.005] = ("ring_down_microplastic", {"geometry.section.element_size": 0.005})
    for level, (along, size, steps) in enumerate(((4, 0.02, 80), (8, 0.01, 160)), 1):  # level 3 is across 0.005
        jobs["combined", level] = ("ring_down", {"geometry.elements_along": along, "geometry.section.element_size": size,
                                                 "analysis.dt": 0.01 / steps, "analysis.steps": steps})
    for k, (along, size, steps) in zip(COMBINED, PLASTIC_LEVELS[::2]):
        jobs["plastic_combined", k] = ("ring_down_microplastic", {
            "geometry.elements_along": along, "geometry.section.element_size": size,
            "analysis.dt": 0.01 / steps, "analysis.steps": steps})
    for k, (along, size, steps) in enumerate(PLASTIC_LEVELS, 1):  # 600 N: below the macroscopic yield
        jobs["below", k] = ("ring_down_below_yield", {
            "geometry.elements_along": along, "geometry.section.element_size": size,
            "analysis.dt": 0.01 / steps, "analysis.steps": steps})
    for steps in (10, 20, 40, 80):
        jobs["reaction", steps] = ("structural_reaction", {"analysis.steps": steps})
    for tol in (1e-1, 1e-2, 1e-3):
        jobs["tol", tol] = ("ring_down_microplastic", {"analysis.dt": 0.01 / 160, "analysis.steps": 160,
                                                       "analysis.substep_tolerance": tol, "analysis.max_substeps": 512})
    period = json.loads((HERE / "thermoelastic_bending.json").read_text())["analysis"]["duration"] / 3
    for per in (20, 40, 80):
        jobs["thermal", per] = ("thermoelastic_bending", {"analysis.steps": 3 * per})
    for td in (5e-4, 5.3e-4):
        jobs["pulse", td] = ("rectangular_pulse", {"loads": [{"kind": "point", "x": 1.0, "force": [0, -1000.0, 0],
                                                              "convention": "physical",
                                                              "time": {"type": "rectangle", "t_d": td}}]})
    keep = HERE / "runs" / u.source_sha256()[:16]
    keep.mkdir(parents=True, exist_ok=True)
    files = {k: keep / ("_".join(map(str, k)) + ".json") for k in jobs}
    started = time.time()
    with ProcessPoolExecutor(int(sys.argv[1]) if len(sys.argv) > 1 else 5) as pool:
        first = [("ring", 2560), ("plastic_combined", 3), ("below", 3), ("plastic", 5120), ("ring", 1280),
                 ("across", 0.005), ("along", 32), ("plastic", 2560), ("ring", 640)]  # the long ones
        order = [k for k in first + [k for k in jobs if k not in first] if not files[k].exists()]
        futures = {pool.submit(beam, jobs[k]): k for k in order}
        for done in as_completed(futures):
            k = futures[done]
            files[k].write_text(json.dumps(done.result(), default=float))
            print(f"{time.time() - started:7.0f} s  {k}", file=sys.stderr, flush=True)
    result = {k: json.loads(f.read_text()) for k, f in files.items()}

    out("Benchmarks of umt_beam.py (benchmarks/umt_beam/run_benchmarks.py). SI units throughout.")
    out(f"umt_beam.py {u.__version__}, SHA-256 {u.source_sha256()}")
    for name, digest in u.MANUSCRIPTS.items():
        out(f"compared with {name}, SHA-256 {digest}")
    names = BEAM + ["vibration frequency", "largest kinetic energy", "largest stored energy", "largest displacement",
                    "largest von Mises stress", "volume_above_yield", "lost_beyond_end_zones"] + ["s_c max", "s_k max", "|xi| max", "|zeta| max", "|pbar| max", "energy defect max",
                                                   "material_work_defect", "work defect / loss", "mechanical imbalance / loss"]
    probes = [f"probe{i}_{k}" for i in (1, 2) for k in ("stress_xx", "von_mises", "phi_c", "phi_k", "s_c", "s_k")]
    probes += [f"probe {i} largest von Mises stress" for i in (1, 2)]
    steps = (20, 40, 80, 160, 320, 640, 1280, 2560)
    rows = [result["ring", s] for s in steps]
    table(out, "1. Ring-down, 100 N release, 10 ms after it: time steps (16 x 2 x 2 elements)", names, rows,
          [str(s) for s in steps])
    out(f"   largest substeps {[r['substeps'] for r in rows]}, disagreement left at the substep limit "
        f"{[r['unresolved'] for r in rows]}, seconds {[round(r['seconds']) for r in rows]}")
    table(out, "2a. The same at 320 steps: elements along the length", names,
          [result["along", 8], result["ring", 320], result["along", 32]], ["8", "16", "32"])
    table(out, "2b. The same at 320 steps: elements across the section", names,
          [result["across", 0.02], result["ring", 320], result["across", 0.005]], ["1 x 1", "2 x 2", "4 x 4"])
    steps = (160, 320, 640, 1280, 2560, 5120)
    rows = [result["plastic", s] for s in steps]
    table(out, "3. Ring-down with microplastic flow and evolving Phi_k, 10 ms after release: time steps (8 x 2 x 2); "
          "probe 1 at (0.03, 0.007, 0.003) m, in the microplastic zone 3 cm from the clamp, probe 2 at (0.21, 0.004, "
          "0.003) m, past mid-span", names + probes, rows, [str(s) for s in steps])
    out(f"   largest substeps {[r['substeps'] for r in rows]}, disagreement left {[r['unresolved'] for r in rows]}")
    table(out, "3b. The same at 320 steps: 8 elements along the length, then 16", names + probes,
          [result["plastic", 320], result["plastic_along", 16]], ["8", "16"])
    table(out, "3c. The same at 320 steps: 2 x 2 elements across the section, then 4 x 4", names + probes,
          [result["plastic", 320], result["plastic_across", 0.005]], ["2 x 2", "4 x 4"])
    levels = [result["plastic_combined", 1], result["plastic", 320], result["plastic_combined", 3]]
    table(out, "12. The same with the time step, the length and the section refined together: " + ", ".join(
          f"{a} x {round(0.02 / s)} x {round(0.02 / s)} elements and {n} steps" for a, s, n in PLASTIC_LEVELS),
          names + probes, levels, [f"level {k}" for k in range(1, len(levels) + 1)])
    out(f"   largest substeps {[r['substeps'] for r in levels]}, disagreement left {[r['unresolved'] for r in levels]}, "
        f"seconds {[round(r['seconds']) for r in levels]}")
    levels = [result["below", k] for k in (1, 2, 3)]
    table(out, "14. Ring-down at 600 N, below the macroscopic yield stress (nominal 180 MPa at the clamp): the "
          "levels of Table 12; probe 1 at (0.03, 0.0095, 0.003) m, by the surface 3 cm from the clamp, probe 2 at "
          "(0.21, 0.004, 0.003) m", names + probes, levels, [f"level {k}" for k in (1, 2, 3)])
    out(f"   largest substeps {[r['substeps'] for r in levels]}, disagreement left {[r['unresolved'] for r in levels]}, "
        f"seconds {[round(r['seconds']) for r in levels]}")
    rows = [result["tol", t] for t in (1e-1, 1e-2, 1e-3)]
    table(out, "4. The same at 160 steps: tolerance of the substep check (default 1e-2)", names, rows,
          ["1e-1", "1e-2", "1e-3"])
    out(f"   largest substeps {[r['substeps'] for r in rows]}, disagreement left {[r['unresolved'] for r in rows]}")

    table(out, "9. Ring-down, 100 N, 10 ms: time step, length and section refined together (4 x 1 x 1 elements and 80 "
          "steps, 8 x 2 x 2 and 160, 16 x 4 x 4 and 320)", names,
          [result["combined", 1], result["combined", 2], result["across", 0.005]], ["level 1", "level 2", "level 3"])

    rows = [result["reaction", k] for k in (10, 20, 40, 80)]
    for r in rows:
        r["heat + chemical store"] = r["reaction_heat"] + r["chemical_stored"]
        r["entropy produced"] = r["entropy_state"] + r["entropy_to_surroundings"] - r["entropy_defect"]
    table(out, "10. Structural reaction with load, microplastic flow, relaxation, pinning and convection, one cycle: steps",
          ["work", "chemical_work", "chemical_stored", "reaction_heat", "heat + chemical store", "chemical_defect",
           "reaction_progress_mean", "lost", "energy defect max", "mechanical imbalance / loss", "material_work_defect",
           "work defect / loss", "stored", "coupling_energy", "heat_stored", "heat_to_surroundings", "first law max", "entropy produced", "entropy_state", "entropy_to_surroundings", "entropy_defect",
           "fourier_entropy", "phi_k_max", "phi_k_mean", "phi_c_max", "T_mean"], rows, ["10", "20", "40", "80"])

    out("\n11. The strict acceptance of ring_down.json (python umt_beam.py --input ring_down.json --strict)")
    for line in strict(result["ring", 320], result["ring", 640], result["along", 32], result["across", 0.005]):
        out("   " + line)

    for case, key in (("100 N", ("ring", 320)), ("microplastic", ("plastic", 640))):
        check = result[key]["preparation"]["check"]
        out(f"\n5. Preparation of the {case} ring-down: steps doubled until the released state agrees with half the "
            f"steps within {check['tolerance']} (converged: {check['converged']})")
        for d in check["doublings"]:
            out(f"   {d['steps']:4d} steps: " + ", ".join(f"{k} {v:.1e}" for k, v in d.items() if k != "steps" and v))

    n = (1, 4, 16, 64, 256, 1024)
    rows = [point_path(k) for k in n]
    table(out, "6. Material point, reversing nonproportional path, all mechanisms: substeps per step",
          [k for k in rows[0]], rows, [str(k) for k in n])

    rows = []
    for k in (1, 4, 16, 64):
        mid, end, exact = midpoint_entropy(k)
        rows.append({"substep middle, JMPS Eq. (63)": mid / exact - 1, "substep end (version 6.0)": end / exact - 1})
    table(out, "13. Material point, prescribed reaction power, temperature 298 K -> 398 K linearly over 1 s: relative "
          "error of the entropy against Q / (rho0 dT) ln(398 / 298), by substeps", list(rows[0]), rows,
          ["1", "4", "16", "64"])

    rows = [result["thermal", per] for per in (20, 40, 80)]
    for r in rows:
        r["net loss, last cycle"] = r["net loss per cycle"][-1]
        r["1/Q"] = r["net loss per cycle"][-1] / (2 * math.pi * r["stored peak"])
        r["entropy produced"] = r["entropy_state"] + r["entropy_to_surroundings"] - r["entropy_defect"]
    table(out, "7. Thermoelastic bending, convecting surfaces, three cycles: steps per cycle",
          ["work", "stored", "coupling_energy", "heat_stored", "heat_to_surroundings", "first law max",
           "thermoelastic_exchange", "net loss, last cycle", "1/Q", "fourier_entropy", "entropy produced",
           "entropy_state", "entropy_to_surroundings", "entropy_defect", "phi_c_max", "phi_c_upper_max"],
          rows, ["20", "40", "80"])
    out(f"   net loss of each cycle at 80 steps: {', '.join(f'{x:.6e}' for x in rows[-1]['net loss per cycle'])} J "
        f"(period {period:.6g} s)")

    out("\n8. A rectangular pulse of 1000 N: the impulse applied (a unit load, s), by step")
    for td in (5e-4, 5.3e-4):
        r = result["pulse", td]
        i = r["impulse"][0]
        out(f"   t_d {td:.2e} s, dt 1e-4 s: {r['rows']} steps for 10, exact {i['exact']:.12e}, applied "
            f"{i['applied']:.12e}, run {i['relative']:.1e}, worst step {i['interval']:.1e}")
    (HERE / "results.txt").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
