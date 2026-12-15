"""The structural reaction of the beam program (manuscript Eqs. 55-57, 63): its closed form, and the
chemical, mechanical and thermal energies and entropies in one ledger."""

import math

import numpy as np

import umt_beam as section
from umt_beam import (Microplastic, Problem, Reaction, SteelParameters, SteelPoint, StrainPath, Thermal,
                      extrude, solve, stations)

OFF = Microplastic(enabled=False)


def test_the_closed_form_is_the_solution_of_the_kinetics():
    """Eq. (56) against the kinetics of Eq. (55) integrated in small steps; H = 0; the stop at chi = 1;
    and no backward reaction from beyond G / H."""
    r = Reaction(True, 8e4, 1e5, 2e-5, 0.1)
    chi, heat, n = 0.1, 0.0, 200000
    for _ in range(n):
        mid = chi + 0.5 * (0.7 / n) * r.mobility * max(r.driving_force - r.curvature * chi, 0)
        rate = r.mobility * max(r.driving_force - r.curvature * mid, 0)
        heat += (r.driving_force - r.curvature * mid) * rate * 0.7 / n
        chi += rate * 0.7 / n
    after, q, work = r.step(np.array([0.1]), 0.7)
    assert math.isclose(after[0], chi, rel_tol=1e-9) and math.isclose(q[0], heat, rel_tol=1e-8)
    assert math.isclose(after[0], 0.8 + (0.1 - 0.8) * math.exp(-2e-5 * 1e5 * 0.7), rel_tol=1e-12)
    assert math.isclose(work[0], q[0] + r.stored(after[0]) - r.stored(0.1), rel_tol=1e-12)
    flat = Reaction(True, 8e4, 0.0, 2e-6)
    after, q, work = flat.step(np.zeros(1), 0.5)
    assert math.isclose(after[0], 0.08, rel_tol=1e-12) and q[0] == work[0]
    after, q, _ = Reaction(True, 3e5, 1e5, 1e-3).step(np.array([0.4]), 10.0)
    assert after[0] == 1.0 and math.isclose(q[0], 3e5 * 0.6 - 0.5e5 * (1 - 0.16), rel_tol=1e-12)
    after, q, work = r.step(np.array([0.95]), 1.0)  # G / H = 0.8 is behind it
    assert after[0] == 0.95 and q[0] == 0 and work[0] == 0


def test_a_reacting_point_without_strain_moves_phi_k_by_its_own_heat():
    """Eq. (57) with Q_chi alone: s_k and s_phys gain Q / (rho0 T), s_c nothing; however the step is cut."""
    p = SteelParameters(micro=OFF, reaction=Reaction(True, 2e6, 1e6, 1e-6))
    point = SteelPoint(p)
    path = StrainPath(np.zeros((1, 6)), np.zeros((1, 6)), 0.8)
    for n in (1, 16):
        _, state, losses, stored = point.integrate(point.initial_state(1), path, 0.8, np.array([n]))
        chi = 2.0 * (1 - math.exp(-0.8))
        chi = min(chi, 1.0)
        heat = 2e6 * chi - 0.5e6 * chi ** 2
        assert math.isclose(state["chi"][0], chi, rel_tol=1e-12)
        assert math.isclose(losses["reaction"][0], heat, rel_tol=1e-12)
        ds = heat / (p.rho0 * p.temperature)
        assert math.isclose(state["sk"][0], ds, rel_tol=1e-12) and math.isclose(state["sphys"][0], ds, rel_tol=1e-12)
        assert state["sc"][0] == 0 and stored[0] == 0
        assert math.isclose(1 - state["gk"][0], -math.expm1(-p.alpha * ds), rel_tol=1e-9)


