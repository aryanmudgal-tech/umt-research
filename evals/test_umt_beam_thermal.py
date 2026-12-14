"""The temperature field of the 3-D beam program (spec Section 10): its matrices and surfaces, the
thermoelastic (Kelvin) cooling of a bar pulled fast, the heat balance and the energy balance with
the thermal strain, and the isothermal limit."""

import math

import numpy as np

import umt_beam as section
from umt_beam import Microplastic, Model, Problem, Relaxation, SteelParameters, Thermal, ThermalField
from umt_beam import benchmark_parameters, cycle_losses, extrude, solve, stations


def elastic(**thermal):
    return SteelParameters(micro=Microplastic(enabled=False), thermal=Thermal(enabled=True, **thermal))


def test_the_convecting_surface_is_the_whole_outer_surface():
    """int h N dA over the outline carried along the length and the two ends, holes included."""
    length = 0.6
    shapes = [(section.rectangle(0.04, 0.08, 0.01), 2 * (0.04 + 0.08), [(0.04, 0.02)]),
              (section.i_section(0.2, 0.1, 0.012, 0.008, 0.01), 4 * 0.1 + 2 * 0.2 - 2 * 0.008, None),
              (section.box(0.2, 0.3, 0.02, 0.01, 0.02), 2 * (0.2 + 0.3) + 2 * (0.18 + 0.26),
               [(0.15, 0.1), (0.13, 0.09)])]
    params = elastic()
    for shape, perimeter, faces in shapes:
        mesh = extrude(shape, stations(length, 3))
        field = ThermalField(Model(mesh, params.rho0), params, {"surfaces": "convection", "h": 2.0})
        area = shape.properties()["area"]
        surface = perimeter * length + 2 * area
        assert math.isclose(field.H.sum(), 2.0 * surface, rel_tol=1e-9)
        capacity = params.rho0 * params.thermal.specific_heat
        assert math.isclose(field.C.sum(), capacity * area * length, rel_tol=1e-10)
        if faces:  # every node the surface touches is on an outer face (y, z: half depth, half width)
            touched = np.unique(field.H.tocoo().row)
            x, y, z = mesh.nodes[touched].T
            on = np.isclose(x, 0) | np.isclose(x, length)
            for half_y, half_z in faces:
                on |= np.isclose(np.abs(y), half_y) | np.isclose(np.abs(z), half_z)
            assert on.all()
        conduction = field.L - field.H
        assert np.abs(conduction @ np.ones(field.n)).max() < 1e-9 * np.abs(conduction).max()
        # a linear temperature carries the conductivity times its gradient: K T = surface flux only
        x = mesh.nodes[:, 0]
        interior = (x > 1e-9) & (x < length - 1e-9)
        assert np.abs((conduction @ x)[interior]).max() < 1e-8 * np.abs(conduction @ x).max()
    insulated = ThermalField(Model(mesh, params.rho0), params, {"surfaces": "insulated"})
    assert insulated.H.nnz == 0


