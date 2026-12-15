"""The ferritic-steel material point of the 3-D beam program, against closed forms."""

import math

import numpy as np
import pytest

from umt_beam import (LOSSES, Microplastic, Pinning, Relaxation, SteelParameters, SteelPoint, StrainPath,
                      benchmark_parameters, deviator, mandel_strain)

OFF = Microplastic(enabled=False)


def shear(gamma, count=1):
    eps = np.zeros((count, 6))
    eps[:, 5] = gamma
    return eps


def run(point, path, dt):
    """Drive one point along engineering strains path (n, 6); return stresses, energies, states."""
    state = point.initial_state(1)
    stresses, totals, stored = [], {}, []
    for a, b in zip(path[:-1], path[1:]):
        rate = (b - a) / dt
        s, state, losses, psi = point.update(state, a[None], b[None], rate[None], dt)
        stresses.append(s[0])
        stored.append(psi[0])
        for k, v in losses.items():
            totals[k] = totals.get(k, 0.0) + v[0]
    return np.array(stresses), totals, np.array(stored), state


def test_elastic_stress_and_tangent():
    p = SteelParameters(micro=OFF, phi_k0=0.2)
    point = SteelPoint(p)
    eps = np.array([[1e-3, -2e-4, 3e-4, 4e-4, -1e-4, 2e-4]])
    s, *_ = point.update(point.initial_state(1), 0 * eps, eps, 0 * eps, 0.1)
    theta = eps[0, :3].sum()
    expected = 0.8 * np.concatenate([p.K0 * theta + 2 * p.mu0 * (eps[0, :3] - theta / 3), p.mu0 * eps[0, 3:]])
    assert np.allclose(s[0], expected, rtol=1e-12)
    D = point.tangent(point.initial_state(1), 0 * eps, eps, 0 * eps, 0.1, 0)
    assert np.allclose(D, point.elastic_tangent(np.array([0.8])), rtol=1e-6, atol=1e-3 * p.E0 * 1e-6)


def test_impulse_index_changes_no_stress():
    """Phi_c enters none of the stiffnesses or kinetics (manuscript Section 3.3)."""
    a = benchmark_parameters()
    b = benchmark_parameters()
    b.phi_c0 = 0.4
    path = np.linspace(0, 1, 30)[:, None] * np.array([1.1e-3, -3.3e-4, -3.3e-4, 0, 0, 2e-4])
    sa, *_ = run(SteelPoint(a), path, 0.01)
    sb, _, _, state = run(SteelPoint(b), path, 0.01)
    assert np.array_equal(sa, sb)
    assert state["gc"][0] < 0.6


def test_relaxation_hold_dissipates_the_branch_energy():
    """Spec Eq. (9): during a strain hold e - xi decays as exp(-t/tau) and D = -dPsi/dt."""
    mu, tau = 10e9, 0.2
    p = SteelParameters(relaxation=[Relaxation("one", mu, tau)], micro=OFF)
    point = SteelPoint(p)
    gamma = 1e-3
    state = point.initial_state(1)
    load = shear(gamma)
    _, state, _, _ = point.update(state, shear(0), load, load / 1e-9, 1e-9)  # rapid loading
    e_m = load[0, 5] / math.sqrt(2)  # the Mandel shear strain is gamma/sqrt(2)
    xi0 = state["xi"][0, 0, 5]  # the branch relaxes a little even in 1 ns: v dt^2 / (2 tau)
    assert math.isclose(xi0, e_m / 1e-9 * 1e-18 / (2 * tau), rel_tol=1e-6)
    branch0 = mu * (e_m - xi0) ** 2  # mu |e - xi|^2
    hold = tau * math.log(2)
    q_total = 0.0
    steps = 7
    for _ in range(steps):
        s, state, losses, _ = point.update(state, load, load, 0 * load, hold / steps)
        q_total += losses["relaxation"][0]
    remaining = e_m - state["xi"][0, 0, 5]
    assert math.isclose(remaining, (e_m - xi0) / 2, rel_tol=1e-9)  # the imbalance has halved
    assert math.isclose(q_total, 0.75 * branch0, rel_tol=1e-9)  # 3/4 of the branch energy dissipated
    assert math.isclose(s[0, 5], p.mu_b * gamma + mu * gamma / 2, rel_tol=1e-9)
    # the impulse history takes the loss: rho0 dsc = Q/T, gc = exp(-alpha sc)
    assert math.isclose(state["sc"][0], q_total / (p.rho0 * p.temperature), rel_tol=1e-6)
    assert math.isclose(state["gc"][0], math.exp(-p.alpha * state["sc"][0]), rel_tol=1e-12)