def test_the_entropy_of_a_heating_step_uses_the_temperature_of_each_substeps_middle():
    """JMPS Eqs. (52) and (63) at T_mid. A prescribed power with the temperature rising linearly from
    298 K to 398 K over 1 s (an interval far larger than any step of a vibration): the entropy is
    the midpoint sum of Q / (rho0 T_mid), second order in the substeps, against the exact integral
    Q / (rho0 dT) ln(398 / 298). At each substep's end temperature it was first order, 13 % low in one."""
    power, rise = 1.0e6, 100.0
    p = SteelParameters(micro=OFF, reaction_power=power)
    point = SteelPoint(p)
    path = StrainPath(np.zeros((1, 6)), np.zeros((1, 6)), 1.0, u0=np.zeros(1), u1=np.full(1, rise), T0=298.0)
    exact = power / (p.rho0 * rise) * math.log((298.0 + rise) / 298.0)
    errors = []
    for n in (1, 4, 16, 64):
        _, state, losses, _ = point.integrate(point.initial_state(1), path, 1.0, np.array([n]))
        middles = 298.0 + rise * (np.arange(n) + 0.5) / n
        assert math.isclose(state["sphys"][0], float(np.sum(power / n / (p.rho0 * middles))), rel_tol=1e-12)
        assert math.isclose(state["sk"][0], state["sphys"][0], rel_tol=1e-12) and state["sc"][0] == 0
        errors.append(state["sphys"][0] / exact - 1)
    assert abs(errors[0]) < 7.1e-3 and abs(errors[-1]) < 3e-6
    for coarse, fine in zip(errors, errors[1:]):
        assert 15 < coarse / fine < 17  # second order: a quarter of the substep, a sixteenth of the error


def test_an_insulated_reacting_beam_is_heated_by_exactly_what_it_dissipates():
    """No load, no expansion: the reservoir's work is the chemical energy stored plus the heat, the heat
    warms the beam by Q / (rho0 c), and the entropy rho0 c ln(T1 / T0) is the entropy produced.
    The prescribed power, which has no chemical state, closes the same ledger."""
    for options in ({"reaction": Reaction(True, 4e6, 2e6, 1e-7)}, {"reaction_power": 1.5e6}):
        p = SteelParameters(micro=OFF, thermal=Thermal(True, expansion=0.0), **options)
        mesh = extrude(section.rectangle(0.02, 0.02, 0.02), stations(0.1, 2))
        pb = Problem(mesh, p, [{"x": 0.0, "type": "fixed"}], [])
        defects = []
        for steps in (5, 10):
            last = solve(pb, {"type": "static", "duration": 2.0, "steps": steps}).history[-1]
            volume, c = 0.1 * 0.02 ** 2, p.thermal.specific_heat
            rise = last["reaction_heat"] / (volume * p.rho0 * c)
            assert rise > 0.1 and math.isclose(last["T_mean"] - p.temperature, rise, rel_tol=1e-9)
            assert abs(last["first_law_defect"]) < 1e-10 * last["chemical_work"]
            assert abs(last["chemical_defect"]) < 1e-12 * last["chemical_work"]
            exact = volume * p.rho0 * c * math.log1p(rise / p.temperature)
            assert math.isclose(last["entropy_state"], exact, rel_tol=1e-9)
            defects.append(abs(last["entropy_defect"]) / exact)
            assert last["entropy_to_surroundings"] == 0 and last["phi_k_max"] > 0 and last["phi_c_max"] == 0
        assert defects[1] < 1e-3 and defects[1] < 0.6 * defects[0]


