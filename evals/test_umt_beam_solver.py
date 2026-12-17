"""Static and dynamic solution of the 3-D beam program: equilibrium, momentum, impulse channels,
energy balance (spec Eq. 18), temporal order and relaxation under a held load."""

import math

import numpy as np
import pytest

import umt_beam as section
from umt_beam import Microplastic, Relaxation, SteelParameters, benchmark_parameters
from umt_beam import extrude, stations
from umt_beam import FacePoints, Problem, Run, SolverError, solve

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


def test_path_work_beyond_the_newmark_work_is_reported_and_the_balance_still_closes():
    mesh = bar(1.0, 4, size=0.05)
    params = SteelParameters(micro=Microplastic(enabled=False), eta_lattice=2e7)
    loads = [{"kind": "point", "x": 1.0, "force": [0, -1e4, 0], "time": {"type": "half_sine", "t_d": 1e-3}}]
    pb = Problem(mesh, params, [{"x": 0.0, "type": "fixed"}], loads)
    coarse, fine = (solve(pb, {"type": "dynamic", "dt": 4e-3 / n, "steps": n}, monitor=(1.0, 0, 0)) for n in (20, 80))
    for run in (coarse, fine):
        last = run.history[-1]
        assert last["path_work_beyond_steps"] > 0 and last["loss_lattice"] > 0
        assert abs(last["energy_defect"] - last["path_work_beyond_steps"]) < 1e-8 * last["work"]
    share = [r.history[-1]["path_work_beyond_steps"] / r.history[-1]["loss_lattice"] for r in (coarse, fine)]
    assert share[1] < share[0] / 10  # second order: four times finer, about sixteen times smaller


def test_reference_traction_carries_the_local_gc_inside_the_face_integral():
    """The review's unit cube: gc = 0.4 + 0.2x + 0.2y and a 100 N/m^2 axial reference traction on
    x = 1 transmit 60 + 20y: Fx = 60 N and Mz = -5/3 N m about the face centre (a volume-mean gc
    scaling the whole vector gave 50 N and no moment)."""
    mesh = extrude(section.rectangle(1.0, 1.0, 0.5), np.array([0.0, 0.5, 1.0]))
    loads = [{"kind": "point", "x": 1.0, "force": [100.0, 0, 0], "convention": "reference"},
             {"kind": "point", "x": 0.5, "force": [100.0, 0, 0], "convention": "reference"},
             {"kind": "line", "x1": 0.0, "x2": 1.0, "force_per_length": [100.0, 0, 0], "convention": "reference"}]
    pb = Problem(mesh, SteelParameters(**ELASTIC), [], loads)
    X = pb.model.points.reshape(-1, 3)
    gc = 0.4 + 0.2 * X[:, 0] + 0.2 * X[:, 1]
    nodes = mesh.nodes
    faces = {}  # gc at the quadrature points of the two loaded faces
    for k in pb.loads.reference_faces:
        points = FacePoints(mesh, pb.material, k).sides[0]
        at = np.einsum("pn,pni->pi", points["N"], nodes[points["nodes"]])
        faces[k] = (0.4 + 0.2 * at[:, 0] + 0.2 * at[:, 1]).reshape(-1, 9)
    for item, force, moment in zip(pb.loads.items, (60.0, 50.0, 50.0), (-5 / 3, -5 / 3, None)):
        f = pb.loads.vector(item, gc, faces).reshape(-1, 3)
        assert math.isclose(f[:, 0].sum(), force, rel_tol=1e-12)
        if moment is not None:  # Mz = sum (x fy - y fx) about the face centre
            assert math.isclose(-(nodes[:, 1] * f[:, 0]).sum(), moment, rel_tol=1e-12)
    total, ref, trans = pb.loads.at(0.0, gc, face_gc=faces)
    assert np.allclose(ref, [300.0, 0, 0]) and math.isclose(trans[0], 160.0, rel_tol=1e-12)


