"""Offline tests for the UMT finite element equations (tools/umt/fem.py).

Each test is a statement of the formulation (agent/reference/fem_formulation.md)
held against the code: the element of its Section 10, the rigid-translation check
of Section 8, the energy balance of Eq. (18), and the warning of Section 5 that
the TSI-gradient force must not be added a second time. No API calls.
"""

import math
import sys
from pathlib import Path

import numpy as np
import pytest
import sympy as sp

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.umt import elements as el  # noqa: E402
from tools.umt import fem  # noqa: E402
from tools.umt import mesh as msh  # noqa: E402

STEEL = fem.Elastic(modulus=210e9, poisson=0.3, density=7894.0)
AREA, LENGTH, RHO, E0, H0 = 3e-4, 0.5, 7894.0, 210e9, 4e7


def one_element(area=AREA, length=LENGTH):
    return fem.Body(msh.bar(length, 1, order=1), fem.Elastic(E0, 0.0, RHO), section=area)


def fixed_left(body):
    supports = fem.Supports(body)
    supports.fix(body.mesh.sets["left end"], 0)
    return supports


def _bodies():
    """One small body of every element kind, bent out of true so that nothing is accidentally simple."""
    for name, mesh in (
        ("line2", msh.bar(1.0, 5, order=1)),
        ("line3", msh.bar(1.0, 5, order=2)),
        ("quad4", msh.rectangle(1.0, 0.2, 5, 4, order=1)),
        ("quad8", msh.rectangle(1.0, 0.2, 5, 4, order=2)),
        ("hex8", msh.box(1.0, 0.2, 0.3, 4, 2, 2, order=1)),
        ("hex20", msh.box(1.0, 0.2, 0.3, 3, 2, 2, order=2)),
    ):
        yield pytest.param(fem.Body(mesh, STEEL, section=0.02), id=name)


BODIES = list(_bodies())


def graded_tsi(X, t=0.0):
    return 0.1 + 0.5 * np.abs(X[:, 0]) / (1 + np.abs(X[:, 0]))


def isotropic_rate(dim):
    """A symmetric positive-definite H0 of the size of the strain vector."""
    size = {1: 1, 2: 3, 3: 6}[dim]
    return H0 * (np.eye(size) + 0.2 * (np.ones((size, size)) - np.eye(size)))


# ------------------------------------------------------------- Section 10: the two-node element


def test_the_mass_of_the_two_node_bar_is_that_of_section_10():
    M = one_element().mass().toarray()
    assert M == pytest.approx(RHO * AREA * LENGTH / 6 * np.array([[2, 1], [1, 2]]))


def test_the_stiffness_of_the_two_node_bar_carries_the_structural_tsi():
    K = one_element().stiffness(0.25).toarray()
    assert K == pytest.approx(0.75 * E0 * AREA / LENGTH * np.array([[1, -1], [-1, 1]]))


def test_the_damping_of_the_two_node_bar_carries_the_other_tsi():
    C = one_element().damping(np.array([[H0]]), phi_c=0.4).toarray()
    assert C == pytest.approx(0.6 * H0 * AREA / LENGTH * np.array([[1, -1], [-1, 1]]))


def test_the_dissipated_power_depends_only_on_the_difference_of_the_nodal_velocities():
    C = one_element().damping(np.array([[H0]]), phi_c=0.4)
    rate = np.array([2.0, 5.0])
    expected = 0.6 * H0 * AREA / LENGTH * (5.0 - 2.0) ** 2
    assert rate @ C @ rate == pytest.approx(expected)
    shifted = rate + 17.0
    assert shifted @ C @ shifted == pytest.approx(expected)
    assert C @ shifted == pytest.approx(C @ rate)


# ------------------------------------------------------------- Eqs. (9)-(16): the matrices


@pytest.mark.parametrize("body", BODIES)
def test_the_mass_is_the_physical_mass_whatever_the_direction(body):
    total = RHO * body.volume.sum()
    for direction in range(body.dim):
        r = body.translation(direction)
        assert r @ body.mass() @ r == pytest.approx(total)


def test_nothing_about_the_tsi_can_reach_the_mass_matrix():
    # the formulation: M is not multiplied by 1 - Phi_c, so M-dot is zero and no term in it appears
    import inspect

    assert list(inspect.signature(fem.Body.mass).parameters) == ["self"]