def test_debye_loss_per_cycle():
    """Eq. (29): 2 pi gk mu A^2 omega tau / (1 + (omega tau)^2) once the cycle is stable."""
    mu, tau, A = 12e6, 0.107, 1e-4
    p = SteelParameters(relaxation=[Relaxation("Snoek N", mu, tau, 76600.0)], micro=OFF)
    point = SteelPoint(p)
    omega = 1 / tau
    period = 2 * math.pi / omega
    n = 400
    t = np.linspace(0, 6 * period, 6 * n + 1)
    path = shear(math.sqrt(2) * A * np.cos(omega * t), len(t))  # Mandel amplitude A
    state = point.initial_state(1)
    last = 0.0
    for i, (a, b) in enumerate(zip(path[:-1], path[1:])):
        _, state, losses, _ = point.update(state, a[None], b[None], 0 * b[None], t[1] - t[0])
        if i >= 5 * n:
            last += losses["relaxation"][0]
    expected = 2 * math.pi * mu * A ** 2 * 0.5
    assert math.isclose(last, expected, rel_tol=2e-4)


def test_relaxation_time_follows_arrhenius_and_not_the_stiffness():
    """Revised Eq. (27): tau_j(T) = tau_ref exp[(H/R)(1/T - 1/T_ref)], the same at any gk."""
    p = SteelParameters(relaxation=[Relaxation("C", 12e6, 2.2, 84100.0)], micro=OFF,
                        temperature=320.0, T_ref=298.0)
    tau = p.relaxation_times(np.array([1.0, 0.5]))
    expected = 2.2 * math.exp(84100.0 / 8.314462618 * (1 / 320 - 1 / 298))
    assert np.allclose(tau[:, 0], [expected, expected])


def test_an_input_with_a_relaxation_exponent_is_refused_unless_it_is_zero():
    from umt_beam import _relaxation
    assert _relaxation({"name": "C", "strength": 12e6, "tau_ref": 2.2, "exponent": 0.0}) == Relaxation("C", 12e6, 2.2)
    with pytest.raises(ValueError, match="revised Eq. \\(27\\)"):
        _relaxation({"name": "C", "strength": 12e6, "tau_ref": 2.2, "exponent": 1.0})


def test_pinning_slides_at_its_threshold_and_saturates():
    G, r, Z = 1.4e9, 2000.0, 2e-5
    p = SteelParameters(pinning=[Pinning("magnetic", G, r, Z)], micro=OFF)
    point = SteelPoint(p)
    gammas = np.linspace(0, 1e-4, 401)
    s, totals, _, state = run(point, shear(gammas, len(gammas)), 0.01)
    zeta = state["zeta"][0, 0]
    assert math.isclose(np.linalg.norm(zeta), Z, rel_tol=1e-9)  # saturated
    assert math.isclose(totals["pinning"], r * Z, rel_tol=1e-9)  # dissipated r |dzeta| in all
    # while sliding, the branch stress 2G|e - zeta| equals the threshold r
    e = gammas / math.sqrt(2)
    sliding = (e > r / (2 * G) * 1.01) & (e < Z * 0.99)
    branch = s[:, 5] - p.mu_b * gammas[1:]
    assert np.allclose(branch[sliding[1:]] * math.sqrt(2), r, rtol=1e-6)