def test_reference_load_uses_the_converged_state_not_the_last_committed_one():
    """An amplified evolving state (a strong relaxation branch, a large alpha) drops gc by about a
    tenth per step: the converged load must be the one the converged state transmits."""
    params = SteelParameters(relaxation=[Relaxation("one", 20e9, 0.05)], micro=Microplastic(enabled=False),
                             temperature=1.0, T_ref=1.0, molar_mass=60.0)
    loads = [{"kind": "point", "x": 1.0, "force": [2e5, 0, 0], "convention": "reference",
              "time": {"type": "ramp", "t_ramp": 1.0}}]
    pb = Problem(bar(1.0, 4), params, [{"x": 0.0, "type": "fixed"}], loads)
    run = solve(pb, {"type": "static", "duration": 1.0, "steps": 4})
    assert run.history[-1]["phi_c_max"] > 0.1
    now = pb.loads.at(1.0, run.state["gc"], face_gc={k: face.gc() for k, face in run.faces.items()})[0]
    assert np.allclose(run.fext, now, rtol=0, atol=1e-9 * np.abs(now).max())
    assert math.isclose(-run.history[-1]["support1_Fx"], now[0::3].sum(), rel_tol=1e-7)


def test_impulse_audit_of_spec_eq_16():
    """Nodal impulse against the Newmark quadrature of the forces, and the point momentum identity
    with pi0 = rho0 N d' / gc, while Phi_c evolves."""
    run = kicked(phi_c0=0.2, params=benchmark_parameters(), steps=30)
    rows = run.history[1:]
    assert all(r["impulse_audit_nodes"] < 1e-6 for r in rows)  # set by the Newton tolerance
    assert all(r["impulse_audit_identity"] < 1e-12 for r in rows)  # exact algebra
    assert all(r["impulse_audit_momentum"] < 1e-12 for r in rows)  # consistent mass
    assert rows[-1]["phi_c_max"] > 0.2
    assert "Impulse audit, spec Eq. (16)" in section_summary(run)


def section_summary(run):
    from umt_beam import summary
    config = {"geometry": {"length": 1.0}, "analysis": {"type": "dynamic"}}
    return summary(config, run.pb, run)


def test_the_released_specimen_does_not_depend_on_the_vibration_step():
    """The review's cube (E0 = 200 MPa, nu = 0, mu_S = 80 MPa, tau = 0.01 s, 0.2 MPa end traction):
    the old five-step preload lasted 5 dt, so dt = 0.001 and 0.01 s released different specimens."""
    params = SteelParameters(E0=200e6, nu=0.0, relaxation=[Relaxation("S", 80e6, 0.01)],
                             micro=Microplastic(enabled=False))
    mesh = extrude(section.rectangle(1.0, 1.0, 0.5), np.array([0.0, 0.5, 1.0]))
    loads = [{"kind": "point", "x": 1.0, "force": [2e5, 0, 0]}]
    pb = Problem(mesh, params, [{"x": 0.0, "type": "fixed"}], loads)
    first = [solve(pb, {"type": "dynamic", "dt": dt, "steps": 1, "initial": "release",
                        "preload": {"ramp": 0.05, "hold": 0.02}}, monitor=(1.0, 0, 0)).history[0]
             for dt in (1e-3, 1e-2)]
    assert first[0]["ux"] == first[1]["ux"] and first[0]["stored"] == first[1]["stored"]
    assert first[0]["kinetic"] == 0