@pytest.mark.parametrize("body", BODIES)
def test_the_shape_functions_reproduce_a_translation(body):
    for direction in range(body.dim):
        r = body.translation(direction)
        assert np.abs(body.B @ r).max() < 1e-7
        moved = (body.N @ r).reshape(-1, body.dim)
        assert moved[:, direction] == pytest.approx(1.0)


@pytest.mark.parametrize("body", BODIES)
def test_internal_forces_do_not_resist_a_uniform_rigid_translation(body):
    K = body.stiffness(graded_tsi)
    C = body.damping(isotropic_rate(body.dim), phi_c=graded_tsi)
    for direction in range(body.dim):
        r = body.translation(direction)
        assert np.abs(K @ r).max() < 1e-6 * abs(K).max()
        assert np.abs(C @ r).max() < 1e-6 * abs(C).max()


@pytest.mark.parametrize("body", BODIES)
def test_the_matrices_are_symmetric_and_the_damping_power_is_not_negative(body):
    K = body.stiffness(graded_tsi)
    C = body.damping(isotropic_rate(body.dim), phi_c=graded_tsi)
    assert abs(K - K.T).max() < 1e-9 * abs(K).max()
    assert abs(C - C.T).max() < 1e-9 * abs(C).max()
    rate = np.random.default_rng(3).normal(size=body.ndof)
    assert rate @ C @ rate >= 0


@pytest.mark.parametrize("body", BODIES)
def test_the_elastic_force_integral_equals_the_stiffness_times_the_displacement(body):
    d = np.random.default_rng(4).normal(size=body.ndof) * 1e-5
    assert body.elastic_force(d, graded_tsi) == pytest.approx(body.stiffness(graded_tsi) @ d, rel=1e-9, abs=1e-3)


@pytest.mark.parametrize("body", BODIES)
def test_the_dissipative_force_of_a_linear_response_is_the_damping_matrix(body):
    H = isotropic_rate(body.dim)
    v = np.random.default_rng(5).normal(size=body.ndof)
    direct = body.dissipative_force(v, lambda rate: rate @ H.T, graded_tsi)
    assert direct == pytest.approx(body.damping(H, graded_tsi) @ v, rel=1e-9, abs=1e-3)


def test_the_strain_and_stress_vectors_keep_the_tensor_power():
    # Section 6: engineering shear strains go with their shear stresses
    body = fem.Body(msh.box(1.0, 1.0, 1.0, 1, 2, 2, order=1), STEEL)
    tensor = np.array([[1.0, 0.5, -0.3], [0.5, -2.0, 0.7], [-0.3, 0.7, 0.4]]) * 1e-4
    d = (body.mesh.nodes @ tensor.T).ravel()
    e = body.strain(d)
    s = body.pristine_stress(d)
    mu = STEEL.modulus / (2 * (1 + STEEL.poisson))
    lam = 2 * mu * STEEL.poisson / (1 - 2 * STEEL.poisson)
    sigma = 2 * mu * tensor + lam * np.trace(tensor) * np.eye(3)
    assert (s * e).sum(axis=1) == pytest.approx(np.tensordot(sigma, tensor) * np.ones(len(e)))


def test_the_elastic_laws_in_two_dimensions_are_plane_stress_and_plane_strain():
    E, nu = STEEL.modulus, STEEL.poisson
    stress = STEEL.matrix(2)
    assert stress[0, 0] == pytest.approx(E / (1 - nu**2))
    assert stress[2, 2] == pytest.approx(E / (2 * (1 + nu)))
    strain = fem.Elastic(E, nu, RHO, plane="strain").matrix(2)
    assert strain[0, 0] == pytest.approx(E * (1 - nu) / ((1 + nu) * (1 - 2 * nu)))
    with pytest.raises(ValueError):
        fem.Elastic(E, nu, RHO, plane="neither").matrix(2)


@pytest.mark.parametrize("body", BODIES)
def test_a_body_force_and_a_traction_sum_to_the_applied_load(body):
    b = np.arange(1.0, body.dim + 1)
    f = body.body_force(b)
    for direction in range(body.dim):
        assert body.translation(direction) @ f == pytest.approx(b[direction] * body.volume.sum())


