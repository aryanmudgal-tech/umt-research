"""Static and dynamic solution of the beam (spec Sections 5, 6 and 9).

Physical displacement is the unknown. The dynamic residual is spec Eq. (24),
R(d) = M a(d) + f_int - f_ext,phys, with the Newmark update of Eq. (23) and the consistent
mass (Eq. 15 already holds the whole momentum rate: no -pi0 dPhi_c/dt term is added).
The viscous branches use the Newmark endpoint rate r = B v(d), and the tangent is Eq. (25):
K_eff = a0 M + sum int B^T [d_eps s + a1 d_r s] B dV0, with d_eps s a central difference of
the whole material update. The static residual is R(d) = f_int - f_ext at each load step,
with the backward rate (eps - eps_n)/dt, so relaxation still runs on the clock.

Every trial starts from the committed material state, and only a converged step commits.
After each step the program records the energy balance of Eq. (18), with the losses the
material reports, and the physical momentum.
"""

import time as clock

import numpy as np
import scipy.sparse.linalg as spla

from umt_beam.loads import LoadSet
from umt_beam.material import LOSSES, SteelPoint
from umt_beam.model import Model


class SolverError(RuntimeError):
    pass


def von_mises(s):
    return np.sqrt(0.5 * ((s[:, 0] - s[:, 1]) ** 2 + (s[:, 1] - s[:, 2]) ** 2 + (s[:, 2] - s[:, 0]) ** 2)
                   + 3 * (s[:, 3] ** 2 + s[:, 4] ** 2 + s[:, 5] ** 2))


def support_dofs(mesh, supports):
    """Constrained degrees of freedom and, per support, the dofs whose reactions it carries."""
    groups = []
    for s in supports:
        k = mesh.station_index(s["x"])
        nodes = mesh.station_nodes(k)
        kind = s["type"]
        if kind == "fixed":
            dofs = (3 * nodes[:, None] + np.arange(3)).ravel()
        elif kind in ("pinned", "roller"):
            dofs = (3 * nodes[:, None] + np.array([1, 2])).ravel()
            if kind == "pinned":
                dofs = np.append(dofs, 3 * mesh.centre_node(k))
        else:
            raise ValueError(f"unknown support type {kind!r}")
        groups.append(dofs)
    fixed = np.unique(np.concatenate(groups)) if groups else np.zeros(0, int)
    return fixed, groups


class Problem:
    def __init__(self, mesh, params, supports, loads):
        self.mesh = mesh
        self.params = params
        self.material = SteelPoint(params)
        self.model = Model(mesh, params.rho0)
        self.props = mesh.section.properties()
        self.loads = LoadSet(self.model, loads, self.props, params.rho0)
        self.fixed, self.support_groups = support_dofs(mesh, supports)
        self.free = np.setdiff1d(np.arange(self.model.ndof), self.fixed)
        self.supports = supports


