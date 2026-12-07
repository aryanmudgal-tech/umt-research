"""Static and dynamic solution of the 3-D beam program: equilibrium, momentum, impulse channels,
energy balance (spec Eq. 18), temporal order and relaxation under a held load."""

import math

import numpy as np
import pytest

import umt_beam as section
from umt_beam import Microplastic, Relaxation, SteelParameters, benchmark_parameters
from umt_beam import extrude, stations
from umt_beam import Problem, SolverError, solve

ELASTIC = dict(micro=Microplastic(enabled=False))


def bar(length=1.0, divisions=6, positions=(), size=0.05, width=0.05, depth=0.1):
    return extrude(section.rectangle(width, depth, size), stations(length, divisions, positions))


def test_static_cantilever_balances_its_load():
    mesh = bar(divisions=10)
    loads = [{"kind": "point", "x": 1.0, "force": [0, -5000.0, 0], "time": {"type": "ramp", "t_ramp": 1.0}}]
    pb = Problem(mesh, SteelParameters(**ELASTIC), [{"x": 0.0, "type": "fixed"}], loads)
    run = solve(pb, {"type": "static", "duration": 1.0, "steps": 4}, monitor=(1.0, 0, 0))
    last = run.history[-1]
    assert math.isclose(last["support1_Fy"], 5000.0, rel_tol=1e-8)
    assert abs(last["support1_Fx"]) < 1e-6 * 5000 and abs(last["support1_Fz"]) < 1e-6 * 5000
    assert last["uy"] < 0
    assert abs(last["energy_defect"]) < 1e-6 * last["work"]  # elastic: work stored, nothing lost


def test_simply_supported_beam_with_a_line_load_and_moment():
    mesh = bar(2.0, 8, [0.5, 1.5])
    loads = [{"kind": "line", "x1": 0.5, "x2": 1.5, "force_per_length": [0, -2000.0, 0]},
             {"kind": "moment", "x": 2.0, "moment": [0, 0, 300.0]}]
    supports = [{"x": 0.0, "type": "pinned"}, {"x": 2.0, "type": "roller"}]
    pb = Problem(mesh, SteelParameters(**ELASTIC), supports, loads)
    run = solve(pb, {"type": "static", "duration": 1.0, "steps": 1})
    last = run.history[-1]
    # statics of the whole body: reactions R1 + R2 = 2000 N, moment about x = 0
    R1, R2 = last["support1_Fy"], last["support2_Fy"]
    assert math.isclose(R1 + R2, 2000.0, rel_tol=1e-8)
    assert math.isclose(R2 * 2.0 + 300.0, 2000.0 * 1.0, rel_tol=1e-8)


def test_unsupported_static_beam_is_refused():
    pb = Problem(bar(), SteelParameters(**ELASTIC), [{"x": 1.0, "type": "roller"}],
                 [{"kind": "point", "x": 0.5, "force": [0, -1.0, 0]}])
    with pytest.raises(SolverError, match="rigid motion"):
        solve(pb, {"type": "static", "duration": 1.0, "steps": 1})


def kicked(phi_c0=0.0, convention="physical", params=None, steps=60):
    """A free-free bar struck sideways by a half-sine pulse at mid-length."""
    p = params or SteelParameters(**ELASTIC)
    p.phi_c0 = phi_c0
    mesh = bar(1.0, 6, [0.5])
    loads = [{"kind": "point", "x": 0.5, "force": [0, 1000.0, 0], "convention": convention,
              "time": {"type": "half_sine", "t_d": 2e-3}}]
    pb = Problem(mesh, p, [], loads)
    return solve(pb, {"type": "dynamic", "dt": 1e-4, "steps": steps}, monitor=(1.0, 0, 0))


def test_free_bar_gains_exactly_the_impulse_it_receives():
    run = kicked()
    times = np.array([r["time"] for r in run.history])
    force = 1000.0 * np.where(times <= 2e-3, np.sin(np.pi * times / 2e-3), 0.0)
    impulse = np.trapezoid(force, times)
    assert math.isclose(run.history[-1]["momentum_y"], impulse, rel_tol=1e-9)
    assert abs(run.history[-1]["momentum_x"]) < 1e-9 * impulse


def test_reference_impulse_is_transmitted_through_gc():
    """Spec Eq. (3): a reference channel delivers gc times its impulse; elastic, gc stays 0.7."""
    run = kicked(phi_c0=0.3, convention="reference")
    last = run.history[-1]
    assert math.isclose(last["J_tr_y"], 0.7 * last["J_ref_y"], rel_tol=1e-12)
    assert math.isclose(last["momentum_y"], last["J_tr_y"], rel_tol=1e-9)