def test_a_bar_pulled_fast_cools_by_the_kelvin_amount():
    """Adiabatic uniaxial stress sigma: rho c dT = -3 alpha gk K0 T d(tr eps) with tr eps =
    sigma / (3 gk K0) + 3 alpha dT, so dT / T = -alpha dsigma / (rho c + 9 alpha^2 gk K0 T), and to
    the size of dT / T0 in the denominator T = T0 exp(-alpha sigma / (rho c + 9 alpha^2 gk K0 T0))."""
    params = elastic()
    sigma, b = 100e6, 0.05
    mesh = extrude(section.rectangle(b, b, 0.025), stations(1.0, 20))  # the clamp is felt 0.5 m away on 10
    loads = [{"kind": "point", "x": 1.0, "force": [sigma * b * b, 0, 0], "time": {"type": "ramp", "t_ramp": 1e-3}}]
    pb = Problem(mesh, params, [{"x": 0.0, "type": "fixed"}], loads)
    run = solve(pb, {"type": "static", "duration": 1e-3, "steps": 2})
    th, gk = params.thermal, 1 - params.phi_k0
    rho_c = params.rho0 * th.specific_heat
    expected = params.temperature * math.expm1(-th.expansion * sigma / (
        rho_c + 9 * th.expansion ** 2 * gk * params.K0 * params.temperature))
    middle = run.T[mesh.station_nodes(mesh.station_index(0.5))] - params.temperature
    assert np.allclose(middle, expected, rtol=1e-5, atol=0), (middle.min(), middle.max(), expected)
    last = run.history[-1]
    assert last["T_max"] < params.temperature
    # the field's heat is the source it was given, to rounding
    assert abs(last["heat_defect"]) < 1e-9 * abs(last["heat_generated"])
    # elastic: the work goes into the stored energy and the thermoelastic exchange, nothing is lost
    assert last["lost"] == 0 and last["thermoelastic_exchange"] < 0  # cooling gives energy back
    assert abs(last["energy_defect"]) < 1e-6 * last["work"]


def struck(params, steps=40, thermal=None):
    mesh = extrude(section.rectangle(0.05, 0.1, 0.05), stations(1.0, 4))
    loads = [{"kind": "point", "x": 1.0, "force": [0, -4e4, 0], "time": {"type": "half_sine", "t_d": 1e-3}}]
    pb = Problem(mesh, params, [{"x": 0.0, "type": "fixed"}], loads, thermal)
    return solve(pb, {"type": "dynamic", "dt": 4e-3 / steps, "steps": steps}, monitor=(1.0, 0, 0))


def test_the_heat_held_is_the_heat_generated_less_the_heat_given_off():
    """A struck cantilever with temperature-dependent relaxation and lattice viscosity, convecting
    to the surroundings: 1^T C (T - T_start) = int heat dV - int int h (T - T0) dA dt, to rounding."""
    params = SteelParameters(relaxation=[Relaxation("one", 20e9, 2e-3, 30e3)], micro=Microplastic(enabled=False),
                             eta_lattice=2e7, thermal=Thermal(enabled=True))
    run = struck(params, thermal={"surfaces": "convection", "h": 5e4})
    last = run.history[-1]
    assert last["lost"] > 0 and last["T_max"] > params.temperature
    assert last["heat_to_surroundings"] > 0
    assert abs(last["heat_defect"]) < 1e-11 * max(abs(last["heat_generated"]), abs(last["heat_stored"]))
    assert last["conduction_loss"] > 0
    # Eq. (18) is no worse than without the temperature field (the relaxation's own step error)
    params.thermal = Thermal(enabled=False)
    alone = struck(params).history[-1]
    own = [r["energy_defect"] - r["path_work_beyond_steps"] for r in (last, alone)]
    assert abs(own[0] - own[1]) < 1e-3 * abs(last["thermoelastic_exchange"])


def test_the_energy_balance_closes_with_the_thermoelastic_exchange():
    """Lattice viscosity alone closes Eq. (18) to the solver tolerance, and still does when part of
    the work leaves the mechanics through the thermal strain."""
    params = SteelParameters(micro=Microplastic(enabled=False), eta_lattice=2e7, thermal=Thermal(enabled=True))
    last = struck(params).history[-1]
    assert abs(last["thermoelastic_exchange"]) > 1e-5 * last["work"]
    assert abs(last["energy_defect"] - last["path_work_beyond_steps"]) < 1e-8 * last["work"]
    # entropy: the losses and the Fourier conduction both generate it
    assert last["entropy_generated"] > 0