def test_a_traction_acts_over_the_area_of_the_face():
    t = {1: [3.0], 2: [3.0, -2.0], 3: [3.0, -2.0, 5.0]}
    bar = fem.Body(msh.bar(1.0, 4, order=2), STEEL, section=0.02)
    assert bar.translation(0) @ bar.traction(bar.mesh.sets["right end"], t[1]) == pytest.approx(3.0 * 0.02)
    plate = fem.Body(msh.rectangle(1.0, 0.2, 4, 4, order=2), STEEL, section=0.05)
    f = plate.traction(plate.mesh.sets["top"], t[2])
    assert plate.translation(1) @ f == pytest.approx(-2.0 * 1.0 * 0.05)
    solid = fem.Body(msh.box(1.0, 0.2, 0.3, 3, 2, 2, order=2), STEEL)
    f = solid.traction(solid.mesh.sets["top"], t[3])
    assert solid.translation(2) @ f == pytest.approx(5.0 * 1.0 * 0.3)


def test_a_traction_on_a_side_with_no_face_is_refused():
    plate = fem.Body(msh.rectangle(1.0, 0.2, 4, 4), STEEL)
    with pytest.raises(ValueError):
        plate.traction(plate.mesh.sets["left centre"], [1.0, 0.0])


def test_a_tsi_outside_its_range_is_refused():
    body = one_element()
    for bad in (1.0, -0.1, 2.0):
        with pytest.raises(ValueError):
            body.stiffness(bad)


def test_an_inverted_element_is_refused():
    mesh = msh.bar(1.0, 2, order=1)
    mesh.elements = mesh.elements[:, ::-1]
    with pytest.raises(ValueError):
        fem.Body(mesh, STEEL)


# ------------------------------------------------------------- equilibrium, K_k d = f_ext


def supported_on_every_side(body):
    supports = fem.Supports(body)
    edges = np.unique(body.mesh.faces())
    for direction in range(body.dim):
        supports.fix(edges, direction)
    return supports


@pytest.mark.parametrize("name", ["quad4", "quad8", "hex8", "hex20"])
def test_a_distorted_mesh_passes_the_patch_test(name):
    # a uniform strain on the boundary is uniform everywhere, whatever the shape of the elements
    mesh = {
        "quad4": msh.rectangle(1.0, 1.0, 4, 4, order=1),
        "quad8": msh.rectangle(1.0, 1.0, 4, 4, order=2),
        "hex8": msh.box(1.0, 1.0, 1.0, 3, 4, 4, order=1),
        "hex20": msh.box(1.0, 1.0, 1.0, 2, 2, 2, order=1),
    }[name]
    boundary = np.unique(mesh.faces())
    inside = np.setdiff1d(np.arange(len(mesh.nodes)), boundary)
    mesh.nodes[inside] += np.random.default_rng(6).uniform(-0.02, 0.02, (len(inside), mesh.dim))
    if name == "hex20":
        mesh = msh.quadratic(mesh)
    body = fem.Body(mesh, STEEL, section=0.1)
    gradient = 1e-4 * np.arange(1, mesh.dim**2 + 1).reshape(mesh.dim, mesh.dim)
    exact = (mesh.nodes @ gradient.T).ravel()
    supports = supported_on_every_side(body)
    supports.values = exact[supports.dofs]
    out = fem.static(body, np.zeros(body.ndof), supports, phi_k=0.3)
    assert out.d == pytest.approx(exact, rel=1e-9, abs=1e-12)
    assert np.ptp(body.strain(out.d), axis=0) == pytest.approx(0.0, abs=1e-10)


@pytest.mark.parametrize("phi", [0.0, 0.25, 0.6])
def test_a_uniform_tsi_softens_every_displacement_by_one_minus_phi(phi):
    body = fem.Body(msh.rectangle(1.0, 0.2, 10, 4), STEEL, section=0.1)
    supports = fem.Supports(body)
    supports.fix(body.mesh.sets["left end"], 0)
    supports.fix(body.mesh.sets["left end"], 1)
    force = body.body_force([0.0, -1e6])
    base = fem.static(body, force, supports).d
    assert fem.static(body, force, supports, phi_k=phi).d == pytest.approx(base / (1 - phi))