def test_physical_loads_give_the_same_motion_whatever_phi_c():
    """Spec Section 8: with prescribed physical loads, changing gc alone changes no displacement."""
    a = kicked(0.0, params=benchmark_parameters(), steps=30)
    b = kicked(0.4, params=benchmark_parameters(), steps=30)
    ua = np.array([r["uy"] for r in a.history])
    ub = np.array([r["uy"] for r in b.history])
    assert np.array_equal(ua, ub)
    assert b.history[-1]["phi_c_max"] > 0.4


def test_energy_balance_of_a_released_cantilever():
    """Eq. (18): kinetic plus stored energy changes by the external work minus every loss."""
    mesh = bar(1.0, 6)
    loads = [{"kind": "point", "x": 1.0, "force": [0, -20000.0, 0]}]
    pb = Problem(mesh, benchmark_parameters(), [{"x": 0.0, "type": "fixed"}], loads)
    run = solve(pb, {"type": "dynamic", "dt": 2e-4, "steps": 60, "initial": "release"}, monitor=(1.0, 0, 0))
    first, last = run.history[0], run.history[-1]
    assert first["kinetic"] == 0 and first["stored"] > 0
    assert last["lost"] > 0 and last["kinetic"] > 0
    assert abs(last["energy_defect"]) < 0.02 * last["lost"]
    assert abs(last["energy_defect"]) < 1e-3 * first["stored"]
    assert last["phi_c_max"] > 0 and last["phi_k_max"] > 0


def test_endpoint_rate_keeps_second_order_accuracy():
    """Spec Section 9: average-acceleration Newmark with the endpoint viscous rate is second order."""
    mesh = bar(1.0, 4, size=0.05)
    params = SteelParameters(micro=Microplastic(enabled=False), eta_lattice=2e7)
    pb = Problem(mesh, params, [{"x": 0.0, "type": "fixed"}], [{"kind": "point", "x": 1.0, "force": [0, -1e4, 0]}])
    end = 4e-3
    tips = []
    for steps in (20, 40, 80):
        run = solve(pb, {"type": "dynamic", "dt": end / steps, "steps": steps, "initial": "release"},
                    monitor=(1.0, 0, 0))
        tips.append(run.history[-1]["uy"])
    order = math.log2(abs(tips[0] - tips[1]) / abs(tips[1] - tips[2]))
    assert 1.8 < order < 2.3


def test_held_load_creeps_toward_the_relaxed_modulus():
    """A relaxation branch under a held axial force: the stretch grows by about E0/E_relaxed."""
    mu1, tau = 20e9, 0.05
    params = SteelParameters(relaxation=[Relaxation("one", mu1, tau)], micro=Microplastic(enabled=False))
    mesh = bar(1.0, 6)
    loads = [{"kind": "point", "x": 1.0, "force": [1e5, 0, 0]}]
    pb = Problem(mesh, params, [{"x": 0.0, "type": "fixed"}], loads)
    run = solve(pb, {"type": "static", "duration": 1.0, "steps": 40}, monitor=(1.0, 0, 0))
    start, end = run.history[1]["ux"], run.history[-1]["ux"]
    K, mu = params.K0, params.mu0
    E0, Er = 9 * K * mu / (3 * K + mu), 9 * K * (mu - mu1) / (3 * K + mu - mu1)
    assert end > start
    # the first step already relaxes a little (dt = tau/2), so compare with the fully relaxed end
    assert math.isclose(end / start, E0 / Er, rel_tol=0.08)
    assert run.history[-1]["loss_relaxation"] > 0


def test_viscous_heat_beyond_the_newmark_work_is_reported_and_the_balance_still_closes():
    mesh = bar(1.0, 4, size=0.05)
    params = SteelParameters(micro=Microplastic(enabled=False), eta_lattice=2e7)
    loads = [{"kind": "point", "x": 1.0, "force": [0, -1e4, 0], "time": {"type": "half_sine", "t_d": 1e-3}}]
    pb = Problem(mesh, params, [{"x": 0.0, "type": "fixed"}], loads)
    coarse, fine = (solve(pb, {"type": "dynamic", "dt": 4e-3 / n, "steps": n}, monitor=(1.0, 0, 0)) for n in (20, 80))
    for run in (coarse, fine):
        last = run.history[-1]
        assert last["viscous_heat_beyond_work"] > 0 and last["loss_lattice"] > 0
        assert abs(last["energy_defect"]) < 1e-8 * last["work"]
    share = [r.history[-1]["viscous_heat_beyond_work"] / r.history[-1]["loss_lattice"] for r in (coarse, fine)]
    assert share[1] < share[0] / 10  # second order: four times finer, about sixteen times smaller
