"""Offline tests for the elements of the UMT finite element code (tools/umt/elements.py).

Every element is a set of shape functions N on natural coordinates, and the
formulation asks of them what Section 8 of it says: they must reproduce constant
translations. The tests also hold them to the interpolation they claim, and the
Gauss points to the exact integrals they are used for. No API calls.
"""

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.umt import elements as el  # noqa: E402

ALL = list(el.ELEMENTS.values())
IDS = [kind.name for kind in ALL]


def sample(kind, count=12, seed=1):
    return np.random.default_rng(seed).uniform(-1, 1, (count, kind.dim))


@pytest.mark.parametrize("kind", ALL, ids=IDS)
def test_the_shape_functions_add_up_to_one_so_a_translation_is_reproduced(kind):
    N, dN = kind.shape(sample(kind))
    assert np.allclose(N.sum(axis=1), 1.0)
    assert np.allclose(dN.sum(axis=1), 0.0)


@pytest.mark.parametrize("kind", ALL, ids=IDS)
def test_each_shape_function_is_one_at_its_own_node_and_zero_at_the_others(kind):
    N, _ = kind.shape(kind.natural)
    assert np.allclose(N, np.eye(kind.nodes))


@pytest.mark.parametrize("kind", ALL, ids=IDS)
def test_the_derivatives_are_those_of_the_shape_functions(kind):
    xi = sample(kind, 5) * 0.9
    _, dN = kind.shape(xi)
    step = 1e-6
    for direction in range(kind.dim):
        shift = np.zeros(kind.dim)
        shift[direction] = step
        forward, _ = kind.shape(xi + shift)
        backward, _ = kind.shape(xi - shift)
        assert np.allclose(dN[:, :, direction], (forward - backward) / (2 * step), atol=1e-7)


@pytest.mark.parametrize("kind", ALL, ids=IDS)
def test_a_linear_field_is_reproduced_exactly(kind):
    # the condition behind the constant-strain patch test
    a = np.arange(1, kind.dim + 1, dtype=float)
    values = kind.natural @ a
    xi = sample(kind)
    N, dN = kind.shape(xi)
    assert np.allclose(N @ values, xi @ a)
    assert np.allclose(np.einsum("qnd,n->qd", dN, values), a)


@pytest.mark.parametrize("name, degree", [("line3", 2), ("quad8", 2), ("hex20", 2)])
def test_the_quadratic_elements_reproduce_a_quadratic(name, degree):
    kind = el.ELEMENTS[name]
    field = lambda x: (x**degree).sum(axis=1)
    N, _ = kind.shape(sample(kind))
    assert np.allclose(N @ field(kind.natural), field(sample(kind)))


@pytest.mark.parametrize("kind", ALL, ids=IDS)
def test_the_gauss_points_measure_the_reference_element_and_integrate_a_product(kind):
    xi, w = kind.gauss()
    assert w.sum() == pytest.approx(2.0**kind.dim)
    # the mass matrix is the product of two shape functions: its sum is the volume
    N, _ = kind.shape(xi)
    assert np.einsum("q,qi,qj->", w, N, N) == pytest.approx(2.0**kind.dim)


def test_the_midside_nodes_follow_the_edges_of_the_linear_element():
    for linear, quadratic in (("line2", "line3"), ("quad4", "quad8"), ("hex8", "hex20")):
        low, high = el.ELEMENTS[linear], el.ELEMENTS[quadratic]
        assert low.quadratic == quadratic
        for k, (a, b) in enumerate(low.edges):
            assert np.allclose(high.natural[low.nodes + k], 0.5 * (low.natural[a] + low.natural[b]))


@pytest.mark.parametrize("kind", ALL, ids=IDS)
def test_every_boundary_face_lies_on_one_side_of_the_element(kind):
    if kind.dim == 1:
        assert [tuple(f) for f in kind.faces] == [(0,), (1,)]
        return
    assert len(kind.faces) == 2 * kind.dim
    for face in kind.faces:
        corners = kind.natural[list(face)]
        assert (np.ptp(corners, axis=0) == 0).sum() == 1  # one natural coordinate is fixed across it


@pytest.mark.parametrize("kind", [k for k in ALL if k.dim > 1], ids=[k.name for k in ALL if k.dim > 1])
def test_a_face_interpolates_like_its_own_facet_element(kind):
    facet = el.ELEMENTS[kind.facet]
    for face in kind.faces:
        corners = kind.natural[list(face)]
        fixed = int(np.flatnonzero(np.ptp(corners, axis=0) == 0)[0])
        free = [d for d in range(kind.dim) if d != fixed]
        # two points on the face in the facet's own coordinates, then the same points on the element
        eta = np.array([[-0.3] * facet.dim, [0.6] * facet.dim])
        Nf, _ = facet.shape(eta)
        where = Nf @ corners
        Ne, _ = kind.shape(where)
        rest = np.delete(np.arange(kind.nodes), list(face))
        assert np.allclose(Ne[:, rest], 0.0, atol=1e-12), (kind.name, face)
        assert np.allclose(Ne[:, list(face)], Nf)
        assert where[:, fixed] == pytest.approx(corners[0, fixed])
        assert free


def test_an_unknown_element_is_refused():
    with pytest.raises(KeyError):
        el.ELEMENTS["tet4"]