def test_the_preparation_carries_its_viscous_stress_and_heat():
    """The review's one-element cube with lattice viscosity 10 MPa s, a 0.05 s ramp and a 0.02 s
    hold: the preparation once ran with zero strain rates (1 mm, 100 J stored, no heat); with the
    schedule's rates it gives 0.5573 mm, 38.70 J stored and 38.14 J of heat at 10 steps a phase,
    converging to the review's 0.5500 mm, 38.13 J and 37.72 J at 500."""
    params = SteelParameters(E0=200e6, nu=0.0, eta_lattice=1e7, micro=Microplastic(enabled=False))
    mesh = extrude(section.rectangle(1.0, 1.0, 1.0), np.array([0.0, 1.0]))
    pb = Problem(mesh, params, [{"x": 0.0, "type": "fixed"}], [{"kind": "point", "x": 1.0, "force": [2e5, 0, 0]}])

    def prepared(dt=1e-3, **preload):
        run = solve(pb, {"type": "dynamic", "dt": dt, "steps": 1, "initial": "release",
                         "preload": {"ramp": 0.05, "hold": 0.02, "tolerance": None, **preload}}, monitor=(1.0, -0.5, 0.0))
        return run, run.preparation_history[-1]["ux"], run.preparation
    _, ux, pr = prepared(rates=False)
    assert math.isclose(ux, 1e-3, rel_tol=1e-9) and pr["loss_lattice"] == 0
    for steps, want in ((10, (0.5573e-3, 38.70, 38.14)), (500, (0.5500e-3, 38.13, 37.72))):
        run, ux, pr = prepared(steps=steps)
        assert np.allclose((ux, pr["stored"], pr["loss_lattice"]), want, rtol=2e-4)
    assert run.preparation_history[0]["time"] == -0.07
    # held still at the release (the default): no motion and no viscous stress at t = 0
    assert pr["release_kinetic"] == 0 and np.abs(run.release_state["v"]).max() == 0
    state = run.release_state
    elastic = np.einsum("pab,pb->pa", pb.material.elastic_tangent(np.ones(len(state["eps"]))), state["eps"])
    assert np.allclose(state["stress"], elastic, rtol=1e-12, atol=1e-12 * np.abs(elastic).max())
    # the specimen released is the same whatever the vibration step: the preparation has its own
    other, _, other_pr = prepared(dt=1e-7, steps=500)
    assert np.array_equal(other.release_state["d"], state["d"]) and other_pr == pr
    # let go while it creeps: the speed of the last preparation step carries over
    run, _, pr = prepared(steps=10, velocity="continuous")
    assert pr["release_kinetic"] > 0 and run.history[0]["kinetic"] == pr["release_kinetic"]


def test_the_beams_own_weight_stays_on_after_the_release():
    loads = [{"kind": "gravity"}]
    pb = Problem(bar(1.0, 4), SteelParameters(**ELASTIC), [{"x": 0.0, "type": "fixed"}], loads)
    run = solve(pb, {"type": "dynamic", "dt": 1e-4, "steps": 20, "initial": "release"}, monitor=(1.0, 0, 0))
    sag = np.array([r["uy"] for r in run.history])
    assert sag[0] < 0
    assert np.abs(sag - sag[0]).max() < 1e-6 * abs(sag[0])  # nothing was removed, so nothing moves


def test_a_slender_flexible_beam_converges_to_rounding():
    """A 1 mm square cantilever 0.195 m long on elements 78 times longer than their section cells,
    released: rounding holds the residual near 3e-11 N against forces of 5e-4 N, above 1e-8 of
    them, but within a few eps of the size of the terms it is summed from (eps |K| |increment|).
    That is converged to machine precision, not a failure to converge."""
    h, length = 1e-3, 0.195
    mesh = extrude(section.rectangle(h, h, h / 4), stations(length, 10))
    pb = Problem(mesh, SteelParameters(**ELASTIC), [{"x": 0.0, "type": "fixed"}],
                 [{"kind": "point", "x": length, "force": [0, -1e-3, 0]}])
    run = solve(pb, {"type": "dynamic", "dt": 1e-3, "steps": 5, "initial": "release"}, monitor=(length, 0, 0))
    assert any(r["newton_at_rounding"] for r in run.history[1:])
    assert all(r["newton_residual"] < 1e-6 for r in run.history[1:])
    first = run.history[0]
    assert abs(run.history[-1]["energy_defect"]) < 1e-8 * first["stored"]
    assert run.history[-1]["uy"] > first["uy"]  # it swings back up