def test_a_reversal_inside_a_step_is_missed_by_the_trapezoid_work_not_by_the_loss():
    """JMPS Eq. (64) at a strain reversal: the trapezoid of the end stresses, which the equilibrium also
    uses, misses the whole of a sliding branch's work in the step, so the defect is the step's loss.
    Substeps take the material's defect to nothing and leave the loss as it was: the error was in the
    work, and only a shorter time step puts the reversal where the equilibrium sees it."""
    p = SteelParameters(micro=Microplastic(enabled=False), relaxation=[], pinning=[Pinning("walls", 1.4e9, 2e3, 1.0)])
    point = SteelPoint(p)

    def shear(g):
        e = np.zeros((1, 6))
        e[0, 5] = g
        return e

    _, slid, _, _ = point.integrate(point.initial_state(1), StrainPath(shear(0), shear(2e-5), 1e-4), 1e-4, np.ones(1))
    back = StrainPath(shear(2e-5), shear(0), 1e-4)
    losses = {n: point.integrate(slid, back, 1e-4, np.array([n]))[2] for n in (1, 2, 8, 32, 128)}
    assert math.isclose(losses[1]["defect_abs"][0], losses[1]["pinning"][0], rel_tol=1e-9)
    for n in (2, 8, 32, 128):
        assert math.isclose(losses[n]["pinning"][0], losses[1]["pinning"][0], rel_tol=1e-12)
    ratios = [losses[n]["defect_abs"][0] / losses[n]["pinning"][0] for n in (1, 2, 8, 32, 128)]
    assert all(b < a for a, b in zip(ratios, ratios[1:])) and ratios[-1] < 1e-4


def test_pinning_loop_area_equals_its_loss():
    p = SteelParameters(pinning=[Pinning("breakaway", 0.6e9, 4500.0, 4e-5)], micro=OFF)
    point = SteelPoint(p)
    t = np.linspace(0, 2, 801)
    gamma = 3e-5 * np.sin(2 * math.pi * t)
    path = shear(gamma, len(t))
    s, totals, stored, _ = run(point, path, t[1] - t[0])
    work = np.sum(0.5 * (np.concatenate([[0], s[:-1, 5]]) + s[:, 5]) * np.diff(gamma))
    assert math.isclose(work - stored[-1], totals["pinning"], rel_tol=1e-3)


def test_microplastic_return_lands_on_the_yield_surface_and_drives_both_indices():
    p = SteelParameters(micro=Microplastic(True, 155e6, 1e9, 0.10, 0.20, "fixed"))
    point = SteelPoint(p)
    eps = shear(3e-3)
    s, state, losses, _ = point.update(point.initial_state(1), shear(0), eps, eps / 0.1, 0.1)
    f = 0.02
    e = eps[0, 5] / math.sqrt(2)
    X = 2 * p.mu0 * e - (p.h_acc(f) + 1e9) / f * state["pbar"][0, 5]
    assert math.isclose(abs(X), math.sqrt(2 / 3) * 155e6, rel_tol=1e-10)
    assert losses["microplastic"][0] > 0 and state["gk"][0] < 1 and state["gc"][0] < 1
    rhoT = p.rho0 * p.temperature
    assert math.isclose(state["sk"][0], losses["microplastic"][0] / rhoT, rel_tol=1e-9)
    assert math.isclose(state["sc"][0], losses["microplastic"][0] / rhoT, rel_tol=1e-9)  # shared friction
    assert math.isclose(state["gk"][0], math.exp(-p.alpha * state["sk"][0]), rel_tol=1e-9)
    assert losses["release"][0] >= 0


def test_seeded_activation_releases_stored_energy():
    point = SteelPoint(benchmark_parameters())
    t = np.linspace(0, 2, 129)
    exx = 1.1e-3 * np.sin(2 * math.pi * t)
    path = np.column_stack([exx, -0.3 * exx, -0.3 * exx, 0 * t, 0 * t, 0 * t])
    _, totals, _, state = run(point, path, t[1] - t[0])
    assert totals["microplastic"] > 0 and totals["release"] > 0
    assert state["sphys"][0] > 0 and state["gk"][0] < 1