def test_without_thermal_expansion_an_elastic_beam_is_the_isothermal_one():
    mesh = extrude(section.rectangle(0.05, 0.1, 0.05), stations(1.0, 4))
    loads = [{"kind": "point", "x": 1.0, "force": [0, -1e4, 0], "time": {"type": "half_sine", "t_d": 1e-3}}]
    runs = []
    for thermal in (Thermal(enabled=False), Thermal(enabled=True, expansion=0.0)):
        params = SteelParameters(micro=Microplastic(enabled=False), thermal=thermal)
        pb = Problem(mesh, params, [{"x": 0.0, "type": "fixed"}], loads)
        runs.append(solve(pb, {"type": "dynamic", "dt": 2e-4, "steps": 10}, monitor=(1.0, 0, 0)))
    assert [r["uy"] for r in runs[0].history] == [r["uy"] for r in runs[1].history]
    assert np.all(runs[1].T == params.temperature)
    assert "T_max" not in runs[0].history[-1] and "T_max" in runs[1].history[-1]


def test_a_vibrating_elastic_beam_is_damped_by_its_own_heat_flow():
    """Thermoelastic damping: an elastic beam with no mechanical loss, set vibrating, gives up
    mechanical energy as heat through the thermal strain, and its conduction generates entropy."""
    params = elastic(conductivity=5e3)  # a large conductivity brings the relaxation time near the period
    mesh = extrude(section.rectangle(0.01, 0.01, 0.005), stations(0.2, 6))
    loads = [{"kind": "point", "x": 0.2, "force": [0, -50.0, 0]}]
    pb = Problem(mesh, params, [{"x": 0.0, "type": "fixed"}], loads)
    run = solve(pb, {"type": "dynamic", "dt": 2e-4, "steps": 40, "initial": "release"}, monitor=(0.2, 0, 0))
    first, last = run.history[0], run.history[-1]
    assert last["lost"] == 0
    assert last["thermoelastic_exchange"] > 0 and last["conduction_loss"] > 0
    mechanical = last["kinetic"] + last["stored"]
    assert mechanical < first["kinetic"] + first["stored"]
    assert abs(last["energy_defect"]) < 1e-6 * first["stored"]
    assert last["entropy_generated"] > 0
    # the release starts from the preload's own gradients: the Fourier entropy stays unresolved, and
    # Phi_c is reported as an interval; asking for "vibration" is refused, and said so
    assert last["phi_c_max"] == 0 and last["phi_c_upper_max"] > 0 and last["fourier_unresolved"] > 0
    pb.thermal = {"surfaces": "insulated", "fourier_to_phi_c": "vibration"}
    again = solve(pb, {"type": "dynamic", "dt": 2e-4, "steps": 4, "initial": "release"})
    assert again.attribution == "unresolved" and "non-uniform" in again.attribution_why
    assert again.history[-1]["phi_c_max"] == 0


def test_the_written_results_carry_the_temperature(tmp_path):
    import csv
    import json
    from umt_beam import main
    main(["--output", str(tmp_path / "saved")], ask=lambda q: "n" if "Run the analysis now" in q else "",
         say=lambda *a: None)
    config = json.loads((tmp_path / "saved" / "inputs.json").read_text())
    config["material"]["thermal"] = {"enabled": True, "specific_heat": 470.0, "conductivity": 50.0,
                                     "expansion": 12e-6}
    config["thermal"] = {"surfaces": "convection", "h": 10.0}
    (tmp_path / "thermal.json").write_text(json.dumps(config))
    out = tmp_path / "run"
    assert main(["--input", str(tmp_path / "thermal.json"), "--output", str(out)], ask=lambda q: "",
                say=lambda *a: None) == 0
    text = (out / "summary.txt").read_text()
    for words in ("temperature field: on", "temperature field solved", "convect with h = 10 W/(m^2 K)",
                  "Heat balance, spec Eq. (27)", "thermoelastic exchange", "temperature: lowest"):
        assert words in text, words
    assert "isothermal" not in text and "times longer than the section cells" not in text  # about 5 times
    assert "SCALARS temperature" in (out / "result.vtk").read_text()
    assert (out / "plots" / "temperature.png").exists()
    with open(out / "history.csv") as handle:
        last = list(csv.DictReader(handle))[-1]
    assert float(last["T_min"]) < 298.0  # the bending beam cools where it is stretched
    assert abs(float(last["heat_defect"])) < 1e-9 * abs(float(last["heat_generated"]))


