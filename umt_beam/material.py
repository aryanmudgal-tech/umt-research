"""The ferritic-steel material point of the JMPS manuscript, at every Gauss point at once.

Equation numbers are the manuscript's (Sections 4, 5 and 8). Strains enter in engineering
order (exx, eyy, ezz, gyz, gxz, gxy) and stresses leave paired with them; inside, both are
Mandel vectors, so that the dot product of two of them is the tensor contraction.

One step from the committed state at t_n to t_n + dt, at fixed temperature:

- relaxation branches (Snoek C and N, reduced dislocation drag, ...): exact update along a
  linear strain path, Eq. (59), with tau = tau_ref exp[(H/R)(1/T - 1/T_ref)] gk^q, Eq. (27);
- bounded pinning branches (magnetic walls, dislocation breakaway): the constrained
  incremental minimisation of Eq. (60), with r = r0 gk^q;
- microplasticity: the homogenised radial return of Eqs. (35)-(37), with the active fraction
  f(Phi_k) of Eq. (16) held at its step-start value;
- the stiffness index from the closed-form frozen-source substep, Eq. (63), and the impulse
  index from Eqs. (10)/(57); gk multiplies every recoverable stress, gc none, Eq. (20);
- lattice and eddy viscosities, Eqs. (40) and (47), with the strain rate the caller supplies;
- the stiffness-release energy of Eq. (62), counted once in the physical ledger.
"""

import math
from dataclasses import dataclass, field

import numpy as np

R_GAS = 8.314462618  # J/(mol K)
ROOT2 = math.sqrt(2.0)
_SHEAR = np.array([1.0, 1.0, 1.0, 1 / ROOT2, 1 / ROOT2, 1 / ROOT2])
_ONES = np.array([1.0, 1.0, 1.0, 0.0, 0.0, 0.0])


def mandel_strain(eng):
    """Engineering strain (..., 6) to the Mandel vector."""
    return eng * _SHEAR


def voigt_stress(mandel):
    """Mandel stress (..., 6) to the stress paired with engineering strain."""
    return mandel * _SHEAR


def deviator(m):
    return m - (m[..., :3].sum(axis=-1, keepdims=True) / 3.0) * _ONES


def _norm(v):
    return np.sqrt(np.einsum("...i,...i->...", v, v))


@dataclass
class Relaxation:
    """One-time-scale relaxation branch, Eqs. (27)-(28) and (32)."""
    name: str
    strength: float  # mu_j, Pa (shear modulus units)
    tau_ref: float  # s, at T_ref
    enthalpy: float = 0.0  # H_j, J/mol
    exponent: float = 0.0  # q_j in tau = ... gk^q


@dataclass
class Pinning:
    """Bounded rate-independent pinning branch, Eqs. (33)-(34) and (38)."""
    name: str
    strength: float  # G_l, Pa
    threshold: float  # r_l0, Pa
    saturation: float  # Z_l, strain
    exponent: float = 0.0  # q_l in r = r0 gk^q


@dataclass
class Microplastic:
    """Homogenised localized microplasticity, Eqs. (16)-(18), (21) and (35)-(37)."""
    enabled: bool = True
    yield_stress: float = 155e6  # sigma_y^mu, Pa
    hardening: float = 1.0e9  # H, Pa
    f_max: float = 0.10
    seed: float = 0.20  # a0
    activation: str = "seeded"  # "seeded": f = f_max[a0 + (1 - a0) Phi_k]; "fixed": f = f_max a0