def test_the_reactions_balance_the_load():
    body = fem.Body(msh.rectangle(1.0, 0.2, 10, 4), STEEL, section=0.1)
    supports = fem.Supports(body)
    for name in ("left end", "right end"):
        supports.fix(body.mesh.sets[name], 1)
    supports.fix(body.mesh.sets["left centre"], 0)
    force = body.body_force([0.0, -1e6])
    out = fem.static(body, force, supports, phi_k=graded_tsi)
    assert body.translation(1) @ (out.reactions + force) == pytest.approx(0.0, abs=1e-5)
    assert np.abs(out.reactions[supports.free]).max() < 1e-6


def test_the_tsi_gradient_force_is_counted_once():
    # Section 5: -sigma0 dPhi/dx is inside the weak form. A bar with a graded TSI carrying
    # one axial force has g_k sigma0 = N/A everywhere, so its stretch is known exactly.
    force, length = 2e5, 2.0
    phi = lambda X, t=0.0: 0.5 * X[:, 0] / length
    body = fem.Body(msh.bar(length, 40), fem.Elastic(E0, 0.0, RHO), section=AREA)
    out = fem.static(body, body.traction(body.mesh.sets["right end"], [force / AREA]), fixed_left(body), phi_k=phi)
    exact = force / (E0 * AREA) * (2 * length) * math.log(2)  # integral of dx / (1 - x / 2L) from 0 to L
    assert out.d[body.mesh.sets["right end"][0]] == pytest.approx(exact, rel=1e-7)
    # a stress is one derivative less accurate than the displacement it comes from
    assert body.carried_stress(out.d, phi) == pytest.approx(force / AREA, rel=2e-4)


def manufactured(body_size=(1.0, 1.0)):
    """A displacement, a TSI field, and the b0 that the component form of Section 5 asks for."""
    x, y = sp.symbols("x y")
    L, H = body_size
    E, nu = STEEL.modulus, STEEL.poisson
    u = [1e-4 * sp.sin(sp.pi * x / L) * sp.cos(sp.pi * y / H), 2e-4 * sp.sin(2 * sp.pi * x / L) * sp.cos(sp.pi * y / H)]
    phi = sp.Rational(1, 5) + sp.Rational(3, 10) * sp.sin(sp.pi * x / L) ** 2 * (1 + y / H)
    a, b = E / (1 - nu**2), E * nu / (1 - nu**2)
    exx, eyy, gxy = sp.diff(u[0], x), sp.diff(u[1], y), sp.diff(u[0], y) + sp.diff(u[1], x)
    sxx, syy, sxy = a * exx + b * eyy, b * exx + a * eyy, E / (2 * (1 + nu)) * gxy
    # rho0 u_tt = g_k d_j sigma0_ij - sigma0_ij d_j Phi_k + b0_i, static
    g = 1 - phi
    bx = -(g * (sp.diff(sxx, x) + sp.diff(sxy, y)) - (sxx * sp.diff(phi, x) + sxy * sp.diff(phi, y)))
    by = -(g * (sp.diff(sxy, x) + sp.diff(syy, y)) - (sxy * sp.diff(phi, x) + syy * sp.diff(phi, y)))
    make = lambda expr: sp.lambdify((x, y), expr, "numpy")
    return make(u[0]), make(u[1]), make(phi), make(bx), make(by)


def manufactured_error(n, order):
    ux, uy, phi, bx, by = manufactured()
    mesh = msh.rectangle(1.0, 1.0, n, n, order=order)
    body = fem.Body(mesh, STEEL)
    supports = supported_on_every_side(body)
    force = body.body_force(lambda X: np.column_stack([bx(X[:, 0], X[:, 1]), by(X[:, 0], X[:, 1])]))
    out = fem.static(body, force, supports, phi_k=lambda X, t=0.0: phi(X[:, 0], X[:, 1]))
    exact = np.column_stack([ux(*mesh.nodes.T), uy(*mesh.nodes.T)]).ravel()
    return np.abs(out.d - exact).max() / np.abs(exact).max()


def test_the_strong_form_of_section_5_is_recovered_with_its_gradient_terms():
    assert manufactured_error(16, 2) < 2e-3


def test_the_error_falls_at_the_rate_of_the_element_as_the_mesh_is_refined():
    assert manufactured_error(8, 2) / manufactured_error(16, 2) > 6  # quadratic elements
    assert manufactured_error(8, 1) / manufactured_error(16, 1) > 3  # linear elements