def zener(params, depth, omega):
    """Zener's thermoelastic loss of a slender beam of the given depth (Lifshitz and Roukes give
    the same in closed form): Delta sum over odd n of 96 / (pi^4 n^4) w tau_n / (1 + (w tau_n)^2),
    Delta = E alpha^2 T0 / (rho c), tau_n = depth^2 / (n^2 pi^2 kappa)."""
    th = params.thermal
    rho_c = params.rho0 * th.specific_heat
    delta = params.E0 * th.expansion ** 2 * params.temperature / rho_c
    kappa = th.conductivity / rho_c
    total = 0.0
    for n in range(1, 400, 2):
        wt = omega * depth ** 2 / (n * n * math.pi ** 2 * kappa)
        total += 96 / (math.pi ** 4 * n ** 4) * wt / (1 + wt * wt)
    return delta * total


def test_bending_loses_zeners_thermoelastic_damping():
    """A cantilever 40 times as long as deep, on near-cubic elements, under a slow sinusoidal tip
    load: the work per cycle is 2 pi Q^-1 times the peak stored energy, with Zener's Q^-1, at the
    peak of his curve and off it. The clamped end, which is not in uniaxial stress, adds about 1 %;
    elements much longer than the section cells overstate the loss (20 % at 50 times longer)."""
    params = elastic()
    depth, cells, cycles, per = 1e-3, 2, 3, 40
    length = 40 * depth
    mesh = extrude(section.rectangle(depth, depth, depth / cells), stations(length, 40))
    rho_c = params.rho0 * params.thermal.specific_heat
    tau = depth ** 2 / (math.pi ** 2 * params.thermal.conductivity / rho_c)
    for omega_tau in (1.0, 3.0):
        frequency = omega_tau / (2 * math.pi * tau)
        loads = [{"kind": "point", "x": length, "force": [0, -1e-2, 0],
                  "time": {"type": "harmonic", "frequency": frequency}}]
        pb = Problem(mesh, params, [{"x": 0.0, "type": "fixed"}], loads)
        h = solve(pb, {"type": "static", "duration": cycles / frequency, "steps": per * cycles}).history
        lost = h[-1]["work"] - h[-1 - per]["work"]  # the last cycle, past the start
        assert math.isclose(lost, h[-1]["thermoelastic_exchange"] - h[-1 - per]["thermoelastic_exchange"],
                            rel_tol=1e-6)
        q = lost / (2 * math.pi * max(r["stored"] for r in h[-1 - per:]))
        assert math.isclose(q, zener(params, depth, 2 * math.pi * frequency), rel_tol=0.03), (omega_tau, q)


def test_elongated_elements_are_named_in_the_summary():
    from umt_beam import element_aspect, summary
    mesh = extrude(section.rectangle(0.01, 0.01, 0.005), stations(0.2, 4))
    assert math.isclose(element_aspect(mesh), 0.05 / 0.005)
    pb = Problem(mesh, elastic(), [{"x": 0.0, "type": "fixed"}], [{"kind": "point", "x": 0.2, "force": [0, -1.0, 0]}])
    run = solve(pb, {"type": "static", "duration": 1.0, "steps": 1})
    run.seconds = 0.0
    config = {"geometry": {"length": 0.2}, "analysis": {"type": "static"}}
    assert "up to 10 times longer than the section cells" in summary(config, pb, run)


