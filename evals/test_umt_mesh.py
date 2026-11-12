"""Offline tests for the reference meshes of the UMT finite element code (tools/umt/mesh.py).

A mesh must fill its body and name the parts of it that loads and supports act
on. The body measures below are integrals over the mesh, so they test the
element geometry as well as the node positions. No API calls.
"""

import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.umt import elements as el  # noqa: E402
from tools.umt import mesh as msh  # noqa: E402


def measure(mesh, integrand=lambda X: 1.0):
    X, _, volume = mesh.gauss_geometry()
    assert (volume > 0).all()  # no element inverted
    return float((integrand(X) * volume).sum())


def test_a_mesh_is_built_from_any_nodes_and_elements():
    nodes = np.array([[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]])
    mesh = msh.Mesh(nodes, np.array([[0, 1, 2, 3]]), el.ELEMENTS["quad4"], {"left": np.array([0, 3])})
    assert measure(mesh) == pytest.approx(1.0)
    assert mesh.dim == 2


def test_nodes_that_do_not_match_the_element_are_refused():
    with pytest.raises(ValueError):
        msh.Mesh(np.zeros((4, 3)), np.array([[0, 1, 2, 3]]), el.ELEMENTS["quad4"])
    with pytest.raises(ValueError):
        msh.Mesh(np.zeros((4, 2)), np.array([[0, 1, 2]]), el.ELEMENTS["quad4"])
    with pytest.raises(ValueError):
        msh.Mesh(np.zeros((4, 2)), np.array([[0, 1, 2, 9]]), el.ELEMENTS["quad4"])


@pytest.mark.parametrize("order, nodes", [(1, 11), (2, 21)])
def test_a_bar_is_cut_along_its_length(order, nodes):
    mesh = msh.bar(2.0, 10, order=order)
    assert len(mesh.nodes) == nodes and len(mesh.elements) == 10
    assert measure(mesh) == pytest.approx(2.0)
    assert mesh.nodes[mesh.sets["left end"]].tolist() == [[0.0]]
    assert mesh.nodes[mesh.sets["right end"]].tolist() == [[2.0]]


@pytest.mark.parametrize("order", [1, 2])
def test_a_rectangle_fills_its_area_and_names_its_sides(order):
    mesh = msh.rectangle(3.0, 0.4, 12, 6, order=order)
    assert measure(mesh) == pytest.approx(1.2)
    assert measure(mesh, lambda X: X[..., 1] ** 2) == pytest.approx(3.0 * 0.4**3 / 12)
    X = mesh.nodes
    assert (X[mesh.sets["left end"], 0] == 0).all() and (X[mesh.sets["right end"], 0] == 3.0).all()
    assert X[mesh.sets["top"], 1] == pytest.approx(0.2) and X[mesh.sets["bottom"], 1] == pytest.approx(-0.2)


def test_a_rectangle_has_a_node_at_mid_height_on_each_end():
    mesh = msh.rectangle(1.0, 0.2, 4, 6)
    for name, x in (("left centre", 0.0), ("right centre", 1.0)):
        assert mesh.nodes[mesh.sets[name]] == pytest.approx(np.array([[x, 0.0]]), abs=1e-12)