def test_a_body_free_to_move_is_refused_with_a_reason():
    body = fem.Body(msh.rectangle(1.0, 0.2, 4, 4), STEEL)
    supports = fem.Supports(body)
    supports.fix(body.mesh.sets["left centre"], 0)
    supports.fix(body.mesh.sets["left centre"], 1)
    with pytest.raises(ValueError, match="supports"):
        fem.static(body, np.zeros(body.ndof), supports)


# ------------------------------------------------------------- vibration, K_k phi = omega^2 M phi


def fixed_free_bar(n=40):
    body = fem.Body(msh.bar(LENGTH, n), fem.Elastic(E0, 0.0, RHO), section=AREA)
    return body, fixed_left(body)


def test_the_frequencies_of_a_bar_are_those_of_the_wave_equation_with_the_structural_tsi():
    body, supports = fixed_free_bar()
    frequencies = fem.vibration(body, supports, phi_k=0.19, modes=3).frequencies
    wave = math.sqrt(0.81 * E0 / RHO)
    exact = [(2 * n - 1) * wave / (4 * LENGTH) for n in (1, 2, 3)]
    assert frequencies == pytest.approx(exact, rel=1e-5)


def test_the_tsi_lowers_a_frequency_through_the_stiffness_alone():
    # the mass is not degraded, so the ratio is sqrt(1 - Phi_k) exactly
    body, supports = fixed_free_bar()
    pristine = fem.vibration(body, supports, modes=2).frequencies
    worn = fem.vibration(body, supports, phi_k=0.36, modes=2).frequencies
    assert worn == pytest.approx(0.8 * pristine)


# ------------------------------------------------------------- time, M a + f_diss + K_k d = f_ext


def single_mass(phi_k=0.2, phi_c=0.0):
    body = one_element()
    K = (1 - phi_k) * E0 * AREA / LENGTH
    return body, fixed_left(body), K, RHO * AREA * LENGTH / 3


def test_a_suddenly_applied_load_rings_about_its_static_position():
    body, supports, K, M = single_mass()
    omega = math.sqrt(K / M)
    F = 1e4
    dt = 2 * math.pi / omega / 400
    force = np.array([0.0, F])
    out = fem.transient(body, force, supports, dt=dt, steps=300, phi_k=0.2)
    exact = F / K * (1 - np.cos(omega * out.times))
    assert out.probes[:, 1] == pytest.approx(exact, rel=2e-3, abs=F / K * 2e-3)


def test_the_free_decay_is_set_by_the_damping_of_eq_16():
    body, supports, K, M = single_mass()
    C = 0.5 * H0 * AREA / LENGTH
    omega = math.sqrt(K / M)
    zeta = C / (2 * math.sqrt(K * M))
    assert 0 < zeta < 1
    damped = omega * math.sqrt(1 - zeta**2)
    d0 = np.array([0.0, 1e-3])
    out = fem.transient(body, np.zeros(2), supports, dt=2 * math.pi / omega / 400, steps=400, phi_k=0.2, phi_c=0.5,
                        dissipation=np.array([[H0]]), d0=d0)
    t = out.times
    exact = 1e-3 * np.exp(-zeta * omega * t) * (np.cos(damped * t) + zeta * omega / damped * np.sin(damped * t))
    assert out.probes[:, 1] == pytest.approx(exact, rel=5e-3, abs=1e-6)


def energy_case(dissipation=None, phi_c=0.0, **options):
    body = fem.Body(msh.rectangle(1.0, 0.2, 8, 4), STEEL, section=0.1)
    supports = fem.Supports(body)
    supports.fix(body.mesh.sets["left end"], 0)
    supports.fix(body.mesh.sets["left end"], 1)
    pattern = body.body_force([0.0, -1e6])
    return fem.transient(
        body, lambda t: pattern * math.sin(4000 * t), supports, dt=2e-5, steps=200,
        phi_k=lambda X, t: 0.05 + 2e3 * t * (0.1 + 0.05 * X[:, 0]) / 2, phi_c=phi_c, dissipation=dissipation, **options
    )


def balance(out):
    """Eq. (18) integrated in time: what is left over after every term is counted."""
    e = out.energy
    return e["mechanical"] - e["mechanical"][0] - e["external_work"] + e["dissipated"] + e["released"]


def test_the_energy_balance_of_eq_18_holds_as_the_tsi_rises():
    out = energy_case()
    assert out.energy["released"][-1] > 0
    assert np.abs(balance(out)).max() < 1e-9 * np.abs(out.energy["mechanical"]).max()