def test_the_fourier_entropy_of_a_reversing_gradient_is_a_third_of_the_endpoint_mean():
    """The gradient going linearly from g0 to -g0 in one step, at a nearly constant T: k h |g0|^2 /
    (3 rho0 T^2), where the endpoint mean gives three times that and the midpoint nothing. A
    gradient halving in the step gives 7/12 of k h |g0|^2 / (rho0 T^2)."""
    params = elastic()
    mesh = extrude(section.rectangle(0.1, 0.1, 0.05), stations(1.0, 4))
    model = Model(mesh, params.rho0)
    field = ThermalField(model, params)
    g0, h, T0, k = 1e-6, 0.5, params.temperature, params.thermal.conductivity
    un = g0 * mesh.nodes[:, 0]
    unit = k * h * g0 ** 2 / (params.rho0 * T0 ** 2)
    assert np.allclose(field.conduction_entropy(un, -un, h), unit / 3, rtol=1e-7)
    assert np.allclose(field.conduction_within_step(un, -un, h), unit / 3, rtol=1e-7)  # all of it: unresolved
    assert np.allclose(field.conduction_entropy(un, 0.5 * un, h), 7 * unit / 12, rtol=1e-7)


def test_the_fourier_entropy_of_free_diffusion_converges_at_second_order():
    """A cosine temperature in an insulated bar decays as exp(-lambda t); its Fourier entropy over
    one decay time is k pi^2 A^2 A_s (1 - e^-2) / (4 lambda T0^2). Two-point Gauss in time on the
    Crank-Nicolson temperatures converges to it at second order, and the share from the change of
    the gradient inside the steps falls with the error."""
    params = elastic()
    th = params.thermal
    area, amplitude = 0.02 * 0.02, 1e-3
    mesh = extrude(section.rectangle(0.02, 0.02, 0.01), stations(1.0, 20))
    model = Model(mesh, params.rho0)
    field = ThermalField(model, params)
    lam = th.conductivity * math.pi ** 2 / (params.rho0 * th.specific_heat)
    exact = (th.conductivity * math.pi ** 2 * amplitude ** 2 * area * (1 - math.exp(-2))
             / (4 * lam * params.temperature ** 2))
    errors, shares = [], []
    for n in (4, 8, 16):
        dt, u = 1 / lam / n, amplitude * np.cos(math.pi * mesh.nodes[:, 0])
        total = within = 0.0
        for _ in range(n):
            u1 = field.step(u, np.zeros(model.gauss_count), dt)
            total += model.volume_integral(params.rho0 * field.conduction_entropy(u, u1, dt))
            within += model.volume_integral(params.rho0 * field.conduction_within_step(u, u1, dt))
            u = u1
        errors.append(total / exact - 1)
        shares.append(within / total)
    assert 3.8 < errors[0] / errors[1] < 4.2 and 3.8 < errors[1] / errors[2] < 4.2
    assert abs(errors[2]) < 5e-4 and shares[2] < 1e-3 and shares[0] > shares[1] > shares[2]


def cosine_bar(expansion, **thermal):
    """An elastic cantilever that starts 5 K cos(pi x / L) away from T0."""
    params = elastic(conductivity=5e3) if expansion else elastic()
    params.thermal.expansion = expansion
    mesh = extrude(section.rectangle(0.02, 0.02, 0.02), stations(0.2, 6))
    rise = 5.0 * np.cos(math.pi * mesh.nodes[:, 0] / 0.2)
    return params, mesh, {"surfaces": "insulated", "initial_rise": rise, **thermal}


def test_conduction_without_vibration_produces_entropy_but_never_phi_c():
    """The review's regression: no load, no motion, a non-uniform initial temperature. The physical
    entropy grows; Phi_c does not, even when the user asks for the vibration attribution."""
    for option in ("unresolved", "vibration"):
        params, mesh, thermal = cosine_bar(0.0, fourier_to_phi_c=option)
        pb = Problem(mesh, params, [{"x": 0.0, "type": "fixed"}], [], thermal)
        run = solve(pb, {"type": "dynamic", "dt": 1.0, "steps": 10})
        last = run.history[-1]
        assert last["kinetic"] == 0 and last["fourier_entropy"] > 0
        assert math.isclose(last["entropy_generated"], last["fourier_entropy"], rel_tol=1e-12)
        assert last["phi_c_max"] == 0 and run.attribution == "unresolved"
        assert math.isclose(last["fourier_unresolved"], last["fourier_entropy"], rel_tol=1e-12)