class Run:
    """One analysis: the committed fields, the history it records and the Newton loop."""

    def __init__(self, problem, settings, monitor=None, progress=None):
        self.pb = problem
        self.s = settings
        model = problem.model
        self.progress = progress
        n = model.ndof
        self.d, self.v, self.a = np.zeros(n), np.zeros(n), np.zeros(n)
        self.state = problem.material.initial_state(model.gauss_count)
        self.eps = np.zeros((model.gauss_count, 6))
        self.stress = np.zeros((model.gauss_count, 6))
        self.fext = np.zeros(n)
        self.stored = np.zeros(model.gauss_count)
        self.losses = {k: 0.0 for k in LOSSES}
        self.work = 0.0
        self.J_ref, self.J_tr = np.zeros(3), np.zeros(3)
        self._last_ref, self._last_trans = np.zeros(3), np.zeros(3)
        self.baseline = None  # kinetic plus stored energy when the record starts
        self.monitor = problem.mesh.nearest_node(monitor) if monitor is not None else None
        self.lu, self.lu_key = None, None
        self.newton_iterations = 0
        self.factorizations = 0
        self.history = []
        self.peak = None

    # ------------------------------------------------------------------ linear algebra

    def _factor(self, K):
        try:
            lu = spla.splu(K[self.pb.free][:, self.pb.free].tocsc())
            pivots = np.abs(lu.U.diagonal())
            if not pivots.min() > 1e-11 * pivots.max():
                raise RuntimeError("near-zero pivot")
        except RuntimeError as exc:
            raise SolverError("the stiffness matrix is singular: the supports do not hold the beam against "
                              "rigid motion (a static analysis needs a fixed support, or a pinned support "
                              "and a second pinned or roller support)") from exc
        self.factorizations += 1
        return lu

    def _trial(self, d, v, eps_n, dt, mean_rate, still=False):
        model, mat = self.pb.model, self.pb.material
        eps = model.strains(d)
        if still:  # loaded infinitely slowly: no viscous stress
            rate = np.zeros_like(eps)
        else:
            rate = model.strains(v) if v is not None else (eps - eps_n) / dt
        stress, state, losses, stored = mat.update(self.state, eps_n, eps, rate, dt, mean_rate)
        return eps, rate, stress, state, losses, stored, model.internal_force(stress)

    def _newton(self, d0, residual, matrix, dt, key):
        """Solve R(d) = 0 on the free dofs, from d0. residual(d) -> (R, trial); matrix(d, trial) -> K_eff."""
        free = self.pb.free
        d = d0.copy()
        full = self.s.get("tangent", "modified") == "full"
        tol = self.s.get("tolerance", 1e-8)
        max_iter = self.s.get("max_iterations", 40)
        depth = self.s.get("anderson", 4)  # Anderson acceleration of the reused-tangent iteration
        previous = np.inf
        for attempt in range(2):
            d = d0.copy()
            xs, fs = [], []
            for it in range(max_iter):
                R, trial, reference = residual(d)
                norm = np.linalg.norm(R[free])
                if norm <= tol * reference or reference == 0:
                    self.newton_iterations += it
                    return d, trial
                stale = self.lu is None or self.lu_key != key or full or it >= 8 or norm > previous
                if stale:
                    self.lu = self._factor(matrix(d, trial))
                    self.lu_key = key
                    xs, fs = [], []  # a new matrix is a new fixed-point map
                previous = norm
                x = d[free]
                f = -self.lu.solve(R[free])
                xs.append(x.copy())
                fs.append(f)
                if depth and len(fs) > 1:
                    xs, fs = xs[-(depth + 1):], fs[-(depth + 1):]
                    dF = np.column_stack([b - a for a, b in zip(fs[:-1], fs[1:])])
                    dX = np.column_stack([b - a for a, b in zip(xs[:-1], xs[1:])])
                    g = np.linalg.lstsq(dF, f, rcond=None)[0]
                    d[free] = x + f - (dX + dF) @ g
                else:
                    d[free] = x + f
            full = True  # try once more with a fresh tangent at every iteration
            previous = np.inf
        raise SolverError(f"Newton did not converge in {max_iter} iterations (residual {norm:.3e} against "
                          f"{reference:.3e}); try a smaller time step")

    # ------------------------------------------------------------------ bookkeeping

    def _commit(self, t, d, v, a, trial, fext, ref, trans, dt):
        eps, rate, stress, state, losses, stored, fint = trial
        model = self.pb.model
        self.work += float((d - self.d) @ (0.5 * (self.fext + fext)))
        for k in LOSSES:
            self.losses[k] += model.volume_integral(losses[k])
        self.J_ref += 0.5 * dt * (self._last_ref + ref)
        self.J_tr += 0.5 * dt * (self._last_trans + trans)
        self._last_ref, self._last_trans = ref, trans
        self.d, self.v, self.a = d, v, a
        self.state, self.eps, self.stress, self.stored, self.fext = state, eps, stress, stored, fext
        self._record(t, fint)

    def _record(self, t, fint):
        pb, model = self.pb, self.pb.model
        inertia = model.M @ self.a
        reaction = fint + inertia - self.fext
        kinetic = 0.5 * float(self.v @ (model.M @ self.v))
        stored = model.volume_integral(self.stored)
        lost = sum(self.losses.values())
        if self.baseline is None:
            self.baseline = kinetic + stored
        momentum = (model.M @ self.v).reshape(-1, 3).sum(axis=0)
        row = {
            "time": t,
            "kinetic": kinetic, "stored": stored, "work": self.work, "lost": lost,
            "energy_defect": kinetic + stored - self.baseline - self.work + lost,
            **{f"loss_{k}": v for k, v in self.losses.items()},
            "phi_c_max": float(1 - self.state["gc"].min()), "phi_c_mean": float(1 - model.element_average(
                self.state["gc"]).mean()),
            "phi_k_max": float(1 - self.state["gk"].min()), "phi_k_mean": float(1 - model.element_average(
                self.state["gk"]).mean()),
            "entropy_generated": model.volume_integral(self.pb.params.rho0 * self.state["sphys"]),
            "von_mises_max": float(von_mises(self.stress).max()),
            "momentum_x": momentum[0], "momentum_y": momentum[1], "momentum_z": momentum[2],
            "J_ref_x": self.J_ref[0], "J_ref_y": self.J_ref[1], "J_ref_z": self.J_ref[2],
            "J_tr_x": self.J_tr[0], "J_tr_y": self.J_tr[1], "J_tr_z": self.J_tr[2],
        }
        for i, dofs in enumerate(pb.support_groups):
            r = np.zeros(model.ndof)
            r[dofs] = reaction[dofs]
            total = r.reshape(-1, 3).sum(axis=0)
            row.update({f"support{i + 1}_Fx": total[0], f"support{i + 1}_Fy": total[1], f"support{i + 1}_Fz": total[2]})
        if self.monitor is not None:
            u = self.d[3 * self.monitor:3 * self.monitor + 3]
            row.update({"ux": u[0], "uy": u[1], "uz": u[2]})
            size = float(np.linalg.norm(u))
            if self.peak is None or size > self.peak["size"]:
                self.peak = {"size": size, "time": t, "d": self.d.copy(), "fields": self.fields()}
        self.history.append(row)

    def fields(self):
        model = self.pb.model
        return {
            "von_mises": model.element_average(von_mises(self.stress)),
            "phi_c": 1 - model.element_average(self.state["gc"]),
            "phi_k": 1 - model.element_average(self.state["gk"]),
        }

    def _tell(self, step, steps, t):
        if self.progress and (step == steps or step % max(1, steps // 10) == 0):
            self.progress(f"  step {step}/{steps}, t = {t:.6g} s")

    # ------------------------------------------------------------------ analyses

    def static_step(self, t, dt, scale=None, key=None, still=False):
        pb = self.pb
        fext, ref, trans = pb.loads.at(t, self.state["gc"], scale)
        eps_n = self.eps

        def residual(d):
            trial = self._trial(d, None, eps_n, dt, False, still)
            fint = trial[-1]
            R = fint - fext
            reference = max(np.linalg.norm(fext[pb.free]), np.linalg.norm(fint[pb.free]),
                            np.linalg.norm(fint[pb.fixed]) if len(pb.fixed) else 0.0)
            return R, trial, reference

        def matrix(d, trial):
            eps, rate = trial[0], trial[1]
            D = pb.material.tangent(self.state, eps_n, eps, rate, dt, 0.0 if still else 1.0 / dt)
            return pb.model.stiffness(D)

        d, trial = self._newton(self.d, residual, matrix, dt, key or ("static", dt, still))
        self._commit(t, d, np.zeros_like(d), np.zeros_like(d), trial, fext, ref, trans, dt)

    def static(self, duration, steps):
        if not (duration > 0 and steps >= 1):
            raise ValueError("a static analysis needs a positive duration and at least one step")
        dt = duration / steps
        self.fext, self._last_ref, self._last_trans = self.pb.loads.at(0.0, self.state["gc"])
        self._record(0.0, np.zeros(self.pb.model.ndof))
        for n in range(1, steps + 1):
            self.static_step(n * dt, dt)
            self._tell(n, steps, n * dt)
        return self

    def dynamic(self, dt, steps, beta=0.25, gamma=0.5, release=False):
        pb, model = self.pb, self.pb.model
        if not (dt > 0 and steps >= 1 and beta > 0 and gamma >= 0):
            raise ValueError("a dynamic analysis needs dt > 0, at least one step, beta > 0 and gamma >= 0")
        a0, a1 = 1 / (beta * dt ** 2), gamma / (beta * dt)
        free = pb.free
        if release:  # held still under the loads, which are then taken away at t = 0
            pre = 5
            self._record(0.0, np.zeros(model.ndof))
            for n in range(1, pre + 1):
                self.static_step(0.0, dt, scale=n / pre, key=("preload", dt), still=True)
            self.history.clear()
            self.peak, self.baseline = None, None
            self.work, self.losses = 0.0, {k: 0.0 for k in LOSSES}
            self.J_ref, self.J_tr = np.zeros(3), np.zeros(3)
            f0, self._last_ref, self._last_trans = np.zeros(model.ndof), np.zeros(3), np.zeros(3)
        else:
            f0, self._last_ref, self._last_trans = pb.loads.at(0.0, self.state["gc"])
        self.fext = f0
        fint0 = model.internal_force(self.stress)
        self.a = np.zeros(model.ndof)
        lu_m = spla.splu(model.M[free][:, free].tocsc())
        self.a[free] = lu_m.solve((f0 - fint0)[free])
        self._record(0.0, fint0)
        self.lu = None
        for n in range(1, steps + 1):
            t = n * dt
            if release:
                fext, ref, trans = np.zeros(model.ndof), np.zeros(3), np.zeros(3)
            else:
                fext, ref, trans = pb.loads.at(t, self.state["gc"])
            dp = self.d + dt * self.v + (0.5 - beta) * dt ** 2 * self.a
            vp = self.v + (1 - gamma) * dt * self.a
            eps_n = self.eps

            def residual(d):
                acc = a0 * (d - dp)
                vel = vp + a1 * (d - dp)
                trial = self._trial(d, vel, eps_n, dt, gamma == 0.5)
                fint = trial[-1]
                inertia = model.M @ acc
                R = inertia + fint - fext
                reference = max(np.linalg.norm(fext[free]), np.linalg.norm(fint[free]),
                                np.linalg.norm(inertia[free]), 1e-300)
                if not np.any(fext) and not np.any(d) and not np.any(vel):
                    reference = 0.0
                return R, (trial, acc, vel), reference

            def matrix(d, trial):
                (eps, rate, *_), _, _ = trial
                D = pb.material.tangent(self.state, eps_n, eps, rate, dt, a1)
                return a0 * model.M + model.stiffness(D)

            guess = dp + beta * dt ** 2 * self.a  # start from a_{n+1} = a_n, not from a_{n+1} = 0
            d, packed = self._newton(guess, residual, matrix, dt, ("dynamic", dt, beta, gamma))
            trial, acc, vel = packed
            self._commit(t, d, vel, acc, trial, fext, ref, trans, dt)
            self._tell(n, steps, t)
        return self


def solve(problem, analysis, monitor=None, progress=None):
    """Run the analysis described by a dict: {"type": "static", "duration", "steps"} or
    {"type": "dynamic", "dt", "steps", "beta", "gamma", "initial": "rest" | "release"}."""
    started = clock.time()
    run = Run(problem, analysis, monitor, progress)
    if analysis["type"] == "static":
        run.static(analysis["duration"], analysis["steps"])
    elif analysis["type"] == "dynamic":
        run.dynamic(analysis["dt"], analysis["steps"], analysis.get("beta", 0.25), analysis.get("gamma", 0.5),
                    analysis.get("initial", "rest") == "release")
    else:
        raise ValueError(f"unknown analysis type {analysis['type']!r}")
    run.seconds = clock.time() - started
    return run