@pytest.mark.parametrize("velocity", ["zero", "continuous"])
def test_a_tiny_step_is_solved_to_its_force_tolerance(velocity):
    """The review's Kelvin cube (E0 = 200 MPa, nu = 0, eta = 10 MPa s, 0.2 MPa end traction),
    released and run for 200 steps of 1e-8 s. Solved for the total displacement, the inertia
    a0 (d - d_pred) lost its digits and a rule accepting tiny corrections let an 8.2 % force
    residual through; solved for the corrector, every step meets the force test. Released held
    still (v = 0) and released while still creeping (v and a both nonzero from the first step),
    it matches the linear Newmark equations solved directly for the acceleration."""
    from umt_beam import strain_drift
    params = SteelParameters(E0=200e6, nu=0.0, eta_lattice=1e7, micro=Microplastic(enabled=False))
    mesh = extrude(section.rectangle(1.0, 1.0, 1.0), np.array([0.0, 1.0]))
    pb = Problem(mesh, params, [{"x": 0.0, "type": "fixed"}], [{"kind": "point", "x": 1.0, "force": [2e5, 0, 0]}])
    run = solve(pb, {"type": "dynamic", "dt": 1e-8, "steps": 200, "initial": "release",
                     "preload": {"ramp": 0.05, "hold": 0.02, "velocity": velocity}}, monitor=(1.0, 0.5, 0.5))
    rows = run.history[1:]
    assert all(r["newton_residual"] <= 1e-8 and r["newton_at_rounding"] == 0 for r in rows)
    assert all(r["newton_force_residual"] <= 1e-8 * r["newton_force_scale"] for r in rows)
    assert strain_drift(run) < 1e-12  # the increments carry the predictor: eps = B d to rounding
    # the same linear Newmark equations solved for the acceleration, from the same release state
    import scipy.sparse.linalg as spla
    from umt_beam import VISCOUS_PROJECTOR
    model, free, P = pb.model, pb.free, pb.model.gauss_count
    K = model.stiffness(pb.material.elastic_tangent(np.ones(P)))[free][:, free]
    C = model.stiffness(np.broadcast_to(2 * 1e7 * VISCOUS_PROJECTOR, (P, 6, 6)))[free][:, free]
    M = model.M[free][:, free]
    dt, beta, gamma = 1e-8, 0.25, 0.5
    d, v = run.release_state["d"][free], run.release_state["v"][free]
    a = spla.spsolve(M.tocsc(), -(K @ d + C @ v))
    if velocity == "zero":
        assert np.abs(v).max() == 0
    else:  # still creeping at the release: the stress the run starts from carries C v
        assert np.abs(v).max() > 0 and run.preparation["release_kinetic"] > 0
        assert math.isclose(run.history[0]["kinetic"], run.preparation["release_kinetic"], rel_tol=1e-12)
    assert np.abs(a).max() > 0  # the release starts with an acceleration
    lu = spla.splu((M + gamma * dt * C + beta * dt ** 2 * K).tocsc())
    for _ in range(200):
        dp, vp = d + dt * v + (0.5 - beta) * dt ** 2 * a, v + (1 - gamma) * dt * a
        a = lu.solve(-(K @ dp + C @ vp))
        d, v = dp + beta * dt ** 2 * a, vp + gamma * dt * a
    assert np.linalg.norm(run.v[free] - v) <= 1e-9 * np.linalg.norm(v)
    assert np.linalg.norm(run.a[free] - a) <= 1e-9 * np.linalg.norm(a)


def test_the_exact_impulse_of_each_time_function():
    from umt_beam import time_impulse
    cases = [({"type": "constant"}, 2.0, 2.0),
             ({"type": "ramp", "t_ramp": 1.0}, 2.0, 1.5),
             ({"type": "harmonic", "frequency": 5.0}, 0.2, 0.0),
             ({"type": "harmonic", "frequency": 5.0}, 0.1, 2 / (2 * math.pi * 5.0)),
             ({"type": "half_sine", "t_d": 0.3}, 1.0, 2 * 0.3 / math.pi),
             ({"type": "triangle", "t_d": 0.3}, 1.0, 0.15),
             ({"type": "triangle", "t_d": 0.4}, 0.1, 0.4 * 0.25 ** 2),
             ({"type": "rectangle", "t_d": 0.3}, 1.0, 0.3),
             ({"type": "table", "times": [0.0, 1.0, 2.0], "values": [0.0, 1.0, 1.0]}, 3.0, 2.5)]
    for spec, t, expected in cases:
        assert math.isclose(time_impulse(spec, t), expected, rel_tol=1e-12, abs_tol=1e-15), spec


def pulsed(time, dt, steps):
    mesh = bar(1.0, 4, size=0.05, width=0.05, depth=0.05)
    loads = [{"kind": "point", "x": 1.0, "force": [0, -1000.0, 0], "time": time}]
    pb = Problem(mesh, SteelParameters(**ELASTIC), [{"x": 0.0, "type": "fixed"}], loads)
    return solve(pb, {"type": "dynamic", "dt": dt, "steps": steps})


