"""The numbers quoted in docs/umt_beam_review4_response.md, computed by umt_beam.py as it stood at
commit f7de6a7, before the corrections that response proposed. On the corrected code the "f_n+1"
column, the pulse split and the growth of Phi_c without vibration are gone; the convergence of the
corrected code is in benchmarks/umt_beam.

    python evals/umt_beam_review4_checks.py        (from the repository root, about a minute)
"""

import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import umt_beam as u  # noqa: E402


def microplastic_return():
    """One severe step: a reaction that takes f from 0.02 to 0.0308 while the strain flows. The
    manuscript's return (f_n held) against the code's (f at the end of the step), then both with
    the same straight path cut into n equal substeps."""
    reaction = -math.log(1 - 0.1346) * 7800 * 298.0 * u.R_GAS / 0.05585  # W/m^3 over 1 s: Phi_k = 0.1346
    shear = 0.0059999478  # engineering strain, chosen to give the review's 1.3158e-4 with f_n held

    def path(n, held):
        p = u.SteelParameters(micro=u.Microplastic(True, 155e6, 1e9, 0.1, 0.2), reaction_power=reaction)
        fraction = p.active_fraction
        point = u.SteelPoint(p)
        state, eps, slip, heat = point.initial_state(1), np.zeros((1, 6)), 0.0, 0.0
        for i in range(n):
            if held:
                p.active_fraction = lambda phi, f=fraction(1 - state["gk"]): f
            new = np.array([[0, 0, 0, 0, 0, shear * (i + 1) / n]])
            before = state["pbar"]
            _, state, losses, _ = point.update(state, eps, new, np.zeros((1, 6)), 1.0 / n)
            slip += float(np.linalg.norm(state["pbar"] - before))
            heat += float(losses["microplastic"][0])
            eps = new
        return slip, heat
    print("Microplastic return: substeps, slip and heat (J/m^3) with f_n held, then with f_n+1")
    for n in (1, 2, 4, 16, 64, 256, 1024):
        (s0, q0), (s1, q1) = path(n, True), path(n, False)
        print(f"  {n:5d}  {s0:.4e} {q0:.4e}   {s1:.4e} {q1:.4e}   slip apart {s1 / s0 - 1:.2%}")


def rectangular_pulse():
    """A pulse one step long, F = dt = 1: the impulse of each step, applied and exact."""
    spec = {"type": "rectangle", "t_d": 1.0}
    f = [u.time_factor(spec, t) for t in (0.0, 1.0, 2.0)]
    print("Rectangular pulse: applied", [0.5 * (f[i] + f[i + 1]) for i in (0, 1)],
          "exact", [u.time_impulse(spec, i + 1.0) - u.time_impulse(spec, float(i)) for i in (0, 1)])


def no_vibration():
    """A bar at rest with no load and no thermal expansion, its temperature 5 K cos(pi x / L)."""
    params = u.SteelParameters(micro=u.Microplastic(enabled=False), thermal=u.Thermal(enabled=True, expansion=0.0))
    mesh = u.extrude(u.rectangle(0.02, 0.02, 0.01), u.stations(0.1, 8))
    pb = u.Problem(mesh, params, [{"x": 0.0, "type": "fixed"}], [{"kind": "point", "x": 0.1, "force": [0, 0, 0]}])
    run = u.Run(pb, {"type": "dynamic"})
    run.u = run.u_trial = 5.0 * np.cos(math.pi * mesh.nodes[:, 0] / 0.1)
    run.uq = run.uq_trial = run.thermal.gauss(run.u)
    run.u_base = run.u.copy()
    last = run.dynamic(1.0, 60).history[-1]
    print(f"No vibration, uneven temperature, 60 s: kinetic energy {max(r['kinetic'] for r in run.history)}, "
          f"Phi_c 0 -> {last['phi_c_max']:.3e}, Fourier entropy {last['fourier_entropy']:.3e} J/K")


def preparation(name, params, force, counts=(10, 500, 1000, 2000)):
    """A 0.05 s ramp and a 0.02 s hold on the one-element cube, in more and more steps."""
    mesh = u.extrude(u.rectangle(1.0, 1.0, 1.0), np.array([0.0, 1.0]))
    pb = u.Problem(mesh, params, [{"x": 0.0, "type": "fixed"}], [{"kind": "point", "x": 1.0, "force": [force, 0, 0]}])
    rows = []
    for n in counts:
        run = u.solve(pb, {"type": "dynamic", "dt": 1e-7, "steps": 1, "initial": "release",
                           "preload": {"ramp": 0.05, "hold": 0.02, "steps": n}}, monitor=(1.0, -0.5, 0.0))
        pr, first = run.preparation, run.history[0]
        rows.append({"ux (m)": run.preparation_history[-1]["ux"],
                     "von Mises (Pa)": float(u.von_mises(run.release_state["stress"]).max()), "stored (J)": pr["stored"],
                     **{k: v for k, v in pr.items() if k.startswith("loss_") and v},
                     "Phi_c": first["phi_c_max"], "Phi_k": first["phi_k_max"]})
    print(f"Preparation, {name}: steps {counts}, then (500 to 1000) / (1000 to 2000)")
    for key in rows[0]:
        v = [r[key] for r in rows]
        ratio = (v[2] - v[1]) / (v[3] - v[2]) if v[3] != v[2] else float("nan")
        print(f"  {key:18s}" + "".join(f" {x:.7e}" for x in v) + f"   {ratio:.2f}")


if __name__ == "__main__":
    microplastic_return()
    rectangular_pulse()
    no_vibration()
    preparation("viscous cube, 0.2 MPa", u.SteelParameters(E0=200e6, nu=0.0, eta_lattice=1e7,
                                                           micro=u.Microplastic(enabled=False)), 2e5)
    preparation("manuscript Table 3 steel, 200 MPa", u.benchmark_parameters(), 200e6)