def test_kelvin_shear_rates_from_the_spec_table():
    """Spec Section 9: G = 80 GPa, eta = 1 GPa s, gamma 0 -> 0.001 over 0.1 s."""
    nu = 0.3
    p = SteelParameters(E0=2 * 80e9 * (1 + nu), nu=nu, micro=OFF, eta_lattice=1e9)
    point = SteelPoint(p)
    state = point.initial_state(1)
    for rate, stress, tangent, factor in [(0.010, 90e6, 90e9, 10.0), (0.020, 100e6, 100e9, 20.0)]:
        s, *_ = point.update(state, shear(0), shear(1e-3), shear(rate), 0.1)
        assert math.isclose(s[0, 5], stress, rel_tol=1e-12)
        D = point.tangent(state, shear(0), shear(1e-3), shear(rate), 0.1, factor)
        assert math.isclose(D[0, 5, 5], tangent, rel_tol=1e-6)


def test_finite_difference_tangent_matches_the_relaxation_closed_form():
    mu, tau, dt = 5e9, 0.05, 0.02
    p = SteelParameters(relaxation=[Relaxation("one", mu, tau)], micro=OFF)
    point = SteelPoint(p)
    eps = np.array([[4e-4, -1e-4, -1e-4, 2e-4, 0, 1e-4]])
    D = point.tangent(point.initial_state(1), 0 * eps, eps, 0 * eps, dt, 0)
    relaxed = 2 * mu * (1 - tau / dt * (-math.expm1(-dt / tau)))  # shear stiffness lost in the step
    dev = np.diag([1, 1, 1, 0.5, 0.5, 0.5]) - np.outer([1, 1, 1, 0, 0, 0], [1, 1, 1, 0, 0, 0]) / 3
    expected = point.elastic_tangent(np.ones(1))[0] - relaxed * dev
    assert np.allclose(D[0], expected, rtol=1e-6, atol=1e-6 * p.E0)


def test_inadmissible_parameters_are_refused():
    with pytest.raises(ValueError, match="mu_b"):
        SteelPoint(SteelParameters(relaxation=[Relaxation("big", 90e9, 1.0)], micro=OFF))
    with pytest.raises(ValueError, match="Eq. \\(22\\)"):
        SteelPoint(SteelParameters(pinning=[Pinning("big", 70e9, 1e3, 1e-4)],
                                   micro=Microplastic(True, 155e6, 0.0, 0.9, 1.0)))
    with pytest.raises(ValueError):
        SteelPoint(SteelParameters(phi_k0=1.0))


def test_very_slow_relaxation_keeps_its_heat():
    """At dt/tau = 1e-8 a ramp from equilibrium dissipates 2 mu |v|^2 dt^3 / (3 tau): the closed form
    once cancelled to zero."""
    from umt_beam import _ramp_integral
    x = np.array([1e-8, 1e-3, 0.0499, 0.0501, 0.5, 5.0])
    exact = x - 1.5 + 2 * np.exp(-x) - 0.5 * np.exp(-2 * x)
    big = x > 0.04
    assert np.allclose(_ramp_integral(x)[big], exact[big], rtol=1e-12)
    assert math.isclose(_ramp_integral(np.array([1e-8]))[0], 1e-24 / 3 - 1e-32 / 4, rel_tol=1e-12)

    mu, dt = 12e6, 1e-3
    tau = dt / 1e-8
    p = SteelParameters(relaxation=[Relaxation("slow", mu, tau)], micro=OFF)
    point = SteelPoint(p)
    gamma = 1e-4
    _, state, losses, _ = point.update(point.initial_state(1), shear(0), shear(gamma), shear(gamma / dt), dt)
    v = gamma / math.sqrt(2) / dt  # Mandel rate of the deviatoric shear
    x = dt / tau
    assert math.isclose(losses["relaxation"][0], 2 * mu * v ** 2 * dt ** 3 / (3 * tau) * (1 - 0.75 * x),
                        rel_tol=1e-9)
    # the branch barely moves: xi = v dt^2 / (2 tau) to leading order
    assert math.isclose(state["xi"][0, 0, 5], v * dt ** 2 / (2 * tau), rel_tol=1e-6)


