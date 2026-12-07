"""Mesh and Galerkin assembly of the 3-D beam program: mass, rigid motion, patch test, bending."""

import math

import numpy as np
import pytest
import scipy.sparse.linalg as spla

import umt_beam as section
from umt_beam import Microplastic, SteelParameters, SteelPoint
from umt_beam import extrude, stations
from umt_beam import Model

ELASTIC = SteelParameters(micro=Microplastic(enabled=False))


def beam(shape, length=1.0, divisions=8, positions=()):
    mesh = extrude(shape, stations(length, divisions, positions))
    return mesh, Model(mesh, ELASTIC.rho0)


def elastic_K(model):
    D = SteelPoint(ELASTIC).elastic_tangent(np.ones(model.gauss_count))
    return model.stiffness(D)


def test_stations_include_every_named_position():
    x = stations(2.0, 4, [0.3, 1.0, 1.95])
    assert {0.0, 0.3, 1.0, 1.95, 2.0} <= set(np.round(x, 12))
    assert np.all(np.diff(x) > 0.1 * 2.0 / 4)
    with pytest.raises(ValueError):
        stations(2.0, 4, [2.5])


def test_mass_matrix_carries_the_physical_mass():
    shape = section.i_section(0.2, 0.1, 0.01, 0.006, 0.01)
    mesh, model = beam(shape, 1.5, 5)
    ones = np.zeros(model.ndof)
    ones[0::3] = 1
    volume = shape.properties()["area"] * 1.5
    assert math.isclose(ones @ model.M @ ones, ELASTIC.rho0 * volume, rel_tol=1e-12)


def test_rigid_motions_cause_no_force():
    mesh, model = beam(section.tube(0.1, 0.01, 0.015), 0.8, 4)
    K = elastic_K(model)
    X = mesh.nodes
    for move in (np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), np.array([0, 0, 1.0])):
        d = np.tile(move, len(X))
        assert np.abs(K @ d).max() < 1e-6 * np.abs(K).max()
    for axis in range(3):
        w = np.zeros(3)
        w[axis] = 1e-3
        d = np.cross(w, X).ravel()
        assert np.abs(K @ d).max() < 1e-6 * np.abs(K).max() * 1e-3


def test_patch_test_reproduces_a_uniform_strain():
    shape = section.custom([(0, 0), (0.1, 0.02), (0.08, 0.12), (-0.01, 0.09)], [], 0.03)
    mesh, model = beam(shape, 0.5, 3)
    A = np.array([[1.0, 0.3, -0.2], [0.1, -0.5, 0.4], [0.25, 0.0, 0.7]]) * 1e-3
    d = (mesh.nodes @ A.T).ravel()
    eps = model.strains(d)
    expected = [A[0, 0], A[1, 1], A[2, 2], A[1, 2] + A[2, 1], A[0, 2] + A[2, 0], A[0, 1] + A[1, 0]]
    assert np.allclose(eps, expected, atol=1e-15)
    # interior nodes feel no force under a uniform stress
    K = elastic_K(model)
    f = K @ d
    boundary = np.unique(np.concatenate([mesh.station_nodes(0), mesh.station_nodes(len(mesh.stations) - 1),
                                         *[np.flatnonzero(_on_outline(mesh))]]))
    interior = np.setdiff1d(np.arange(len(mesh.nodes)), boundary)
    if len(interior):
        assert np.abs(f.reshape(-1, 3)[interior]).max() < 1e-6 * np.abs(f).max()


def _on_outline(mesh):
    s8, c8 = mesh.section_nodes, mesh.section_cells
    edges = np.sort(c8[:, [[0, 4, 1], [1, 5, 2], [2, 6, 3], [3, 7, 0]]].reshape(-1, 3)[:, [0, 2]], axis=1)
    pairs, counts = np.unique(edges, axis=0, return_counts=True)
    edge_nodes = c8[:, [4, 5, 6, 7]].reshape(-1)
    ends = c8[:, [[0, 1], [1, 2], [2, 3], [3, 0]]].reshape(-1, 2)
    outline = set()
    lookup = {tuple(p): c for p, c in zip(pairs, counts)}
    for (a, b), m in zip(ends, edge_nodes):
        if lookup[tuple(sorted((a, b)))] == 1:
            outline |= {a, b, m}
    per = mesh.per_station
    on = np.zeros(len(mesh.nodes), bool)
    for k in range(len(mesh.stations)):
        on[k * per + np.array(sorted(outline))] = True
        if k < len(mesh.stations) - 1:
            corner = [n for n in outline if n < len(mesh.section.points)]
            on[k * per + len(s8) + np.array(corner)] = True
    return on


def test_end_loaded_cantilever_matches_the_elasticity_solution():
    """A slender clamped prism under an end shear: tip deflection against PL^3/3EI plus shear."""
    b, h, L, P = 0.05, 0.1, 1.0, 1000.0
    mesh, model = beam(section.rectangle(b, h, 0.025), L, 20)
    K = elastic_K(model)
    area = b * h
    f = model.section_force(len(mesh.stations) - 1, lambda yz: np.tile([0, -P / area, 0], (len(yz), 1)))
    assert math.isclose(f[1::3].sum(), -P, rel_tol=1e-12)
    fixed = np.concatenate([3 * mesh.station_nodes(0)[:, None] + np.arange(3)]).ravel()
    free = np.setdiff1d(np.arange(model.ndof), fixed)
    u = np.zeros(model.ndof)
    u[free] = spla.spsolve(K[free][:, free].tocsc(), f[free])
    tip = mesh.centre_node(len(mesh.stations) - 1)
    E, nu = ELASTIC.E0, ELASTIC.nu
    G = E / (2 * (1 + nu))
    I = b * h ** 3 / 12
    kappa = 10 * (1 + nu) / (12 + 11 * nu)
    expected = P * L ** 3 / (3 * E * I) + P * L / (kappa * G * area)
    assert math.isclose(-u[3 * tip + 1], expected, rel_tol=0.02)


def test_volume_mean_weights_each_point_by_its_volume():
    """Two elements of lengths 0.1 and 0.9 m with Phi_c 0 and 0.8: the volume mean is 0.72, not 0.40."""
    mesh = extrude(section.rectangle(0.1, 0.1, 0.1), np.array([0.0, 0.1, 1.0]))
    model = Model(mesh, ELASTIC.rho0)
    phi = np.repeat(np.where(mesh.layer == 0, 0.0, 0.8), 27)
    assert math.isclose(model.volume_mean(phi), 0.72, rel_tol=1e-12)
    from umt_beam import Problem, Run
    run = Run(Problem(mesh, ELASTIC, [], []), {})
    run.state["gc"] = 1 - phi
    run._record(0.0, np.zeros(model.ndof))
    assert math.isclose(run.history[-1]["phi_c_mean"], 0.72, rel_tol=1e-12)