def test_the_energy_balance_of_eq_18_holds_with_dissipation_too():
    out = energy_case(dissipation=isotropic_rate(2), phi_c=0.3)
    assert out.energy["dissipated"][-1] > 0
    assert np.abs(balance(out)).max() < 1e-9 * np.abs(out.energy["mechanical"]).max()


def test_no_rate_of_the_stiffness_enters_the_force_balance():
    # Section 7: K_k changing with time adds no term K_k-dot d to the instantaneous balance
    body, supports, _, _ = single_mass()
    out = fem.transient(body, np.array([0.0, 1e4]), supports, dt=1e-6, steps=50,
                        phi_k=lambda X, t: 0.1 + 2e3 * t * np.ones(len(X)))
    assert out.residual < 1e-6 * 1e4


def test_a_boost_of_the_observer_changes_nothing_but_the_velocity():
    # Section 8: d* = d - t r_V for an unsupported body, however it is loaded and degraded
    body = fem.Body(msh.bar(1.0, 6), fem.Elastic(E0, 0.0, RHO), section=AREA)
    free = fem.Supports(body)
    force = np.zeros(body.ndof)
    force[body.mesh.sets["right end"]] = 1e3
    options = dict(dt=1e-6, steps=40, phi_k=graded_tsi, phi_c=graded_tsi, dissipation=np.array([[H0]]))
    still = fem.transient(body, force, free, **options)
    r = 3.0 * body.translation(0)
    moving = fem.transient(body, force, free, v0=-r, **options)
    for k, t in enumerate(still.times):
        assert moving.probes[k] == pytest.approx(still.probes[k] - t * r, rel=1e-8, abs=1e-12)


def test_a_nonlinear_response_given_as_a_function_matches_its_linear_case():
    body, supports, _, _ = single_mass()
    linear = fem.transient(body, np.array([0.0, 1e4]), supports, dt=2e-6, steps=60, phi_k=0.2,
                           dissipation=np.array([[H0]]))
    general = fem.transient(body, np.array([0.0, 1e4]), supports, dt=2e-6, steps=60, phi_k=0.2,
                            dissipation=lambda rate: H0 * rate)
    assert general.probes == pytest.approx(linear.probes, rel=1e-7, abs=1e-12)


def test_a_nonlinear_response_is_retained_and_its_balance_converges():
    body = fem.Body(msh.bar(1.0, 6), fem.Elastic(E0, 0.0, RHO), section=AREA)
    supports = fixed_left(body)
    force = np.zeros(body.ndof)
    force[body.mesh.sets["right end"]] = 1e4
    out = fem.transient(body, force, supports, dt=2e-6, steps=60, phi_k=0.1,
                        dissipation=lambda rate: H0 * rate * (1 + (rate / 10.0) ** 2))
    assert out.residual < 1e-6 * 1e4
    assert out.energy["dissipated"][-1] > 0


def test_the_kinetic_tsi_rises_by_eq_21():
    # a soft bar stretched at a nearly steady rate: 1 / (1 - Phi_c) grows linearly, by the closed form of Eq. (21)
    body = fem.Body(msh.bar(1.0, 1, order=1), fem.Elastic(1.0, 0.0, RHO), section=AREA)
    h0, rate, alpha, temperature, dt = 10.0, 2.0, 5e4, 300.0, 0.01
    supports = fem.Supports(body)
    supports.fix(np.array([0]), 0)
    source = fem.KineticSource(alpha=alpha, temperature=temperature)
    out = fem.transient(body, np.zeros(2), supports, dt=dt, steps=100, phi_c=0.1,
                        dissipation=np.array([[h0]]), kinetic_source=source, v0=np.array([0.0, rate]))
    rates = np.gradient(out.probes[:, 1], out.times)
    assert rates == pytest.approx(rate, rel=0.01)  # the premise
    reference = h0 * rates[1:] ** 2 / temperature  # sigma_v0 : strain rate = T Sigma_ref
    exact = 1 / (1 - 0.1) + alpha / RHO * (reference * dt).sum()
    assert out.phi_c.max() > 0.2  # it did rise
    assert 1 / (1 - out.phi_c[0]) == pytest.approx(exact, rel=2e-3)


# ------------------------------------------------------------- the stress that matters