def test_substeps_bring_the_microplastic_return_to_the_end_of_step_yield_surface():
    """A strong structural reaction moves Phi_k, hence the active fraction f, within the step. The
    return holds f at its value at the start of a substep (JMPS Section 8.2), so it leaves the
    driving force above the yield threshold by that lag, which shrinks with the substeps."""
    p = SteelParameters(micro=Microplastic(True, 155e6, 1e9, 0.10, 0.20, "seeded"), reaction_power=3.4e9)
    point = SteelPoint(p)
    path = StrainPath(shear(0), shear(3e-3), 0.1)
    excess = []
    for n in (1, 64, 128, 256):
        _, state, losses, _ = point.integrate(point.initial_state(1), path, 0.1, np.array([n]))
        f1 = p.active_fraction(1 - state["gk"])[0]
        X = 2 * p.mu0 * deviator(mandel_strain(shear(3e-3))) - (p.h_acc(f1) + 1e9) / f1 * state["pbar"]
        excess.append(np.linalg.norm(X) / (math.sqrt(2 / 3) * 155e6) - 1)
    assert excess[0] > 0.8  # one substep: far above
    assert 0 < excess[3] < 0.01
    assert 1.8 < excess[1] / excess[2] < 2.2 and 1.8 < excess[2] / excess[3] < 2.2  # first order


def test_the_manuscripts_substep_table_is_reproduced():
    """JMPS Table 4, the microplastic branch alone: the summed absolute work defect and the loss,
    J/m^3, for a ramp to (1.10e-3, -3.3e-4, -3.3e-4), to every printed digit."""
    point = SteelPoint(SteelParameters(micro=Microplastic(True, 155e6, 1e9, 0.1, 0.2)))
    path = StrainPath(np.zeros((1, 6)), np.array([[1.10e-3, -3.3e-4, -3.3e-4, 0, 0, 0]]), 1.0)
    for n, defect, loss in ((1, 839.991656, 1679.847072), (8, 14.589515, 1680.142929), (32, 0.977471, 1680.158908),
                            (128, 0.036808, 1680.161923), (256, 0.014336, 1680.162374)):
        _, _, losses, _ = point.integrate(point.initial_state(1), path, 1.0, np.array([n]))
        assert abs(losses["defect_abs"][0] - defect) < 1e-6
        assert abs(sum(losses[k][0] for k in LOSSES) - loss) < 1e-6


def test_the_release_force_is_the_derivative_of_the_stored_energy():
    """JMPS Eq. (24): Yk = Psi0 - gk (d Psi0 / d f) f'(Phi_k) is -d(gk Psi0)/d Phi_k at fixed strain
    and microscopic variables, through f as well, and the release energy a step reports tends to
    the integral of Yk over Phi_k."""
    p = SteelParameters(micro=Microplastic(True, 155e6, 1e9, 0.1, 0.2), reaction_power=1e7)
    point = SteelPoint(p)
    eps, dt = shear(3e-3), 0.1
    path = StrainPath(shear(0), eps, dt)
    _, state, _, _ = point.integrate(point.initial_state(1), path, dt, np.array([64]))
    e, z = mandel_strain(eps), (state["xi"], state["zeta"], state["pbar"])
    psi0 = lambda f: point._free_energy(e, *z, f)[0]
    stored = lambda phi: (1 - phi) * psi0(p.active_fraction(np.array([phi])))
    phi, h = float(1 - state["gk"][0]), 1e-5
    f, hf = p.active_fraction(np.array([phi])), 1e-5
    slope = float(p.active_fraction(np.array([phi + h]))[0] - p.active_fraction(np.array([phi - h]))[0]) / (2 * h)
    force = psi0(f) - (1 - phi) * (psi0(f + hf) - psi0(f - hf)) / (2 * hf) * slope
    assert math.isclose(force, -(stored(phi + h) - stored(phi - h)) / (2 * h), rel_tol=1e-6)
    assert force > psi0(f)  # the accommodation stiffness falls as f grows: more energy is released
    # held there, only the reaction moves Phi_k: the release against Yk at the middle of the change
    _, after, losses, _ = point.update(state, eps, eps, 0 * eps, 1e-4)
    change = float(state["gk"][0] - after["gk"][0])
    assert change > 0 and math.isclose(losses["release"][0], force * change, rel_tol=0.02)


