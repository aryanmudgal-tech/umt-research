"""Shape functions and Gauss rules for the 20-node hexahedron and the 8-node quadrilateral.

The hexahedron numbers its nodes as VTK's quadratic hexahedron (cell type 25) does:
corners 0-3 on the face zeta = -1 counterclockwise, corners 4-7 above them on zeta = +1,
then the edge midpoints 8-11 (edges 0-1, 1-2, 2-3, 3-0), 12-15 (edges 4-5, 5-6, 6-7, 7-4)
and 16-19 (edges 0-4, 1-5, 2-6, 3-7). The quadrilateral numbers corners 0-3
counterclockwise, then the midpoints of edges 0-1, 1-2, 2-3 and 3-0.
"""

import numpy as np

HEX20_NODES = np.array([
    (-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1),
    (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1),
    (0, -1, -1), (1, 0, -1), (0, 1, -1), (-1, 0, -1),
    (0, -1, 1), (1, 0, 1), (0, 1, 1), (-1, 0, 1),
    (-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0),
], dtype=float)

QUAD8_NODES = np.array([
    (-1, -1), (1, -1), (1, 1), (-1, 1),
    (0, -1), (1, 0), (0, 1), (-1, 0),
], dtype=float)


def gauss_1d(order):
    """Gauss-Legendre points and weights on [-1, 1]."""
    return np.polynomial.legendre.leggauss(order)


def gauss_hex(order=3):
    """Tensor-product Gauss rule on the cube: points (q, 3), weights (q,)."""
    x, w = gauss_1d(order)
    points = np.array([(a, b, c) for c in x for b in x for a in x])
    weights = np.array([wa * wb * wc for wc in w for wb in w for wa in w])
    return points, weights


def gauss_quad(order=3):
    """Tensor-product Gauss rule on the square: points (q, 2), weights (q,)."""
    x, w = gauss_1d(order)
    points = np.array([(a, b) for b in x for a in x])
    weights = np.array([wa * wb for wb in w for wa in w])
    return points, weights


def hex20(points):
    """Shape functions N (q, 20) and their natural derivatives dN (q, 20, 3) at points (q, 3)."""
    points = np.atleast_2d(points)
    xi, eta, zeta = (points[:, i:i + 1] for i in range(3))
    a, b, c = HEX20_NODES[:, 0], HEX20_NODES[:, 1], HEX20_NODES[:, 2]
    N = np.empty((len(points), 20))
    dN = np.empty((len(points), 20, 3))

    corner = slice(0, 8)
    ac, bc, cc = a[corner], b[corner], c[corner]
    p, q, r = 1 + xi * ac, 1 + eta * bc, 1 + zeta * cc
    s = xi * ac + eta * bc + zeta * cc - 2
    N[:, corner] = p * q * r * s / 8
    dN[:, corner, 0] = ac * q * r * (s + p) / 8
    dN[:, corner, 1] = bc * p * r * (s + q) / 8
    dN[:, corner, 2] = cc * p * q * (s + r) / 8

    for node in range(8, 20):
        if a[node] == 0:
            u, du = 1 - xi[:, 0] ** 2, -2 * xi[:, 0]
            v, w = 1 + eta[:, 0] * b[node], 1 + zeta[:, 0] * c[node]
            N[:, node] = u * v * w / 4
            dN[:, node] = np.column_stack([du * v * w, u * b[node] * w, u * v * c[node]]) / 4
        elif b[node] == 0:
            u, du = 1 - eta[:, 0] ** 2, -2 * eta[:, 0]
            v, w = 1 + xi[:, 0] * a[node], 1 + zeta[:, 0] * c[node]
            N[:, node] = u * v * w / 4
            dN[:, node] = np.column_stack([a[node] * u * w, du * v * w, u * v * c[node]]) / 4
        else:
            u, du = 1 - zeta[:, 0] ** 2, -2 * zeta[:, 0]
            v, w = 1 + xi[:, 0] * a[node], 1 + eta[:, 0] * b[node]
            N[:, node] = u * v * w / 4
            dN[:, node] = np.column_stack([a[node] * u * w, b[node] * u * v, du * v * w]) / 4
    return N, dN


def quad8(points):
    """Shape functions N (q, 8) and natural derivatives dN (q, 8, 2) at points (q, 2)."""
    points = np.atleast_2d(points)
    xi, eta = points[:, 0:1], points[:, 1:2]
    a, b = QUAD8_NODES[:, 0], QUAD8_NODES[:, 1]
    N = np.empty((len(points), 8))
    dN = np.empty((len(points), 8, 2))
    ac, bc = a[:4], b[:4]
    p, q = 1 + xi * ac, 1 + eta * bc
    s = xi * ac + eta * bc - 1
    N[:, :4] = p * q * s / 4
    dN[:, :4, 0] = ac * q * (s + p) / 4
    dN[:, :4, 1] = bc * p * (s + q) / 4
    for node in range(4, 8):
        if a[node] == 0:
            u, du = 1 - xi[:, 0] ** 2, -2 * xi[:, 0]
            v = 1 + eta[:, 0] * b[node]
            N[:, node] = u * v / 2
            dN[:, node] = np.column_stack([du * v, u * b[node]]) / 2
        else:
            u, du = 1 - eta[:, 0] ** 2, -2 * eta[:, 0]
            v = 1 + xi[:, 0] * a[node]
            N[:, node] = u * v / 2
            dN[:, node] = np.column_stack([a[node] * u, du * v]) / 2
    return N, dN