def test_an_initial_gradient_with_vibration_on_top_stays_unresolved():
    """The mixed case: an imposed gradient and one the motion makes, in the same field. Their split
    cannot be read from the gradient, so none of it enters Phi_c and the interval is reported."""
    params, mesh, thermal = cosine_bar(12e-6, fourier_to_phi_c="vibration")
    loads = [{"kind": "point", "x": 0.2, "force": [0, -500.0, 0], "time": {"type": "harmonic", "frequency": 200.0}}]
    pb = Problem(mesh, params, [{"x": 0.0, "type": "fixed"}], loads, thermal)
    run = solve(pb, {"type": "dynamic", "dt": 2.5e-4, "steps": 40})
    last = run.history[-1]
    assert run.attribution == "unresolved" and last["kinetic"] > 0
    assert last["phi_c_max"] == 0 < last["phi_c_upper_max"]
    assert abs(last["first_law_defect"]) < 1e-6 * last["fourier_entropy"] * params.temperature
    # the same load from a uniform temperature: every gradient is the motion's, and the option holds
    pb = Problem(mesh, params, [{"x": 0.0, "type": "fixed"}], loads, {"surfaces": "insulated", "fourier_to_phi_c": "vibration"})
    run = solve(pb, {"type": "dynamic", "dt": 2.5e-4, "steps": 40})
    last = run.history[-1]
    assert run.attribution == "vibration" and last["phi_c_max"] > 0 and last["fourier_unresolved"] == 0
    assert last["phi_c_upper_max"] == last["phi_c_max"]


def test_the_first_law_and_the_entropy_balance_close_over_oscillatory_bending():
    """A cantilever bent back and forth with convecting surfaces. Work is the change of kinetic,
    stored, coupling and heat energy plus the heat that left, with no loss term; the entropy of the
    body changes by what is produced inside less what leaves. The heat the body has gained, past
    the borrowing within a cycle, is the thermoelastic loss, and the loss settles with the step."""
    params = elastic()
    depth = 1e-3
    mesh = extrude(section.rectangle(depth, depth, depth / 2), stations(20 * depth, 10))
    tau = depth ** 2 / (math.pi ** 2 * params.thermal.conductivity / (params.rho0 * params.thermal.specific_heat))
    frequency = 1 / (2 * math.pi * tau)
    loads = [{"kind": "point", "x": 20 * depth, "force": [0, -1.0, 0], "time": {"type": "harmonic", "frequency": frequency}}]
    pb = Problem(mesh, params, [{"x": 0.0, "type": "fixed"}], loads, {"surfaces": "convection", "h": 100.0})
    net, residual = [], []
    for per in (20, 40, 80):
        run = solve(pb, {"type": "static", "duration": 3 / frequency, "steps": 3 * per})
        last = run.history[-1]
        net.append(cycle_losses(run))
        assert abs(last["first_law_defect"]) < 1e-5 * last["thermoelastic_exchange"]
        residual.append(abs(last["entropy_defect"]) / last["fourier_entropy"])
        produced = last["heat_stored"] + last["heat_to_surroundings"] + last["coupling_energy"]
        assert math.isclose(produced + last["stored"] - run.baseline, last["work"], rel_tol=1e-6)
        assert math.isclose(net[-1][-1], net[-1][-2], rel_tol=0.02)  # the cycle has settled
    change = [abs(net[i + 1][-1] - net[i][-1]) for i in range(2)]
    assert change[0] / change[1] > 3 and change[1] < 5e-3 * net[-1][-1]  # second order in the step
    assert residual[0] / residual[1] > 3 and residual[1] / residual[2] > 3 and residual[2] < 2e-3, residual
