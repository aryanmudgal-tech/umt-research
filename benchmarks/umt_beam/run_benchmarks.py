"""Numerical benchmarks of umt_beam.py: convergence in time step, mesh and material substeps.

    .venv/bin/python benchmarks/umt_beam/run_benchmarks.py

writes results.txt beside this file (about a quarter of an hour on eight cores). Every beam case is an
ordinary input file of the program, also run by hand with python umt_beam.py --input <case>.json;
the script changes only the time step, the mesh or the preparation, as each table says.
"""

import copy
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
import umt_beam as u  # noqa: E402

BEAM = ["uy", "kinetic", "stored", "loss_relaxation", "loss_pinning", "loss_microplastic", "loss_release", "lost",
        "entropy_generated", "phi_c_max", "phi_c_mean", "phi_k_max", "phi_k_mean"]


def beam(job):
    """One run of an input file with some of its values replaced; the last row of its history."""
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
    state = run.state
    row.update({"s_c max": state["sc"].max(), "s_k max": state["sk"].max(),
                **{f"|{k}| max": np.linalg.norm(state[k], axis=-1).max() for k in ("xi", "zeta", "pbar") if state[k].size},
                "substeps": max(r.get("substeps_max", 1) for r in h), "unresolved": run.unresolved,
                "energy defect max": max(abs(r["energy_defect"]) for r in h), "seconds": run.seconds})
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


def main():
    lines = []

    def out(text):
        lines.append(text)
        print(text, flush=True)

    jobs = {}
    for steps in (40, 80, 160, 320, 640, 1280):
        jobs["ring", steps] = ("ring_down", {"analysis.dt": 0.02 / steps, "analysis.steps": steps})
    for n in (8, 32):
        jobs["mesh", n] = ("ring_down", {"analysis.dt": 0.02 / 640, "analysis.steps": 640, "geometry.elements_along": n})
    for steps in (80, 160, 320, 640, 1280, 2560):
        jobs["plastic", steps] = ("ring_down_microplastic", {"analysis.dt": 0.01 / steps, "analysis.steps": steps})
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
    with ProcessPoolExecutor(8) as pool:
        order = sorted(jobs, key=lambda k: -float(jobs[k][1].get("analysis.steps", 1)))  # the long ones first
        result = dict(zip(order, pool.map(beam, [jobs[k] for k in order])))

    out("Benchmarks of umt_beam.py (benchmarks/umt_beam/run_benchmarks.py). SI units throughout.")
    names = BEAM + ["s_c max", "s_k max", "|xi| max", "|zeta| max", "|pbar| max", "energy defect max"]
    steps = (40, 80, 160, 320, 640, 1280)
    rows = [result["ring", s] for s in steps]
    table(out, "1. Ring-down, 100 N release, 20 ms after it: time steps (16 x 2 x 2 elements)", names, rows,
          [str(s) for s in steps])
    out(f"   largest substeps {[r['substeps'] for r in rows]}, disagreement left at the substep limit "
        f"{[r['unresolved'] for r in rows]}, seconds {[round(r['seconds']) for r in rows]}")
    table(out, "2. The same at 640 steps: elements along the length", names,
          [result["mesh", 8], result["ring", 640], result["mesh", 32]], ["8", "16", "32"])
    steps = (80, 160, 320, 640, 1280, 2560)
    rows = [result["plastic", s] for s in steps]
    table(out, "3. Ring-down with microplastic flow and evolving Phi_k, 10 ms after release: time steps (8 x 2 x 2)",
          names, rows, [str(s) for s in steps])
    out(f"   largest substeps {[r['substeps'] for r in rows]}, disagreement left {[r['unresolved'] for r in rows]}")
    rows = [result["tol", t] for t in (1e-1, 1e-2, 1e-3)]
    table(out, "4. The same at 160 steps: tolerance of the substep check (default 1e-2)", names, rows,
          ["1e-1", "1e-2", "1e-3"])
    out(f"   largest substeps {[r['substeps'] for r in rows]}, disagreement left {[r['unresolved'] for r in rows]}")

    for case, key in (("100 N", ("ring", 640)), ("microplastic", ("plastic", 640))):
        check = result[key]["preparation"]["check"]
        out(f"\n5. Preparation of the {case} ring-down: steps doubled until the released state agrees with half the "
            f"steps within {check['tolerance']} (converged: {check['converged']})")
        for d in check["doublings"]:
            out(f"   {d['steps']:4d} steps: " + ", ".join(f"{k} {v:.1e}" for k, v in d.items() if k != "steps" and v))

    n = (1, 4, 16, 64, 256, 1024)
    rows = [point_path(k) for k in n]
    table(out, "6. Material point, reversing nonproportional path, all mechanisms: substeps per step",
          [k for k in rows[0]], rows, [str(k) for k in n])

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