@dataclass
class SteelParameters:
    E0: float = 200e9
    nu: float = 0.30
    rho0: float = 7800.0
    temperature: float = 298.0  # K, uniform and constant
    T_ref: float = 298.0  # K, reference of the relaxation times
    molar_mass: float = 0.05585  # M_s, kg/mol
    relaxation: list = field(default_factory=list)
    pinning: list = field(default_factory=list)
    micro: Microplastic = field(default_factory=Microplastic)
    eta_lattice: float = 0.0  # Pa s, Eq. (47)
    eta_eddy: float = 0.0  # Pa s, Eq. (40)
    reaction_power: float = 0.0  # D_chi, W/m^3, structural reaction power
    phi_c0: float = 0.0  # initial impulse index
    phi_k0: float = 0.0  # initial stiffness index

    @property
    def K0(self):
        return self.E0 / (3 * (1 - 2 * self.nu))

    @property
    def mu0(self):
        return self.E0 / (2 * (1 + self.nu))

    @property
    def mu_b(self):
        """Eq. (15): the shear modulus left after the branch strengths."""
        return self.mu0 - sum(b.strength for b in self.relaxation) - sum(b.strength for b in self.pinning)

    @property
    def alpha(self):
        return self.molar_mass / R_GAS

    @property
    def eshelby(self):
        """b of Eq. (17)."""
        return 6 * (self.K0 + 2 * self.mu0) / (5 * (3 * self.K0 + 4 * self.mu0))

    def h_acc(self, f):
        return 2 * self.mu0 * (1 - self.eshelby) * (1 - f)

    def active_fraction(self, phi_k):
        m = self.micro
        if m.activation == "fixed":
            return m.f_max * m.seed + 0 * phi_k
        return m.f_max * (m.seed + (1 - m.seed) * phi_k)

    def relaxation_times(self, gk):
        """tau_j (P, branches) at the material temperature and stiffness integrity gk (P,)."""
        if not self.relaxation:
            return np.zeros((len(gk), 0))
        ref = np.array([b.tau_ref for b in self.relaxation])
        H = np.array([b.enthalpy for b in self.relaxation])
        q = np.array([b.exponent for b in self.relaxation])
        arrhenius = np.exp(H / R_GAS * (1 / self.temperature - 1 / self.T_ref))
        return ref * arrhenius * gk[:, None] ** q

    def validate(self):
        problems = []
        if not self.E0 > 0:
            problems.append("Young's modulus must be positive")
        if not -1 < self.nu < 0.5:
            problems.append("Poisson's ratio must lie between -1 and 0.5")
        for name in ("rho0", "temperature", "T_ref", "molar_mass"):
            if not getattr(self, name) > 0:
                problems.append(f"{name} must be positive")
        for name in ("eta_lattice", "eta_eddy", "reaction_power"):
            if getattr(self, name) < 0:
                problems.append(f"{name} cannot be negative")
        for name in ("phi_c0", "phi_k0"):
            if not 0 <= getattr(self, name) < 1:
                problems.append(f"{name} must be at least 0 and below 1")
        for b in self.relaxation:
            if not (b.strength > 0 and b.tau_ref > 0):
                problems.append(f"relaxation branch {b.name}: strength and relaxation time must be positive")
        for b in self.pinning:
            if not (b.strength > 0 and b.threshold >= 0 and b.saturation > 0):
                problems.append(f"pinning branch {b.name}: strength and saturation must be positive, "
                                "the threshold not negative")
        if self.E0 > 0 and -1 < self.nu < 0.5 and not self.mu_b > 0:
            problems.append(f"the branch strengths add up to more than the shear modulus mu0 = {self.mu0:.4g} Pa "
                            "(Eq. 15 needs mu_b > 0)")
        m = self.micro
        if m.enabled:
            if not (m.yield_stress > 0 and m.hardening >= 0):
                problems.append("microplasticity: the microscopic yield stress must be positive, "
                                "the hardening not negative")
            if not (0 < m.f_max < 1 and 0 < m.seed <= 1):
                problems.append("microplasticity: need 0 < f_max < 1 and 0 < a0 <= 1")
            if m.activation not in ("seeded", "fixed"):
                problems.append("microplasticity: activation must be 'seeded' or 'fixed'")
            if not problems and self.mu_b > 0:
                left = (self.h_acc(m.f_max) + m.hardening) / m.f_max
                right = 2 * self.mu0 ** 2 / self.mu_b
                if not left > right:
                    problems.append(f"Eq. (22) fails: (H_acc(f_max) + H)/f_max = {left:.4g} Pa must exceed "
                                    f"2 mu0^2/mu_b = {right:.4g} Pa")
        if problems:
            raise ValueError("; ".join(problems))
        return self


def benchmark_parameters():
    """The illustrative benchmark of the manuscript's Table 3 (not a fitted A36 card)."""
    return SteelParameters(
        relaxation=[
            Relaxation("Snoek C", 12e6, 2.2, 84100.0),
            Relaxation("Snoek N", 12e6, 0.107, 76600.0),
            Relaxation("cyclic relaxation", 0.10e9, 0.12, 0.0),
        ],
        pinning=[
            Pinning("magnetic walls", 1.4e9, 2000.0, 2.0e-5),
            Pinning("dislocation breakaway", 0.6e9, 4500.0, 4.0e-5),
        ],
        micro=Microplastic(True, 155e6, 1.0e9, 0.10, 0.20, "seeded"),
    )


