"""The ferritic-steel material point of the 3-D beam program, against closed forms."""

import math

import numpy as np
import pytest

from umt_beam import (Microplastic, Pinning, Relaxation, SteelParameters, SteelPoint,
                      benchmark_parameters, deviator, mandel_strain)

OFF = Microplastic(enabled=False)


def shear(gamma, count=1):
    eps = np.zeros((count, 6))
    eps[:, 5] = gamma
    return eps


def run(point, path, dt, mean_rate=False):
    """Drive one point along engineering strains path (n, 6); return stresses, energies, states."""
    state = point.initial_state(1)
    stresses, totals, stored = [], {}, []
    for a, b in zip(path[:-1], path[1:]):
        rate = (b - a) / dt
        s, state, losses, psi = point.update(state, a[None], b[None], rate[None], dt, mean_rate)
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


def test_microplastic_return_is_admissible_when_phi_k_moves_a_lot_in_one_step():
    """A strong structural reaction moves Phi_k, hence the active fraction f, within the step: the
    return at the start-of-step f left the driving force at 2.15 times the yield threshold here
    (1.89 in the review's own case)."""
    p = SteelParameters(micro=Microplastic(True, 155e6, 1e9, 0.10, 0.20, "seeded"), reaction_power=3.4e9)
    point = SteelPoint(p)
    dt = 0.1
    eps = shear(3e-3)
    s, state, losses, _ = point.update(point.initial_state(1), shear(0), eps, eps / dt, dt)
    assert state["gk"][0] < 0.5  # Phi_k above one half after a single step
    f1 = p.active_fraction(1 - state["gk"])[0]
    e = deviator(mandel_strain(eps))
    X = 2 * p.mu0 * e - (p.h_acc(f1) + 1e9) / f1 * state["pbar"]
    assert math.isclose(np.linalg.norm(X), math.sqrt(2 / 3) * 155e6, rel_tol=1e-9)
    assert math.isclose(losses["yield_ratio"][0], 1.0, rel_tol=1e-9)
    # the friction and the reaction both reach the stiffness history, Eq. (63)
    assert losses["microplastic"][0] > 0


def test_a_rate_reversal_within_a_step_still_heats():
    """Shear rate +0.001 -> -0.001 1/s over h = 0.1 s, eta = 1 GPa s: the strain returns, so the
    integrator's work is zero, but the linear rate path dissipates eta h (r0^2 + r0 r1 + r1^2)/3."""
    p = SteelParameters(micro=OFF, eta_lattice=1e9, temperature=300.0)
    point = SteelPoint(p)
    state = point.initial_state(1)
    state["rate"] = deviator(mandel_strain(shear(1e-3)))
    eps = shear(2e-4)
    _, new, losses, _ = point.update(state, eps, eps, shear(-1e-3), 0.1, True, "linear")
    assert math.isclose(losses["lattice"][0], 100 / 3, rel_tol=1e-12)  # 33.3333 J/m^3
    assert math.isclose(losses["viscous_excess"][0], 100 / 3, rel_tol=1e-12)  # all of it beyond the work
    assert math.isclose(new["sc"][0] - state["sc"][0], 1.4245014245e-5, rel_tol=1e-9)  # J/(kg K)
    # a constant rate path (a static step) heats as its own work
    _, _, losses, _ = point.update(state, eps, eps, shear(-1e-3), 0.1)
    assert math.isclose(losses["lattice"][0], 1e9 * 0.1 * 1e-6, rel_tol=1e-12)
    assert losses["viscous_excess"][0] == 0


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