def test_a_half_sine_pulse_delivers_its_exact_impulse_and_a_missed_one_is_flagged():
    """F sin(pi t / t_d) delivers 2 F t_d / pi. Over 20 steps the integrator applies it to the
    trapezoid's (pi / 20)^2 / 12; a pulse that ends before the first sample is applied as nothing,
    which the equilibrium and the impulse audit cannot see (they use the same samples), and the
    summary warns."""
    td = 1e-3
    run = pulsed({"type": "half_sine", "t_d": td}, td / 20, 30)
    (r,) = run.applied_impulse
    assert math.isclose(r["exact"], 2 * td / math.pi, rel_tol=1e-12)
    assert math.isclose(r["exact"] * r["resultant"][1], -2000.0 * td / math.pi, rel_tol=1e-12)
    assert math.isclose(r["relative"], (math.pi / 20) ** 2 / 12, rel_tol=2e-2)
    assert "WARNING" not in section_summary(run)
    missed = pulsed({"type": "half_sine", "t_d": td}, 4 * td, 5)
    assert abs(missed.applied_impulse[0]["applied"]) < 1e-15 and missed.applied_impulse[0]["relative"] > 1 - 1e-12
    assert all(r["impulse_audit_nodes"] < 1e-6 for r in missed.history[1:])  # blind to it
    assert "WARNING: the time step does not resolve this load" in section_summary(missed)


def test_a_load_that_jumps_is_applied_exactly_in_every_step():
    """A rectangular pulse ending on a step boundary, and inside a step: each step applies F times
    its own length while the load is on and nothing after, so the momentum of a free body is
    exact at every step; displacement and velocity carry through the jump, the acceleration of a
    rigid translation falls to zero, and the energy balance holds."""
    F = 1000.0
    for td, count in ((5e-4, 10), (5.3e-4, 11)):
        mesh = bar(1.0, 4, size=0.05, width=0.05, depth=0.05)
        loads = [{"kind": "line", "x1": 0.0, "x2": 1.0, "force_per_length": [0, F, 0],
                  "time": {"type": "rectangle", "t_d": td}}]
        pb = Problem(mesh, SteelParameters(**ELASTIC), [], loads)
        run = solve(pb, {"type": "dynamic", "dt": 1e-4, "steps": 10})
        h = run.history
        assert len(h) == count + 1 and any(math.isclose(r["time"], td, rel_tol=1e-12) for r in h)
        for r in h:
            assert math.isclose(r["momentum_y"], F * min(r["time"], td), rel_tol=1e-9, abs_tol=1e-12)
        (load,) = run.applied_impulse
        assert load["relative"] < 1e-12 and load["interval"] < 1e-9
        mass = pb.params.rho0 * 0.05 * 0.05
        assert len(run.events) == 1 and math.isclose(run.events[0]["acceleration_change"], F / mass, rel_tol=1e-6)
        assert np.abs(run.a).max() < 1e-6 * F / mass  # no force left, no acceleration left
        assert math.isclose(h[-1]["work"], F * td * F * td / (2 * mass), rel_tol=1e-9)
        assert abs(h[-1]["energy_defect"]) < 1e-9 * h[-1]["work"]


def test_a_jump_changes_neither_displacement_nor_velocity_of_a_bending_beam():
    """The state a cantilever carries into the step after a switch-off is the one it ended the step
    before with; the same run cut into steps of another length converges to the same motion."""
    import umt_beam
    seen = []
    original = umt_beam.Run._jump
    try:
        def spy(self, t, lu):
            before = (self.d.copy(), self.v.copy(), self.eps.copy(), {k: v.copy() for k, v in self.state.items()})
            original(self, t, lu)
            seen.append(all(np.array_equal(a, b) for a, b in zip(before[:3], (self.d, self.v, self.eps)))
                        and all(np.array_equal(before[3][k], self.state[k]) for k in self.state))
        umt_beam.Run._jump = spy
        mesh = bar(1.0, 4, size=0.05, width=0.05, depth=0.05)
        loads = [{"kind": "point", "x": 1.0, "force": [0, -1000.0, 0], "time": {"type": "rectangle", "t_d": 2.15e-3}}]
        pb = Problem(mesh, SteelParameters(**ELASTIC), [{"x": 0.0, "type": "fixed"}], loads)
        tips = [solve(pb, {"type": "dynamic", "dt": 4e-3 / n, "steps": n}, monitor=(1.0, 0, 0)).history[-1]["uy"]
                for n in (160, 320, 640)]
    finally:
        umt_beam.Run._jump = original
    assert seen == [True] * 3
    assert abs(tips[2] - tips[1]) < 0.4 * abs(tips[1] - tips[0])