def test_a_rate_reversal_within_a_step_still_heats():
    """Shear rate +0.001 -> -0.001 1/s over h = 0.1 s, eta = 1 GPa s: the strain returns, so the
    integrator's work is zero, but the linear rate path dissipates eta h (r0^2 + r0 r1 + r1^2)/3."""
    p = SteelParameters(micro=OFF, eta_lattice=1e9, temperature=300.0)
    point = SteelPoint(p)
    state = point.initial_state(1)
    state["rate"] = deviator(mandel_strain(shear(1e-3)))
    eps = shear(2e-4)
    _, new, losses, _ = point.update(state, eps, eps, shear(-1e-3), 0.1, "linear")
    assert math.isclose(losses["lattice"][0], 100 / 3, rel_tol=1e-12)  # 33.3333 J/m^3
    assert math.isclose(new["sc"][0] - state["sc"][0], 1.4245014245e-5, rel_tol=1e-9)  # J/(kg K)
    # a constant rate path (a static step) heats as its own work
    _, _, losses, _ = point.update(state, eps, eps, shear(-1e-3), 0.1)
    assert math.isclose(losses["lattice"][0], 1e9 * 0.1 * 1e-6, rel_tol=1e-12)


def test_a_temperature_at_each_point_matches_runs_at_each_uniform_temperature():
    """With the temperature field on, the Arrhenius times and Q/T use each point's own temperature."""
    base = dict(relaxation=[Relaxation("Snoek C", 12e6, 2.2, 84100.0)], micro=Microplastic(True, 155e6, 1e9, 0.1, 0.2))
    eps = np.array([[1e-3, -3e-4, -3e-4, 0, 0, 4e-3], [1e-3, -3e-4, -3e-4, 0, 0, 4e-3]])
    point = SteelPoint(SteelParameters(**base))
    s, state, losses, _ = point.update(point.initial_state(2), 0 * eps, eps, eps / 0.1, 0.1,
                                       temperature=np.array([298.0, 340.0]))
    for i, T in enumerate((298.0, 340.0)):
        alone = SteelPoint(SteelParameters(**base, temperature=T))
        s1, state1, losses1, _ = alone.update(alone.initial_state(1), 0 * eps[:1], eps[:1], eps[:1] / 0.1, 0.1)
        assert np.allclose(s[i], s1[0], rtol=1e-13)
        assert np.isclose(state["sc"][i], state1["sc"][0], rtol=1e-13)
        assert np.isclose(losses["relaxation"][i], losses1["relaxation"][0], rtol=1e-13)
    assert losses["relaxation"][1] != losses["relaxation"][0]


