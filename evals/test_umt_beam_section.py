"""Shape functions and cross-sections of the 3-D beam program (umt_beam.py)."""

import math

import numpy as np
import pytest

import umt_beam as section
from umt_beam import HEX20_NODES, QUAD8_NODES, gauss_hex, hex20, quad8


@pytest.mark.parametrize("shape,nodes", [(hex20, HEX20_NODES), (quad8, QUAD8_NODES)])
def test_shape_functions_interpolate_and_sum_to_one(shape, nodes):
    N, dN = shape(nodes)
    assert np.allclose(N, np.eye(len(nodes)), atol=1e-14)
    rng = np.random.default_rng(1)
    points = rng.uniform(-1, 1, (7, nodes.shape[1]))
    N, dN = shape(points)
    assert np.allclose(N.sum(axis=1), 1)
    assert np.allclose(dN.sum(axis=1), 0)
    h = 1e-6
    for k in range(nodes.shape[1]):
        step = np.zeros(nodes.shape[1])
        step[k] = h
        numeric = (shape(points + step)[0] - shape(points - step)[0]) / (2 * h)
        assert np.allclose(numeric, dN[:, :, k], atol=1e-8)


def test_hex_rule_integrates_the_cube_volume():
    points, weights = gauss_hex(3)
    assert len(points) == 27 and math.isclose(weights.sum(), 8.0)


def test_rectangle_properties_are_exact():
    s = section.rectangle(0.1, 0.2, 0.025)
    p = s.properties()
    assert math.isclose(p["area"], 0.02, rel_tol=1e-12)
    assert math.isclose(p["I_z"], 0.1 * 0.2 ** 3 / 12, rel_tol=1e-12)
    assert math.isclose(p["I_y"], 0.2 * 0.1 ** 3 / 12, rel_tol=1e-12)
    assert np.allclose(p["centroid"], 0, atol=1e-15)


def test_i_section_area_and_strong_axis_moment():
    d, b, tf, tw = 0.3, 0.15, 0.012, 0.008
    s = section.i_section(d, b, tf, tw, 0.01)
    p = s.properties()
    area = 2 * b * tf + (d - 2 * tf) * tw
    inertia = b * d ** 3 / 12 - (b - tw) * (d - 2 * tf) ** 3 / 12
    assert math.isclose(p["area"], area, rel_tol=1e-12)
    assert math.isclose(p["I_z"], inertia, rel_tol=1e-12)


def test_t_section_is_moved_to_its_centroid():
    d, b, tf, tw = 0.2, 0.16, 0.02, 0.01
    s = section.t_section(d, b, tf, tw, 0.01)
    flange, web = b * tf, (d - tf) * tw
    centroid = (flange * (d - tf / 2) + web * (d - tf) / 2) / (flange + web)
    assert math.isclose(s.shift[0], centroid, rel_tol=1e-12)
    assert np.allclose(s.properties()["centroid"], 0, atol=1e-12)


def test_box_channel_and_angle_areas():
    assert math.isclose(section.box(0.2, 0.3, 0.02, 0.01, 0.02).properties()["area"],
                        0.2 * 0.3 - 0.18 * 0.26, rel_tol=1e-12)
    assert math.isclose(section.channel(0.2, 0.08, 0.01, 0.006, 0.01).properties()["area"],
                        2 * 0.08 * 0.01 + 0.18 * 0.006, rel_tol=1e-12)
    assert math.isclose(section.angle(0.1, 0.075, 0.01, 0.01).properties()["area"],
                        0.1 * 0.01 + 0.065 * 0.01, rel_tol=1e-12)


def test_circle_and_tube_follow_their_arcs():
    r = 0.05
    p = section.circle(2 * r, 0.01).properties()
    assert math.isclose(p["area"], math.pi * r ** 2, rel_tol=2e-4)
    assert math.isclose(p["I_z"], math.pi * r ** 4 / 4, rel_tol=5e-4)
    q = section.tube(0.1, 0.01, 0.01).properties()
    assert math.isclose(q["area"], math.pi * (0.05 ** 2 - 0.04 ** 2), rel_tol=2e-4)


def test_custom_polygon_with_a_hole_is_meshed_conformingly():
    outer = [(0, 0), (0.3, 0.05), (0.25, 0.25), (0.02, 0.2)]
    hole = [(0.1, 0.08), (0.15, 0.08), (0.15, 0.13), (0.1, 0.13)]
    s = section.custom(outer, [hole], 0.02)
    expected = abs(section.polygon_area(outer)) - abs(section.polygon_area(hole))
    assert math.isclose(s.properties()["area"], expected, rel_tol=1e-9)
    assert len(s.quads) > 20


def test_custom_rectilinear_polygon_uses_the_grid():
    outline = [(0, 0), (0, 0.2), (0.05, 0.2), (0.05, 0.05), (0.2, 0.05), (0.2, 0)]
    s = section.build_section({"type": "custom", "outline": outline, "element_size": 0.025})
    assert math.isclose(s.properties()["area"], 0.2 * 0.05 + 0.15 * 0.05, rel_tol=1e-12)


def test_bad_sections_are_refused():
    with pytest.raises(ValueError):
        section.i_section(0.1, 0.1, 0.06, 0.01, 0.01)
    with pytest.raises(ValueError):
        section.custom([(0, 0), (1, 1), (1, 0), (0, 1)], [], 0.1)  # a bow tie crosses itself
    with pytest.raises(ValueError):
        section.tube(0.1, 0.06, 0.01)