def test_the_preparation_doubles_its_steps_until_the_release_settles_or_says_it_did_not():
    mesh = extrude(section.rectangle(1.0, 1.0, 1.0), np.array([0.0, 1.0]))
    params = SteelParameters(micro=Microplastic(enabled=False), eta_lattice=5e10)
    pb = Problem(mesh, params, [{"x": 0.0, "type": "fixed"}], [{"kind": "point", "x": 1.0, "force": [1e7, 0, 0]}])

    def release(**preload):
        return solve(pb, {"type": "dynamic", "dt": 1e-3, "steps": 1, "initial": "release",
                          "preload": {"ramp": 1.0, **preload}})

    run = release(tolerance=2e-3)
    check = run.preparation["check"]
    worst = [max(v for k, v in d.items() if k != "steps") for d in check["doublings"]]
    assert check["converged"] and worst[-1] <= 2e-3 and run.preparation["steps"] > 20
    assert all(1.7 < a / b < 2.3 for a, b in zip(worst, worst[1:]))  # first order
    for name in ("displacement", "stress", "stored energy", "lattice loss", "physical entropy", "s_c", "s_k",
                 "Phi_c", "Phi_k"):
        assert name in check["doublings"][-1]
    assert "steps doubled to" in section_summary(run) and "NOT CONVERGED" not in section_summary(run)
    short = release(tolerance=1e-6, max_steps=40)
    assert not short.preparation["check"]["converged"] and "NOT CONVERGED" in section_summary(short)
    assert release(tolerance=None).preparation["check"] is None


def test_the_specifications_impulse_example():
    """Spec Eq. (22): F_ref = 100 (1 + t/t_p) N through g_c = 0.9 - 0.2 t/t_p over 0.2 s gives
    J_ref = 30, J_tr = 71/3 and g_c(t_p) J_ref = 21 N s: the state changes while the load acts."""
    tp, steps = 0.2, 400
    loads = [{"kind": "point", "x": 0.5, "force": [0, 100.0, 0], "convention": "reference",
              "time": {"type": "table", "times": [0.0, tp], "values": [1.0, 2.0]}}]
    pb = Problem(bar(1.0, 6, [0.5]), SteelParameters(**ELASTIC), [], loads)
    ref, through = [], []
    for t in np.linspace(0, tp, steps + 1):
        gc = np.full(pb.model.gauss_count, 0.9 - 0.2 * t / tp)
        _, a, b = pb.loads.at(t, gc, face_gc={k: np.full((len(pb.mesh.section_cells), 9), gc[0])
                                              for k in pb.loads.reference_faces})
        ref.append(a[1])
        through.append(b[1])
    J_ref, J_tr = (np.trapezoid(f, dx=tp / steps) for f in (ref, through))
    assert math.isclose(J_ref, 30, rel_tol=1e-12) and math.isclose(J_tr, 71 / 3, rel_tol=1e-5)
    assert math.isclose(0.7 * J_ref, 21, rel_tol=1e-12)


def test_a_moving_observer_sees_the_same_material():
    """Spec Eq. (19): a uniform velocity added to a free, dissipating bar changes no strain, loss or
    index, and adds exactly its own momentum."""
    runs = []
    for V in (0.0, 3.0):
        loads = [{"kind": "point", "x": 0.5, "force": [0, 20000.0, 0], "time": {"type": "half_sine", "t_d": 2e-3}}]
        pb = Problem(bar(1.0, 6, [0.5]), benchmark_parameters(), [], loads)
        run = Run(pb, {"type": "dynamic"}, (1.0, 0, 0))
        run.v = np.tile([V, 0.0, 0.0], len(run.v) // 3)
        runs.append(run.dynamic(1e-4, 30))
    still, moving = (r.history[-1] for r in runs)
    assert still["lost"] > 0 and still["phi_c_max"] > 0
    for key in ("lost", "stored", "phi_c_max", "phi_k_max", "entropy_generated", "momentum_y"):
        assert math.isclose(still[key], moving[key], rel_tol=1e-6), key
    mass = runs[0].pb.model.volume_integral(np.full(runs[0].pb.model.gauss_count, runs[0].pb.params.rho0))
    assert math.isclose(moving["momentum_x"] - still["momentum_x"], 3.0 * mass, rel_tol=1e-9)
    assert math.isclose(moving["ux"] - still["ux"], 3.0 * 3e-3, rel_tol=1e-6)