def test_a_reversing_nonproportional_path_converges_under_substeps():
    """Axial stretch out and back with shear a quarter period behind, microplastic flow moving
    Phi_k, pinning and relaxation together: every loss, the stored energy, the three entropies,
    both indices and the internal variables settle as the substeps double."""
    p = benchmark_parameters()
    p.micro = Microplastic(True, 155e6, 1e9, 0.10, 0.20, "seeded")
    p.reaction_power = 2e7
    point = SteelPoint(p)
    corners = [np.array([[1.5e-3 * math.sin(a), -4.5e-4 * math.sin(a), -4.5e-4 * math.sin(a), 0, 0, 2e-3 * (1 - math.cos(a))]])
               for a in np.linspace(0, 2 * math.pi, 13)]

    def walk(n):
        state, totals = point.initial_state(1), {}
        for a, b in zip(corners[:-1], corners[1:]):
            _, state, losses, stored = point.integrate(state, StrainPath(a, b, 0.01), 0.01, np.array([n]))
            for k in LOSSES:
                totals[k] = totals.get(k, 0.0) + losses[k][0]
        return np.array([*(totals[k] for k in LOSSES if totals[k]), stored[0], state["sphys"][0], state["sc"][0],
                         state["sk"][0], 1 - state["gc"][0], 1 - state["gk"][0], *(np.linalg.norm(state[k]) for k in ("xi", "zeta", "pbar"))])

    exact = walk(1024)
    errors = [np.abs(walk(n) / exact - 1).max() for n in (8, 32, 128)]
    assert errors[0] > 2.5 * errors[1] and errors[1] > 2.5 * errors[2] and errors[2] < 5e-3, errors


def test_the_saturated_pinning_update_is_the_constrained_minimum():
    """Eq. (60) on the ball |z| = Z: no point of the ball near the returned one, and not the
    bisection on the bound's multiplier either, gives a smaller G|e - z|^2 + r|z - zeta_n|."""
    from umt_beam import _ball_by_bisection
    rng = np.random.default_rng(3)
    P, Z, G, r = 4000, 2e-5, 1.4e9, 2000.0
    zn = rng.normal(size=(P, 6))
    zn *= (Z * np.minimum(1, rng.uniform(0, 1.3, P)) / np.linalg.norm(zn, axis=1))[:, None]
    e = rng.normal(size=(P, 6))
    e *= (10 ** rng.uniform(-4.5, -2, P) / np.linalg.norm(e, axis=1))[:, None]
    z = SteelPoint(SteelParameters())._pinning(e, zn, G, r, Z)
    cost = lambda x: G * ((e - x) ** 2).sum(axis=1) + r * np.linalg.norm(x - zn, axis=1)
    over = np.linalg.norm(z, axis=1) > Z * (1 - 1e-9)
    assert over.mean() > 0.9 and np.linalg.norm(z, axis=1).max() <= Z * (1 + 1e-12)
    other = _ball_by_bisection(e[over], zn[over], np.full(over.sum(), r / (2 * G)), Z)
    assert np.abs(z[over] - other).max() < 1e-9 * Z
    for _ in range(5):
        near = z + 1e-3 * Z * rng.normal(size=z.shape)
        near *= np.minimum(1, Z / np.linalg.norm(near, axis=1))[:, None]
        assert np.all(cost(z) <= cost(near) * (1 + 1e-12))


def test_the_specifications_unsymmetric_tangent():
    """Spec Eq. (26) and the numbers printed under it: a microplastic step in pure shear has a symmetric
    tangent; with 0.001 added to each normal strain |D - D^T| / |D| = 4.52e-5. Both move Phi_k by 1.20924e-5."""
    p = SteelParameters(E0=200e9, nu=0.25, temperature=300.0, T_ref=300.0,
                        micro=Microplastic(True, 60e6, 1e9, 0.10, 1.0, "fixed"))
    point = SteelPoint(p)
    start, zero = point.initial_state(1), np.zeros((1, 6))
    for normal, expected in ((0.0, 0.0), (1e-3, 4.52e-5)):
        eps = np.array([[normal, normal, normal, 1e-3, 0, 0]])
        _, state, _, _ = point.update(start, zero, eps, eps / 0.1, 0.1)
        assert abs((1 - state["gk"][0]) - 1.20924e-5) < 1e-10
        D = point.tangent(start, zero, eps, eps / 0.1, 0.1, 0.0)[0]
        assert abs(np.linalg.norm(D - D.T) / np.linalg.norm(D) - expected) < 1e-7