def test_the_equivalent_stress_of_a_pull_along_one_axis_is_the_pull():
    for mesh in (msh.bar(1.0, 2), msh.rectangle(1.0, 1.0, 2, 2), msh.box(1.0, 1.0, 1.0, 1, 2, 2)):
        body = fem.Body(mesh, STEEL)
        s = np.zeros((1, body.ncomp))
        s[0, 0] = -300e6
        assert body.equivalent_stress(s) == pytest.approx(300e6)


def test_the_equivalent_stress_of_a_shear_is_root_three_times_it():
    body = fem.Body(msh.rectangle(1.0, 1.0, 2, 2), STEEL)
    assert body.equivalent_stress(np.array([[0.0, 0.0, 100e6]])) == pytest.approx(math.sqrt(3) * 100e6)
    solid = fem.Body(msh.box(1.0, 1.0, 1.0, 1, 2, 2), STEEL)
    assert solid.equivalent_stress(np.array([[0, 0, 0, 100e6, 0, 0.0]])) == pytest.approx(math.sqrt(3) * 100e6)


def round_section(radius):
    return lambda X: 2 * np.sqrt(np.maximum(radius**2 - X[:, 1] ** 2, 0.0))


def test_a_simply_supported_body_is_held_over_the_middle_of_its_end_sections_and_nowhere_else():
    body = fem.Body(msh.rectangle(1.0, 0.2, 8, 8), STEEL, section=0.1)
    supports = fem.simply_supported(body)
    assert supports.restrains_the_body()
    held = supports.dofs[supports.dofs % 2 == 1] // 2
    assert set(body.mesh.nodes[held, 0]) == {0.0, 1.0}
    assert np.abs(body.mesh.nodes[held, 1]).max() <= 0.05 + 1e-12  # the middle half of the depth
    pinned = supports.dofs[supports.dofs % 2 == 0] // 2
    assert body.mesh.nodes[pinned] == pytest.approx(np.array([[0.0, 0.0]]), abs=1e-12)


def test_the_supports_of_a_simply_supported_solid_stop_it_without_overdoing_it():
    body = fem.Body(msh.box(1.0, 0.2, 0.3, 4, 4, 4), STEEL)
    supports = fem.simply_supported(body)
    assert supports.restrains_the_body()
    sideways = supports.dofs[supports.dofs % 3 == 2] // 3
    assert sorted(body.mesh.nodes[sideways, 0]) == [0.0, 1.0]  # one pin at each end, so z strain is free


def test_a_line_of_elements_cannot_be_simply_supported():
    with pytest.raises(ValueError):
        fem.simply_supported(fem.Body(msh.bar(1.0, 4), STEEL))


def test_a_simple_support_makes_no_false_stress_peak_at_the_support():
    # a support at a single node would put the highest stress in the body at that node
    radius, length = 0.0032, 0.025
    body = fem.Body(msh.rectangle(length, 2 * radius, 24, 16), STEEL, section=round_section(radius))
    force = body.body_force([0.0, -98800.0 / (math.pi * radius**2)])
    out = fem.static(body, force, fem.simply_supported(body))
    stress = body.equivalent_stress(body.pristine_stress(out.d))
    peak = body.points[int(stress.argmax())]
    assert abs(peak[0] - length / 2) < 0.1 * length and abs(peak[1]) > 0.99 * radius


def test_the_supports_stop_a_rotation_only_if_they_can():
    bar = fem.Body(msh.bar(1.0, 2), STEEL)
    assert fem.Supports(bar).fix(bar.mesh.sets["left end"], 0).restrains_the_body()
    assert not fem.Supports(bar).restrains_the_body()


def test_a_specimen_held_along_its_axis_is_restrained_without_holding_its_section():
    from tools.umt import mesh as msh

    for grid in (msh.bar(1.0, 4), msh.rectangle(1.0, 0.1, 8, 4), msh.box(1.0, 0.1, 0.1, 6, 4, 4),
                 msh.round_bar(1.0, 0.1, 6, 2, 2), msh.pipe(1.0, 0.1, 0.01, 6, 2, 8)):
        body = fem.Body(grid, fem.Elastic(200e9, 0.3, 7850.0))
        supports = fem.held_along(body)
        assert supports.restrains_the_body(), grid.kind.name
        sideways = supports.dofs[supports.dofs % body.dim != 0]
        assert len(sideways) <= 3  # no more than the rigid motions need: the section stays free to contract