def test_reaction_load_flow_and_heat_close_one_ledger():
    """Everything at once: a loaded cantilever whose microplastic flow, relaxation and reaction move
    Phi_k and Phi_c, with thermal expansion and convecting surfaces. Mechanical plus chemical work is
    the change of kinetic, stored, coupling, chemical and heat energy plus the heat that left; the
    imbalances of the first law and of the entropy both fall with the step."""
    p = SteelParameters(relaxation=[section.Relaxation("one", 1e9, 0.2)],
                        micro=Microplastic(True, 155e6, 1e9, 0.1, 0.2), thermal=Thermal(True),
                        reaction=Reaction(True, 4e6, 2e6, 2e-7))
    mesh = extrude(section.rectangle(0.02, 0.02, 0.02), stations(0.2, 4))
    loads = [{"kind": "point", "x": 0.2, "force": [0, -1800.0, 0], "time": {"type": "harmonic", "frequency": 1.0}}]
    pb = Problem(mesh, p, [{"x": 0.0, "type": "fixed"}], loads, {"surfaces": "convection", "h": 500.0})
    first, second = [], []
    for steps in (10, 20, 40):
        last = solve(pb, {"type": "static", "duration": 1.0, "steps": steps}).history[-1]
        assert last["loss_microplastic"] > 0 and last["loss_relaxation"] > 0 and last["reaction_heat"] > 0
        assert last["phi_c_max"] > 0 and last["heat_to_surroundings"] > 0 and last["loss_release"] > 0
        assert abs(last["chemical_defect"]) < 1e-12 * last["chemical_work"]
        total = (last["kinetic"] + last["stored"] + last["coupling_energy"] + last["chemical_stored"]
                 + last["heat_stored"] + last["heat_to_surroundings"])
        assert math.isclose(total, last["work"] + last["chemical_work"], rel_tol=1e-3)
        first.append(abs(last["first_law_defect"]) / last["lost"])
        second.append(abs(last["entropy_defect"]) / last["entropy_generated"])
    assert first[0] > 1.8 * first[1] > 3.2 * first[2], first
    assert second[2] < second[0] and second[2] < 1e-3, second


def test_a_reaction_rules_out_the_vibration_attribution():
    p = SteelParameters(micro=OFF, thermal=Thermal(True), reaction=Reaction(True))
    mesh = extrude(section.rectangle(0.02, 0.02, 0.02), stations(0.1, 2))
    pb = Problem(mesh, p, [{"x": 0.0, "type": "fixed"}], [], {"surfaces": "insulated", "fourier_to_phi_c": "vibration"})
    run = solve(pb, {"type": "dynamic", "dt": 1e-4, "steps": 2})
    assert run.attribution == "unresolved" and "independent heat source" in run.attribution_why


def test_the_results_say_what_is_not_implemented_and_what_phi_c_leaves_out():
    """Beside Phi_c stands how the Fourier entropy was treated; every summary names the vacancy
    mechanisms, recovery and healing as absent, a prescribed reaction power as prescribed, and a
    reaction as forward only."""
    mesh = extrude(section.rectangle(0.02, 0.02, 0.02), stations(0.1, 2))
    load = [{"kind": "point", "x": 0.1, "force": [0, -200.0, 0], "time": {"type": "constant"}}]
    for option, power, beside in (("unresolved", 1e5, "whose origin is unresolved"),
                                  ("vibration", 0.0, "DECLARED vibration-generated")):
        p = SteelParameters(micro=OFF, thermal=Thermal(True), reaction_power=power)
        pb = Problem(mesh, p, [{"x": 0.0, "type": "fixed"}], load, {"surfaces": "insulated", "fourier_to_phi_c": option})
        analysis = {"type": "dynamic", "dt": 1e-4, "steps": 4}
        text = section.summary({"geometry": {"length": 0.1}, "analysis": analysis}, pb, solve(pb, analysis))
        (line,) = [x for x in text.split("\n") if x.startswith("  Phi_c: largest")]
        assert beside in line
        assert "Not implemented in this beam solver" in text and "vacancy reaction and vacancy diffusion" in text
        assert "recovery, healing and reverse transformation: the structural reaction runs forward only" in text
        assert ("PRESCRIBED" in text) is (power > 0)
        assert ("forward and irreversible only" in text) is (power > 0)
        assert ("LIMITATION" in text) is (option == "vibration")