LOSSES = ("relaxation", "pinning", "microplastic", "lattice", "eddy", "release")


class SteelPoint:
    """The material law at P points: state arrays, the step update and its tangent."""

    def __init__(self, params):
        self.p = params.validate()

    def initial_state(self, count):
        p = self.p
        gc, gk = 1 - p.phi_c0, 1 - p.phi_k0
        return {
            "xi": np.zeros((count, len(p.relaxation), 6)),
            "zeta": np.zeros((count, len(p.pinning), 6)),
            "pbar": np.zeros((count, 6)),
            "rate": np.zeros((count, 6)),  # committed deviatoric strain rate (Mandel)
            "gc": np.full(count, gc),
            "gk": np.full(count, gk),
            "sc": np.full(count, -math.log(gc) / p.alpha),
            "sk": np.full(count, -math.log(gk) / p.alpha),
            "sphys": np.zeros(count),
        }

    # ------------------------------------------------------------------ pieces of the update

    def _free_energy(self, eps_m, xi, zeta, pbar, f):
        """Psi_0 of Eq. (19), J/m^3."""
        p = self.p
        theta = eps_m[:, :3].sum(axis=1)
        e = deviator(eps_m)
        psi = 0.5 * p.K0 * theta ** 2 + p.mu_b * _norm(e) ** 2
        if p.micro.enabled:
            psi += -2 * p.mu0 * np.einsum("pi,pi->p", e, pbar)
            psi += (p.h_acc(f) + p.micro.hardening) / (2 * f) * _norm(pbar) ** 2
        for j, b in enumerate(p.relaxation):
            psi += b.strength * _norm(e - xi[:, j]) ** 2
        for l, b in enumerate(p.pinning):
            psi += b.strength * _norm(e - zeta[:, l]) ** 2
        return psi

    def _pinning(self, e1, zeta_n, G, r, Z):
        """argmin over |z| <= Z of G|e1 - z|^2 + r|z - zeta_n|, Eq. (60), at every point."""
        t = np.broadcast_to(r / (2 * G), (len(e1),))
        z = _candidate(e1, zeta_n, t, np.zeros(len(e1)))
        over = _norm(z) > Z * (1 + 1e-12)
        if np.any(over):
            # On the ball the multiplier lam enters through c = 1 + lam: with b = e - c zeta_n, the
            # minimiser is z = [t zeta_n + (|b| - t) e / c] / |b|, a plane problem in (e, zeta_n), so
            # the root |z(c)| = Z is bracketed and bisected on scalars alone.
            idx = np.flatnonzero(over)
            e, zn, tt = e1[idx], zeta_n[idx], t[idx]
            ee, ez, zz = (np.einsum("pi,pi->p", e, e), np.einsum("pi,pi->p", e, zn),
                          np.einsum("pi,pi->p", zn, zn))

            def reach2(c):
                B = np.sqrt(np.maximum(ee - 2 * c * ez + c * c * zz, 0.0))
                slide = B > tt
                Bs = np.where(slide, B, 1.0)
                r2 = (tt ** 2 * zz + 2 * tt * (Bs - tt) * ez / c + (Bs - tt) ** 2 * ee / c ** 2) / Bs ** 2
                return np.where(slide, r2, zz)

            Z2 = Z * Z
            lo = np.ones(len(idx))
            hi = np.maximum(2.0, 1.0 + 2.0 * np.sqrt(ee) / Z)
            for _ in range(200):
                still = reach2(hi) > Z2
                if not still.any():
                    break
                hi = np.where(still, 2 * hi, hi)
            for _ in range(64):
                mid = 0.5 * (lo + hi)
                out = reach2(mid) > Z2
                lo, hi = np.where(out, mid, lo), np.where(out, hi, mid)
            B = np.sqrt(np.maximum(ee - 2 * hi * ez + hi * hi * zz, 0.0))
            slide = B > tt
            Bs = np.where(slide, B, 1.0)
            out = np.where(slide[:, None], (tt[:, None] * zn + ((Bs - tt) / hi)[:, None] * e) / Bs[:, None], zn)
            reach = _norm(out)
            out *= np.minimum(1.0, Z / np.maximum(reach, 1e-300))[:, None]  # rounding: stay in the ball
            z[idx] = out
        return z

    # ------------------------------------------------------------------ the step

    def update(self, state, eps_n, eps1, rate1, dt, mean_rate=False):
        """Advance every point from the committed state over dt.

        eps_n, eps1: engineering strain at the two ends of the step (P, 6); rate1: the
        engineering strain rate the viscous branches use at the end of the step (P, 6);
        mean_rate: price the viscous loss at the mean of the committed and new rates (the
        exact work of the trapezoidal Newmark step) instead of the end rate.
        Returns (stress paired with engineering strain (P, 6), new state, per-point
        energies in J/m^3 over the step, end stored energy gk Psi_0 (P,)).
        """
        p = self.p
        if not dt > 0:
            raise ValueError("the time step must be positive")
        P = len(eps1)
        en_m, e1_m = mandel_strain(eps_n), mandel_strain(eps1)
        en, e1 = deviator(en_m), deviator(e1_m)
        gk_n, gc_n = state["gk"], state["gc"]
        phi_k_n = 1 - gk_n
        rhoT = p.rho0 * p.temperature
        losses = {name: np.zeros(P) for name in LOSSES}

        # relaxation branches: exact along e(t) = en + t v, Eq. (59)
        xi1 = state["xi"].copy()
        if p.relaxation:
            tau = p.relaxation_times(gk_n)  # (P, nr)
            mu = np.array([b.strength for b in p.relaxation])
            v = (e1 - en) / dt
            A = tau[..., None] * v[:, None, :]
            B = (en[:, None, :] - state["xi"]) - A
            x = dt / tau
            one_minus_E = -np.expm1(-x)
            one_minus_E2 = -np.expm1(-2 * x)
            r1 = A + B * (1 - one_minus_E)[..., None]
            xi1 = e1[:, None, :] - r1
            integral = (np.einsum("pji,pji->pj", A, A) * dt
                        + 2 * np.einsum("pji,pji->pj", A, B) * tau * one_minus_E
                        + np.einsum("pji,pji->pj", B, B) * 0.5 * tau * one_minus_E2)
            losses["relaxation"] = (2 * gk_n[:, None] * mu / tau * np.maximum(integral, 0)).sum(axis=1)

        # bounded pinning branches, Eq. (60)
        zeta1 = state["zeta"].copy()
        for l, b in enumerate(p.pinning):
            r = b.threshold * gk_n ** b.exponent
            zeta1[:, l] = self._pinning(e1, state["zeta"][:, l], b.strength, r, b.saturation)
            losses["pinning"] += gk_n * r * _norm(zeta1[:, l] - state["zeta"][:, l])

        # microplasticity: radial return at the step-start active fraction, Eqs. (35)-(37)
        pbar1 = state["pbar"].copy()
        q_mu0 = np.zeros(P)
        if p.micro.enabled:
            m = p.micro
            f_n = p.active_fraction(phi_k_n)
            stiff = p.h_acc(f_n) + m.hardening
            X = 2 * p.mu0 * e1 - (stiff / f_n)[:, None] * state["pbar"]
            nX = _norm(X)
            ry = math.sqrt(2 / 3) * m.yield_stress
            dgamma = f_n / stiff * np.maximum(nX - ry, 0.0)
            flowing = dgamma > 0
            pbar1[flowing] += (dgamma[flowing] / nX[flowing])[:, None] * X[flowing]
            q_mu0 = ry * dgamma

        # stiffness index from the frozen-source substep, Eq. (63)
        a = p.alpha * q_mu0 / rhoT
        bchi = p.alpha * p.reaction_power * dt / rhoT
        h = -math.expm1(-bchi) / bchi if bchi > 0 else 1.0
        log_term = np.log1p(a * gk_n * h)
        gk1 = gk_n * math.exp(-bchi) / (1 + a * gk_n * h)
        dsk = (bchi + log_term) / p.alpha
        losses["microplastic"] = rhoT / p.alpha * log_term
        q_chi = p.reaction_power * dt

        # viscous branches with the supplied rate, Eqs. (40) and (47)
        d1 = deviator(mandel_strain(rate1))
        rate_for_loss = 0.5 * (state["rate"] + d1) if mean_rate else d1
        losses["lattice"] = 2 * gk1 * p.eta_lattice * dt * _norm(rate_for_loss) ** 2
        losses["eddy"] = 2 * gk1 * p.eta_eddy * dt * _norm(rate_for_loss) ** 2

        # impulse index, Eqs. (10) and (57): vibration losses and shared microplastic friction
        q_o = losses["relaxation"] + losses["pinning"] + losses["lattice"] + losses["eddy"]
        dsc = (q_o + losses["microplastic"]) / rhoT
        gc1 = gc_n * np.exp(-p.alpha * dsc)

        # stress, Eq. (20), with every recoverable branch weighted by the new gk
        theta = e1_m[:, :3].sum(axis=1)
        s0 = p.K0 * theta[:, None] * _ONES + 2 * p.mu_b * e1
        if p.micro.enabled:
            s0 -= 2 * p.mu0 * pbar1
        for j, b in enumerate(p.relaxation):
            s0 += 2 * b.strength * (e1 - xi1[:, j])
        for l, b in enumerate(p.pinning):
            s0 += 2 * b.strength * (e1 - zeta1[:, l])
        sigma = gk1[:, None] * s0 + (2 * gk1 * (p.eta_lattice + p.eta_eddy))[:, None] * d1

        # stiffness-release energy at the midpoint state, Eq. (62)
        f_n = p.active_fraction(phi_k_n) if p.micro.enabled else np.ones(P)
        f_1 = p.active_fraction(1 - gk1) if p.micro.enabled else np.ones(P)
        mid = (0.5 * (en_m + e1_m), 0.5 * (state["xi"] + xi1), 0.5 * (state["zeta"] + zeta1),
               0.5 * (state["pbar"] + pbar1))
        losses["release"] = np.maximum(gk_n * self._free_energy(*mid, f_n) - gk1 * self._free_energy(*mid, f_1), 0)

        stored = gk1 * self._free_energy(e1_m, xi1, zeta1, pbar1, f_1)
        dsphys = (q_o + losses["microplastic"] + q_chi + losses["release"]) / rhoT
        new = {
            "xi": xi1, "zeta": zeta1, "pbar": pbar1, "rate": d1,
            "gc": gc1, "gk": gk1,
            "sc": state["sc"] + dsc,  # J/(kg K)
            "sk": state["sk"] + dsk,
            "sphys": state["sphys"] + dsphys,
        }
        return voigt_stress(sigma), new, losses, stored

    def stress(self, state, eps_n, eps1, rate1, dt):
        return self.update(state, eps_n, eps1, rate1, dt)[0]

    def tangent(self, state, eps_n, eps1, rate1, dt, rate_factor, step=1e-8):
        """d(stress)/d(eps1) by central differences of the whole update, plus rate_factor times
        the analytic derivative with respect to the strain rate (P, 6, 6), engineering pairing."""
        P = len(eps1)
        D = np.empty((P, 6, 6))
        for k in range(6):
            plus, minus = eps1.copy(), eps1.copy()
            plus[:, k] += step
            minus[:, k] -= step
            D[:, :, k] = (self.stress(state, eps_n, plus, rate1, dt)
                          - self.stress(state, eps_n, minus, rate1, dt)) / (2 * step)
        eta = self.p.eta_lattice + self.p.eta_eddy
        if eta > 0 and rate_factor:
            gk1 = self.update(state, eps_n, eps1, rate1, dt)[1]["gk"]
            D += (rate_factor * 2 * eta * gk1)[:, None, None] * VISCOUS_PROJECTOR
        return D

    def elastic_tangent(self, gk):
        """The unrelaxed recoverable tangent gk(K0 m m + 2 mu0 P_dev) (P, 6, 6), engineering pairing."""
        p = self.p
        C = p.K0 * np.outer(_ONES, _ONES) + 2 * p.mu0 * (np.eye(6) - np.outer(_ONES, _ONES) / 3)
        C = _SHEAR[:, None] * C * _SHEAR[None, :]
        return gk[:, None, None] * C


VISCOUS_PROJECTOR = _SHEAR[:, None] * (np.eye(6) - np.outer(_ONES, _ONES) / 3) * _SHEAR[None, :]


def _candidate(e, zeta_n, t, lam):
    b = e - zeta_n * (1 + lam)[:, None]
    nb = _norm(b)
    shrink = np.where(nb > t, 1 - t / np.maximum(nb, 1e-300), 0.0)
    return zeta_n + (shrink / (1 + lam))[:, None] * b