def test_the_layers_are_thinner_toward_the_surface_where_a_crack_starts():
    y = np.unique(np.round(msh.rectangle(1.0, 2.0, 2, 16, order=1).nodes[:, 1], 12))
    gaps = np.diff(y)
    assert gaps[0] < gaps[len(gaps) // 2] / 4
    assert gaps == pytest.approx(gaps[::-1])


def test_a_box_fills_its_volume_and_names_its_faces():
    mesh = msh.box(2.0, 0.3, 0.5, 6, 4, 4, order=2)
    assert mesh.kind.name == "hex20"
    assert measure(mesh) == pytest.approx(2.0 * 0.3 * 0.5)
    for name, axis, value in (("top", 1, 0.15), ("bottom", 1, -0.15), ("front", 2, 0.25), ("back", 2, -0.25)):
        assert mesh.nodes[mesh.sets[name], axis] == pytest.approx(value)


@pytest.mark.parametrize("order", [1, 2])
def test_a_round_bar_fills_its_cylinder(order):
    length, diameter = 0.025, 0.0064
    mesh = msh.round_bar(length, diameter, 4, 4, 3, order=order)
    relative = 1e-3 if order == 2 else 0.03
    assert measure(mesh) == pytest.approx(math.pi * diameter**2 / 4 * length, rel=relative)
    assert measure(mesh, lambda X: X[..., 1] ** 2) == pytest.approx(math.pi * diameter**4 / 64 * length, rel=2 * relative)


def test_the_surface_nodes_of_a_round_bar_are_on_its_surface():
    mesh = msh.round_bar(0.025, 0.0064, 4, 4, 3, order=2)
    radius = np.hypot(mesh.nodes[:, 1], mesh.nodes[:, 2])
    assert radius.max() == pytest.approx(0.0032)
    assert radius[mesh.sets["surface"]] == pytest.approx(0.0032)
    assert mesh.nodes[mesh.sets["left centre"]] == pytest.approx(np.zeros((1, 3)), abs=1e-12)


def test_a_round_bar_needs_an_even_core_to_have_a_centre_line():
    with pytest.raises(ValueError):
        msh.round_bar(0.025, 0.0064, 4, 3, 3)


def test_going_quadratic_shares_each_midside_node_between_its_elements():
    linear = msh.rectangle(1.0, 1.0, 2, 2, order=1)
    quadratic = msh.quadratic(linear)
    assert quadratic.kind.name == "quad8"
    assert len(quadratic.nodes) == 9 + 12
    assert (quadratic.elements[:, :4] == linear.elements).all()
    # an edge inside the mesh belongs to both its elements
    assert len(np.unique(quadratic.elements)) == len(quadratic.nodes)


def test_a_midside_node_joins_a_named_set_when_both_ends_of_its_edge_are_in_it():
    quadratic = msh.quadratic(msh.rectangle(1.0, 1.0, 2, 2, order=1))
    assert len(quadratic.sets["left end"]) == 5
    assert (quadratic.nodes[quadratic.sets["left end"], 0] == 0).all()


def test_the_boundary_faces_are_found_and_only_those_on_the_named_side():
    mesh = msh.rectangle(1.0, 1.0, 4, 4, order=2)
    assert len(mesh.faces()) == 16
    left = mesh.faces(mesh.sets["left end"])
    assert left.shape == (4, 3)
    assert (mesh.nodes[left, 0] == 0).all()
    assert mesh.faces(mesh.sets["left end"][:1]).shape[0] == 0


def test_the_end_of_a_bar_is_a_face_of_one_node():
    mesh = msh.bar(1.0, 4, order=2)
    assert mesh.faces().shape == (2, 1)
    assert mesh.nodes[mesh.faces(mesh.sets["right end"])].item() == 1.0


# ------------------------------------------------------------- a pipe: a circular hollow section


def test_a_pipe_is_hex20_bricks_none_inverted_holding_the_volume_of_its_wall():
    from tools.umt import fem

    pipe = msh.pipe(1.0, 0.3, 0.01, 10, 2, 16)
    assert pipe.kind.name == "hex20"
    body = fem.Body(pipe, fem.Elastic(200e9, 0.3, 7850.0))  # refuses an inverted element
    wall = math.pi * (0.15**2 - 0.14**2) * 1.0
    assert body.volume.sum() == pytest.approx(wall, rel=1e-4)  # quadratic arcs on 16 sectors
    assert body.volume.min() > 0


def test_a_pipe_is_round_inside_and_out_and_has_no_centre():
    pipe = msh.pipe(1.0, 0.3, 0.01, 4, 2, 16)
    radius = np.hypot(pipe.nodes[:, 1], pipe.nodes[:, 2])
    # every node lies on a circle of the wall: the layer edges and their middles, never on a chord
    assert np.allclose(sorted(set(np.round(radius, 9))), [0.14, 0.1425, 0.145, 0.1475, 0.15])
    assert np.allclose(radius[pipe.sets["inner surface"]], 0.14) and np.allclose(radius[pipe.sets["outer surface"]], 0.15)
    assert "left centre" not in pipe.sets and "right centre" not in pipe.sets


@pytest.mark.parametrize("thickness, sectors, words", [(0.15, 16, "thinner than the radius"),
                                                       (0.01, 18, "multiple of four")])
def test_a_pipe_that_cannot_be_meshed_says_why(thickness, sectors, words):
    with pytest.raises(ValueError, match=words):
        msh.pipe(1.0, 0.3, thickness, 4, 2, sectors)


def test_a_simply_supported_pipe_is_held_on_its_wall_where_the_centre_lines_cross_it():
    from tools.umt import fem

    pipe = msh.pipe(1.0, 0.3, 0.01, 6, 2, 16)
    body = fem.Body(pipe, fem.Elastic(200e9, 0.3, 7850.0))
    supports = fem.simply_supported(body)
    assert supports.restrains_the_body()
    held = {direction: pipe.nodes[supports.dofs[supports.dofs % 3 == direction] // 3] for direction in range(3)}
    assert np.allclose(held[0][:, 0], 0.0) and np.allclose(held[0][:, 1], 0.0)  # along the span: left end, on y = 0
    assert np.allclose(held[2][:, 2], 0.0)  # sideways: on z = 0, at both ends
    assert np.abs(held[1][:, 1]).max() <= 0.5 * 0.15 * (1 + 1e-9)  # up and down: the middle half of the depth
