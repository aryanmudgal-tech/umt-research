"""UMT 3-D beam: a Galerkin finite element program for a beam of any cross-section, under
static or dynamic loads, in Unified Mechanics Theory, with the ferritic-steel material law of
the JMPS manuscript ("A mechanism-resolved thermodynamic fundamental equation for intrinsic
vibrational damping in ferritic steel") and the finite element formulation of the "UMT FE
Final Specification".

The beam is a body: its cross-section is meshed into quadrilaterals and carried along the
length into 20-node hexahedra (3 x 3 x 3 Gauss points). Physical displacement is the unknown;
the mass is the ordinary consistent mass (spec Eq. 15); every recoverable stress is weighted
by gk = 1 - Phi_k and none by gc = 1 - Phi_c (spec Eq. 7, manuscript Eq. 20); Phi_c and Phi_k
follow their own entropy histories (spec Eqs. 10-11). Dynamic analyses use the implicit
Newmark residual of spec Eqs. 23-25 with the endpoint strain rate.

The temperature field of spec Section 10 is a switch in the material table, off by default. Off,
the analysis is isothermal: the temperature is uniform and constant (it sets the relaxation times
and turns heat into entropy, Q/T), and the thermoelastic (Zener) loss of a bending beam is left
out. On, it asks for the specific heat, conductivity and thermal expansion and whether the outer
surfaces are insulated or convect to the air; the temperature is then solved with the
displacement in every step (Crank-Nicolson), every loss heats the steel, the thermal strain
cools it where it is stretched and warms it where it is squeezed, and the heat flow between the
two damps the vibration and adds its entropy to Phi_c.

The structural reaction of manuscript Section 6.8 (a progress variable with its own chemical energy
and an external reservoir) is a second switch. Vacancy reaction and diffusion (manuscript Eqs.
48-54) are not implemented.

Run it and it asks for the geometry of the beam, the material, its supports, the analysis and
its loads. The material parameters (about 40) come up in a numbered table: Enter keeps them, or
type the numbers of those to change; choose "one question each" to be asked every one in turn.
Solver and output settings (Newmark constants, tangent, tolerance, monitor point, results
folder, impulse convention) wait behind one "Change any of these?" question.

    python umt_beam.py                      # asks the questions (about 20 on the default path)
    python umt_beam.py --input inputs.json  # reruns a saved set of answers without asking
    python umt_beam.py --defaults           # takes every default (a quick demonstration)
    python umt_beam.py --input inputs.json --strict   # for results to quote: also halves the time step
                                            # and the mesh, and fails unless every check passes

Units are SI; a value may carry a prefixed unit (200 GPa, 150 mm, 84.1 kJ/mol, 20 kN).
Needs Python 3.9+, numpy and scipy; matplotlib for the plots (optional). Anaconda has all three:
run it from the Anaconda Prompt as above, press Run (F5) in Spyder, or type %run umt_beam.py in a
Jupyter cell; the questions come up in the console or below the cell.
"""

import argparse
import copy
import csv
import datetime
import hashlib
import json
import math
import re
import sys
import time as clock
from dataclasses import asdict, dataclass, field
from pathlib import Path

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla


# ==================================================================================================
# Shape functions and Gauss rules
# ==================================================================================================
# Shape functions and Gauss rules for the 20-node hexahedron and the 8-node quadrilateral.
#
# The hexahedron numbers its nodes as VTK's quadratic hexahedron (cell type 25) does:
# corners 0-3 on the face zeta = -1 counterclockwise, corners 4-7 above them on zeta = +1,
# then the edge midpoints 8-11 (edges 0-1, 1-2, 2-3, 3-0), 12-15 (edges 4-5, 5-6, 6-7, 7-4)
# and 16-19 (edges 0-4, 1-5, 2-6, 3-7). The quadrilateral numbers corners 0-3
# counterclockwise, then the midpoints of edges 0-1, 1-2, 2-3 and 3-0.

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


__version__ = "6.4"  # 18 December 2026
MANUSCRIPTS = {  # the two documents this version was compared with, equation by equation
    "Paper175-New.pdf (JMPS manuscript, 17 December 2026)": "811f5210ffff522d80b9f083bbec45c287148a0e70128ed2d7f67b4ac26ab8d3",
    "UMT_FE_Final_Specification.tex (4 December 2026)": "b869be1435ed7f38472d8a77f4a360def3172bd2c1d5f99699fbf3007a99b916",
}


NOT_IMPLEMENTED = (  # of the manuscript's mechanisms; printed with every result
    "vacancy reaction and vacancy diffusion (JMPS Eqs. 48-54): there is no vacancy concentration, no vacancy "
    "chemical potential and no vacancy transport",
    "line-resolved dislocation motion (Eqs. 30-31), the electromagnetic field (Eq. 39) and atomistic lattice "
    "scattering: only their reduced branches and viscosities (Eqs. 32-34, 40, 47), with the values entered",
    "latent heat or a transformation temperature of the structural reaction: its chemical energy (Eq. 55) does "
    "not depend on T, its rate on neither T nor the stress",
    "recovery, healing and reverse transformation: the structural reaction runs forward only, irreversibly, with "
    "G, H and L entered by the user, and its heat raises s_k, so g_k never rises and Phi_k never falls; a reverse "
    "process would need its own law, external work, state entropy and energy ledger, which are not derived here",
    "automatic choice of the global time step: the material takes its own substeps at every point, but the step of the "
    "equations of motion is the one entered; the strict mode repeats the run with half of it and reports the change",
    "losses outside the specimen: an attachment layer is elastic, and there is no friction in a fixture and no air",
)


def source_sha256():
    """The SHA-256 of this file, which says exactly which code made a result."""
    try:
        return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    except (NameError, OSError):  # pasted into a console
        return "unknown"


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


# ==================================================================================================
# Cross-sections
# ==================================================================================================
# Cross-sections of the beam, meshed into quadrilaterals in the (y, z) plane.
#
# y is vertical (up) and z is sideways. Every section is moved so that its centroid sits
# at y = z = 0, which is the beam axis. Three meshers cover any section:
#
# - a conforming grid for rectilinear outlines (rectangle, box, I, T, channel, angle, and
#   any custom polygon whose edges all run along y or z);
# - a structured polar mesh for the solid circle and the tube, with the midside nodes of
#   a quadratic mesh placed on the circles;
# - a Delaunay mesh split into quadrilaterals for every other polygon, with holes.

@dataclass(eq=False)
class Section:
    points: np.ndarray  # (n, 2) corner nodes, (y, z)
    quads: np.ndarray  # (m, 4) counterclockwise in (y, z)
    name: str = "section"
    outlines: list = field(default_factory=list)  # closed polygons for drawing, in the same frame
    circles: list = field(default_factory=list)  # radii whose edges are arcs about the centroid
    shift: tuple = (0.0, 0.0)  # what was subtracted from the entered coordinates

    def __post_init__(self):
        self.points = np.asarray(self.points, dtype=float)
        self.quads = np.asarray(self.quads, dtype=int)
        a = self.points[self.quads]
        signed = 0.5 * ((a[:, 2, 0] - a[:, 0, 0]) * (a[:, 3, 1] - a[:, 1, 1])
                        - (a[:, 3, 0] - a[:, 1, 0]) * (a[:, 2, 1] - a[:, 0, 1]))
        if np.any(np.abs(signed) < 1e-14 * max(np.abs(signed).max(), 1e-300)):
            raise ValueError("the section mesh has a cell of zero area")
        flip = signed < 0
        self.quads[flip] = self.quads[flip][:, ::-1]

    def quad8(self):
        """Corner and midside nodes (n8, 2) and the 8-node cells (m, 8) of the quadratic section."""
        edges = self.quads[:, [[0, 1], [1, 2], [2, 3], [3, 0]]].reshape(-1, 2)
        pairs, inverse = np.unique(np.sort(edges, axis=1), axis=0, return_inverse=True)
        middle = 0.5 * (self.points[pairs[:, 0]] + self.points[pairs[:, 1]])
        for radius in self.circles:
            ends = np.hypot(*self.points[pairs].transpose(2, 0, 1))  # (edges, 2)
            on = np.all(np.abs(ends - radius) < 1e-9 * radius, axis=1)
            reach = np.hypot(middle[on, 0], middle[on, 1])[:, None]
            middle[on] *= radius / reach
        n = len(self.points)
        conn = np.hstack([self.quads, n + np.ravel(inverse).reshape(-1, 4)])
        return np.vstack([self.points, middle]), conn

    def properties(self):
        """Area, and second moments about the centroidal axes, from the quadratic section mesh."""
        nodes, conn = self.quad8()
        xi, w = gauss_quad(4)
        N, dN = quad8(xi)
        xy = np.einsum("qn,enk->eqk", N, nodes[conn])
        J = np.einsum("qnd,enk->eqkd", dN, nodes[conn])
        dA = np.linalg.det(J) * w
        y, z = xy[..., 0], xy[..., 1]
        area = dA.sum()
        return {
            "area": area,
            "centroid": ((y * dA).sum() / area, (z * dA).sum() / area),
            "I_z": (y ** 2 * dA).sum(),  # bending in the x-y plane (about z)
            "I_y": (z ** 2 * dA).sum(),  # bending in the x-z plane (about y)
            "I_yz": (y * z * dA).sum(),
            "polar": ((y ** 2 + z ** 2) * dA).sum(),
            "depth": np.ptp(nodes[:, 0]),
            "width": np.ptp(nodes[:, 1]),
        }


# ------------------------------------------------------------------ geometry helpers

def polygon_area(vertices):
    v = np.asarray(vertices, dtype=float)
    return 0.5 * np.sum(v[:, 0] * np.roll(v[:, 1], -1) - np.roll(v[:, 0], -1) * v[:, 1])


def inside(points, polygon):
    """Even-odd test of points (n, 2) against a closed polygon (k, 2)."""
    p = np.asarray(points, dtype=float)
    v = np.asarray(polygon, dtype=float)
    a, b = v, np.roll(v, -1, axis=0)
    y, z = p[:, 0:1], p[:, 1:2]
    crosses = ((a[:, 1] > z) != (b[:, 1] > z))
    with np.errstate(divide="ignore", invalid="ignore"):
        at = a[:, 0] + (z - a[:, 1]) * (b[:, 0] - a[:, 0]) / (b[:, 1] - a[:, 1])
    return np.count_nonzero(crosses & (y < at), axis=1) % 2 == 1


def _in_region(points, outer, holes):
    keep = inside(points, outer)
    for hole in holes:
        keep &= ~inside(points, hole)
    return keep


def _distance_to_edges(points, polygons):
    best = np.full(len(points), np.inf)
    for poly in polygons:
        a = np.asarray(poly, dtype=float)
        b = np.roll(a, -1, axis=0)
        d = b - a
        length2 = np.maximum((d ** 2).sum(axis=1), 1e-300)
        t = np.clip(((points[:, None, :] - a[None]) * d[None]).sum(axis=2) / length2, 0, 1)
        nearest = a[None] + t[..., None] * d[None]
        best = np.minimum(best, np.sqrt(((points[:, None, :] - nearest) ** 2).sum(axis=2)).min(axis=1))
    return best


def _check_polygon(vertices, what):
    v = np.asarray(vertices, dtype=float)
    if v.ndim != 2 or v.shape[1] != 2 or len(v) < 3:
        raise ValueError(f"{what} needs at least three (y, z) vertices")
    if abs(polygon_area(v)) <= 0:
        raise ValueError(f"{what} encloses no area")
    for i in range(len(v)):
        for j in range(i + 2, len(v)):
            if i == 0 and j == len(v) - 1:
                continue
            if _segments_cross(v[i], v[(i + 1) % len(v)], v[j], v[(j + 1) % len(v)]):
                raise ValueError(f"{what} crosses itself (edges {i + 1} and {j + 1})")
    return v


def _segments_cross(p1, p2, q1, q2):
    def orient(a, b, c):
        return np.sign((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))
    return (orient(p1, p2, q1) * orient(p1, p2, q2) < 0) and (orient(q1, q2, p1) * orient(q1, q2, p2) < 0)


def _rectilinear(polygons):
    for poly in polygons:
        v = np.asarray(poly, dtype=float)
        d = np.roll(v, -1, axis=0) - v
        scale = np.abs(v).max() + 1e-300
        if not np.all((np.abs(d[:, 0]) < 1e-12 * scale) | (np.abs(d[:, 1]) < 1e-12 * scale)):
            return False
    return True


def _centred(points, quads, name, outlines, circles=()):
    """Move a section so its centroid is the origin."""
    raw = Section(points, quads, name, [np.asarray(o, float) for o in outlines], list(circles))
    cy, cz = raw.properties()["centroid"]
    if circles:  # round sections are already centred; keep their arcs about the origin
        cy = cz = 0.0
    shift = np.array([cy, cz])
    return Section(raw.points - shift, raw.quads, name, [o - shift for o in raw.outlines], list(circles),
                   (float(cy), float(cz)))


# ------------------------------------------------------------------ meshers

def grid_mesh(outer, holes=(), size=None, name="section"):
    """A conforming quadrilateral grid over a rectilinear outline with rectilinear holes. size is the
    largest cell, or a pair (along y, along z): a beam that bends in one plane needs fine cells
    through its depth and not across its width."""
    size_y, size_z = (size, size) if np.isscalar(size) else size
    outer = _check_polygon(outer, "the outline")
    holes = [_check_polygon(h, "a hole") for h in holes]
    if not _rectilinear([outer, *holes]):
        raise ValueError("grid_mesh needs edges that run along y or z")
    every = np.vstack([outer, *holes])

    def ticks(values, size):
        cuts = np.unique(np.round(values, 12))
        out = [cuts[0]]
        for a, b in zip(cuts[:-1], cuts[1:]):
            n = max(1, math.ceil((b - a) / size - 1e-9))
            out.extend(np.linspace(a, b, n + 1)[1:])
        return np.array(out)

    ys, zs = ticks(every[:, 0], size_y), ticks(every[:, 1], size_z)
    Y, Z = np.meshgrid(ys, zs, indexing="ij")
    points = np.column_stack([Y.ravel(), Z.ravel()])
    number = lambda i, j: i * len(zs) + j
    i, j = np.meshgrid(np.arange(len(ys) - 1), np.arange(len(zs) - 1), indexing="ij")
    cells = np.column_stack([a.ravel() for a in (number(i, j), number(i + 1, j),
                                                 number(i + 1, j + 1), number(i, j + 1))])
    centres = points[cells].mean(axis=1)
    cells = cells[_in_region(centres, outer, holes)]
    used, cells = np.unique(cells, return_inverse=True)
    return _centred(points[used], cells.reshape(-1, 4), name, [outer, *holes])


def polygon_mesh(outer, holes=(), size=None, name="custom polygon"):
    """Quadrilaterals over any simple polygon with holes: Delaunay triangles split in three."""
    from scipy.spatial import Delaunay

    outer = _check_polygon(outer, "the outline")
    holes = [_check_polygon(h, "a hole") for h in holes]
    region_area = abs(polygon_area(outer)) - sum(abs(polygon_area(h)) for h in holes)
    if region_area <= 0:
        raise ValueError("the holes take up the whole section")

    for refine in (1, 2, 4):
        spacing = size / refine
        boundary = []
        for poly in (outer, *holes):
            for a, b in zip(poly, np.roll(poly, -1, axis=0)):
                n = max(1, math.ceil(np.hypot(*(b - a)) / spacing - 1e-9))
                boundary.append(a + np.linspace(0, 1, n, endpoint=False)[:, None] * (b - a))
        boundary = np.vstack(boundary)
        lo, hi = outer.min(axis=0), outer.max(axis=0)
        rows = np.arange(lo[0], hi[0] + size, size * math.sqrt(3) / 2)
        lattice = np.vstack([np.column_stack([np.full_like(np.arange(lo[1], hi[1] + size, size), y),
                                              np.arange(lo[1], hi[1] + size, size) + (0.5 * size if k % 2 else 0)])
                             for k, y in enumerate(rows)])
        lattice = lattice[_in_region(lattice, outer, holes)]
        lattice = lattice[_distance_to_edges(lattice, [outer, *holes]) > 0.6 * size]
        points = np.vstack([boundary, lattice])
        triangles = Delaunay(points).simplices
        centres = points[triangles].mean(axis=1)
        triangles = triangles[_in_region(centres, outer, holes)]
        a = points[triangles]
        areas = 0.5 * np.abs((a[:, 1, 0] - a[:, 0, 0]) * (a[:, 2, 1] - a[:, 0, 1])
                             - (a[:, 2, 0] - a[:, 0, 0]) * (a[:, 1, 1] - a[:, 0, 1]))
        triangles = triangles[areas > 1e-12 * region_area]
        if abs(areas.sum() - region_area) < 1e-9 * region_area:
            break
    else:
        raise ValueError("could not mesh this polygon conformingly: make the element size "
                         "smaller than its thinnest wall")

    # split every triangle into three quadrilaterals at its centroid and edge midpoints
    edges = triangles[:, [[0, 1], [1, 2], [2, 0]]].reshape(-1, 2)
    pairs, inverse = np.unique(np.sort(edges, axis=1), axis=0, return_inverse=True)
    mids = 0.5 * (points[pairs[:, 0]] + points[pairs[:, 1]])
    n, ne = len(points), len(pairs)
    centres = points[triangles].mean(axis=1)
    m = n + np.ravel(inverse).reshape(-1, 3)  # midpoint of edge 0-1, 1-2, 2-0
    c = n + ne + np.arange(len(triangles))
    t = triangles
    quads = np.vstack([
        np.column_stack([t[:, 0], m[:, 0], c, m[:, 2]]),
        np.column_stack([t[:, 1], m[:, 1], c, m[:, 0]]),
        np.column_stack([t[:, 2], m[:, 2], c, m[:, 1]]),
    ])
    return _centred(np.vstack([points, mids, centres]), quads, name, [outer, *holes])


def custom(outer, holes=(), size=None, name="custom polygon"):
    """Any polygon with holes: a grid if every edge runs along y or z, otherwise triangles split in three."""
    polys = [np.asarray(outer, float), *[np.asarray(h, float) for h in holes]]
    if _rectilinear(polys):
        return grid_mesh(outer, holes, size, name)
    return polygon_mesh(outer, holes, size, name)


# ------------------------------------------------------------------ standard shapes

def _positive(**values):
    for key, value in values.items():
        if not value > 0:
            raise ValueError(f"{key} must be positive, got {value}")


def rectangle(width, depth, size):
    _positive(width=width, depth=depth, **({"size": size} if np.isscalar(size) else {"size along y": size[0], "size along z": size[1]}))
    h, b = depth / 2, width / 2
    return grid_mesh([(-h, -b), (h, -b), (h, b), (-h, b)], (), size, "rectangle")


def box(width, depth, flange_thickness, web_thickness, size):
    """Hollow rectangle: walls of thickness flange_thickness at top and bottom, web_thickness at the sides."""
    _positive(width=width, depth=depth, flange_thickness=flange_thickness, web_thickness=web_thickness, size=size)
    if 2 * flange_thickness >= depth or 2 * web_thickness >= width:
        raise ValueError("the walls of the box meet: make them thinner")
    h, b = depth / 2, width / 2
    hi, bi = h - flange_thickness, b - web_thickness
    return grid_mesh([(-h, -b), (h, -b), (h, b), (-h, b)], [[(-hi, -bi), (hi, -bi), (hi, bi), (-hi, bi)]],
                     size, "box")


def i_section(depth, flange_width, flange_thickness, web_thickness, size):
    _positive(depth=depth, flange_width=flange_width, flange_thickness=flange_thickness,
              web_thickness=web_thickness, size=size)
    if 2 * flange_thickness >= depth or web_thickness >= flange_width:
        raise ValueError("the flanges of the I-section meet, or its web is wider than its flanges")
    h, b, tf, tw = depth / 2, flange_width / 2, flange_thickness, web_thickness / 2
    outline = [(-h, -b), (-h, b), (-h + tf, b), (-h + tf, tw), (h - tf, tw), (h - tf, b), (h, b), (h, -b),
               (h - tf, -b), (h - tf, -tw), (-h + tf, -tw), (-h + tf, -b)]
    return grid_mesh(outline, (), size, "I-section")


def t_section(depth, flange_width, flange_thickness, web_thickness, size):
    """A T with its flange on top."""
    _positive(depth=depth, flange_width=flange_width, flange_thickness=flange_thickness,
              web_thickness=web_thickness, size=size)
    if flange_thickness >= depth or web_thickness >= flange_width:
        raise ValueError("the flange of the T is as deep as the section, or its web is wider than its flange")
    b, tw = flange_width / 2, web_thickness / 2
    outline = [(0, -tw), (0, tw), (depth - flange_thickness, tw), (depth - flange_thickness, b), (depth, b),
               (depth, -b), (depth - flange_thickness, -b), (depth - flange_thickness, -tw)]
    return grid_mesh(outline, (), size, "T-section")


def channel(depth, flange_width, flange_thickness, web_thickness, size):
    """A channel (C) with its web at the back (small z) and its flanges toward +z."""
    _positive(depth=depth, flange_width=flange_width, flange_thickness=flange_thickness,
              web_thickness=web_thickness, size=size)
    if 2 * flange_thickness >= depth or web_thickness >= flange_width:
        raise ValueError("the flanges of the channel meet, or its web is as wide as its flanges")
    d, b, tf, tw = depth, flange_width, flange_thickness, web_thickness
    outline = [(0, 0), (0, b), (tf, b), (tf, tw), (d - tf, tw), (d - tf, b), (d, b), (d, 0)]
    return grid_mesh(outline, (), size, "channel")


def angle(depth, width, thickness, size):
    """An equal or unequal angle (L): vertical leg of length depth, horizontal leg of length width."""
    _positive(depth=depth, width=width, thickness=thickness, size=size)
    if thickness >= min(depth, width):
        raise ValueError("the legs of the angle are thinner than its thickness")
    t = thickness
    outline = [(0, 0), (0, width), (t, width), (t, t), (depth, t), (depth, 0)]
    return grid_mesh(outline, (), size, "angle")


def circle(diameter, size):
    """A solid round bar: a square core and four curved blocks, with no singular cell at the centre."""
    _positive(diameter=diameter, size=size)
    radius = diameter / 2
    core = max(2, 2 * math.ceil(0.42 * radius / size))
    rings = max(1, math.ceil(0.58 * radius / size))
    half = 0.42 * radius
    ticks = np.linspace(-1.0, 1.0, core + 1)
    grid = np.array([(half * a, half * b) for b in ticks for a in ticks])
    cells = [((core + 1) * j + i, (core + 1) * j + i + 1, (core + 1) * (j + 1) + i + 1, (core + 1) * (j + 1) + i)
             for j in range(core) for i in range(core)]
    points = [grid]
    start = len(grid)
    across = np.sin(0.5 * np.pi * np.arange(rings + 1) / rings)
    for side in range(4):
        turn = side * math.pi / 2
        c, s = math.cos(turn), math.sin(turn)
        inner = np.column_stack([np.full(core + 1, half), half * ticks]) @ np.array([[c, s], [-s, c]])
        theta = ticks * math.pi / 4 + turn
        outer = radius * np.column_stack([np.cos(theta), np.sin(theta)])
        block = (inner[None] + across[:, None, None] * (outer - inner)[None]).reshape(-1, 2)
        points.append(block)
        cells += [(start + (core + 1) * j + i, start + (core + 1) * (j + 1) + i,
                   start + (core + 1) * (j + 1) + i + 1, start + (core + 1) * j + i + 1)
                  for j in range(rings) for i in range(core)]
        start += len(block)
    points = np.vstack(points)
    _, first, inverse = np.unique(np.round(points / radius, 9), axis=0, return_index=True, return_inverse=True)
    cells = np.ravel(inverse)[np.array(cells)]
    angles = np.linspace(0, 2 * math.pi, 129)[:-1]
    outline = radius * np.column_stack([np.cos(angles), np.sin(angles)])
    return _centred(points[first], cells, "circle", [outline], [radius])


def tube(diameter, thickness, size):
    """A circular hollow section: layers through the wall and a multiple of four sectors around it."""
    _positive(diameter=diameter, thickness=thickness, size=size)
    outer = diameter / 2
    inner = outer - thickness
    if not inner > 0:
        raise ValueError("the wall of the tube must be thinner than its radius")
    layers = max(1, math.ceil(thickness / size - 1e-9))
    sectors = 4 * max(2, math.ceil(math.pi * (outer + inner) / (4 * size)))
    radii = np.linspace(inner, outer, layers + 1)
    theta = 2 * math.pi * np.arange(sectors) / sectors
    points = np.column_stack([np.outer(radii, np.cos(theta)).ravel(), np.outer(radii, np.sin(theta)).ravel()])
    number = lambda i, j: i * sectors + j % sectors
    cells = np.array([(number(i, j), number(i + 1, j), number(i + 1, j + 1), number(i, j + 1))
                      for i in range(layers) for j in range(sectors)])
    angles = np.linspace(0, 2 * math.pi, 129)[:-1]
    ring = np.column_stack([np.cos(angles), np.sin(angles)])
    return _centred(points, cells, "tube", [outer * ring, inner * ring], list(radii))


SHAPES = {
    "rectangle": (rectangle, ["width", "depth"]),
    "box": (box, ["width", "depth", "flange_thickness", "web_thickness"]),
    "circle": (circle, ["diameter"]),
    "tube": (tube, ["diameter", "thickness"]),
    "I": (i_section, ["depth", "flange_width", "flange_thickness", "web_thickness"]),
    "T": (t_section, ["depth", "flange_width", "flange_thickness", "web_thickness"]),
    "channel": (channel, ["depth", "flange_width", "flange_thickness", "web_thickness"]),
    "angle": (angle, ["depth", "width", "thickness"]),
}


def build_section(spec):
    """A section from its description: {"type": ..., the dimensions..., "element_size": ...}. A
    rectangle's element size may be a pair [along the depth, along the width]."""
    kind = spec["type"]
    size = spec["element_size"]
    if np.isscalar(size):
        size = float(size)
    elif kind == "rectangle" and len(size) == 2:
        size = tuple(float(v) for v in size)
    else:
        raise ValueError("an element size is one number; only a rectangle takes a pair, [along the depth, along the width]")
    if kind == "custom":
        return custom(spec["outline"], spec.get("holes", []), size)
    if kind not in SHAPES:
        raise ValueError(f"unknown section type {kind!r}")
    make, names = SHAPES[kind]
    return make(*[float(spec[n]) for n in names], size)


# ==================================================================================================
# The ferritic-steel material point
# ==================================================================================================
# The ferritic-steel material point of the JMPS manuscript, at every Gauss point at once.
#
# Equation numbers are the manuscript's (Sections 4, 5 and 8). Strains enter in engineering
# order (exx, eyy, ezz, gyz, gxz, gxy) and stresses leave paired with them; inside, both are
# Mandel vectors, so that the dot product of two of them is the tensor contraction.
#
# One step from the committed state at t_n to t_n + dt, at fixed temperature:
#
# - relaxation branches (Snoek C and N, reduced dislocation drag, ...): exact update along a
#   linear strain path, Eq. (59), with tau = tau_ref exp[(H/R)(1/T - 1/T_ref)], Eq. (27) as revised
#   (no gk factor: no microscopic law makes an atomic relaxation time scale with the stiffness);
# - bounded pinning branches (magnetic walls, dislocation breakaway): the constrained
#   incremental minimisation of Eq. (60), with r = r0 gk^q;
# - microplasticity: the homogenised radial return of Eqs. (35)-(37), with the active fraction
#   f(Phi_k) of Eq. (16) held at its step-start value;
# - the stiffness index from the closed-form frozen-source substep, Eq. (63), and the impulse
#   index from Eqs. (10)/(57); gk multiplies every recoverable stress, gc none, Eq. (20);
# - lattice and eddy viscosities, Eqs. (40) and (47), with the strain rate the caller supplies;
# - the stiffness-release energy of Eq. (62), counted once in the physical ledger.

R_GAS = 8.314462618  # J/(mol K)
ROOT2 = math.sqrt(2.0)
_SHEAR = np.array([1.0, 1.0, 1.0, 1 / ROOT2, 1 / ROOT2, 1 / ROOT2])
_ONES = np.array([1.0, 1.0, 1.0, 0.0, 0.0, 0.0])


def mandel_strain(eng):
    """Engineering strain (..., 6) to the Mandel vector."""
    return eng * _SHEAR


def voigt_stress(mandel):
    """Mandel stress (..., 6) to the stress paired with engineering strain."""
    return mandel * _SHEAR


def deviator(m):
    return m - (m[..., :3].sum(axis=-1, keepdims=True) / 3.0) * _ONES


def _norm(v):
    return np.sqrt(np.einsum("...i,...i->...", v, v))


@dataclass
class Relaxation:
    """One-time-scale relaxation branch, Eqs. (27)-(28) and (32). Revised Eq. (27):
    tau_j(T) = tau_ref exp[(H_j/R)(1/T - 1/T_ref)], with no factor gk^q_j; gk stays in the stored
    energy and the entropy production."""
    name: str
    strength: float  # mu_j, Pa (shear modulus units)
    tau_ref: float  # s, at T_ref
    enthalpy: float = 0.0  # H_j, J/mol


@dataclass
class Pinning:
    """Bounded rate-independent pinning branch, Eqs. (33)-(34) and (38)."""
    name: str
    strength: float  # G_l, Pa
    threshold: float  # r_l0, Pa
    saturation: float  # Z_l, strain
    exponent: float = 0.0  # q_l in r = r0 gk^q


@dataclass
class Microplastic:
    """Homogenised localized microplasticity, Eqs. (16)-(18), (21) and (35)-(37)."""
    enabled: bool = True
    yield_stress: float = 155e6  # sigma_y^mu, Pa
    hardening: float = 1.0e9  # H, Pa
    f_max: float = 0.10
    seed: float = 0.20  # a0
    activation: str = "seeded"  # "seeded": f = f_max[a0 + (1 - a0) Phi_k]; "fixed": f = f_max a0


@dataclass
class Thermal:
    """The temperature field of spec Section 10; off, the analysis is isothermal at the temperature T.
    The values are typical of carbon steel near room temperature: the manuscript prints none."""
    enabled: bool = False
    specific_heat: float = 470.0  # c at fixed strain, J/(kg K): rho0 c is the fixed-strain heat capacity
    conductivity: float = 50.0  # k_h, W/(m K)
    expansion: float = 12e-6  # alpha_T, 1/K: thermal strain alpha_T (T - T0) I, manuscript Eq. (14)


@dataclass
class Reaction:
    """The structural reaction of manuscript Section 6.8: a progress variable chi from 0 to 1 with the
    stored chemical energy psi_r = H chi^2 / 2, driven by an external driving force G. The affinity
    is A = G - H chi, the kinetics chi' = L <A>+, forward only, Eq. (55). The reservoir supplies
    G chi'; H chi chi' of it is stored and the rest, A chi', is dissipated. The quadratic energy and
    the constant L are the manuscript's simplified model, and the values here are illustrative,
    not data for A36. psi_r does not depend on the temperature: no latent heat is represented.
    Forward only and irreversible: its heat raises s_k (Eq. 57), so g_k can only fall. It is not a
    model of recovery, healing or a reverse transformation, and an exothermic reaction is not healing."""
    enabled: bool = False
    driving_force: float = 1e5  # G, J/m^3
    curvature: float = 1e5  # H, J/m^3
    mobility: float = 1e-5  # L, m^3/(J s)
    progress0: float = 0.0  # chi at the start

    def step(self, chi, dt):
        """(chi after dt, heat Q_r, work of the reservoir), J/m^3, Eq. (56) in a form that also holds
        for H = 0, stopped at chi = 1."""
        x = self.mobility * self.curvature * dt
        share = -math.expm1(-x) / x if x > 0 else 1.0
        affinity = np.maximum(self.driving_force - self.curvature * chi, 0.0)
        after = np.minimum(chi + affinity * self.mobility * dt * share, 1.0)
        change = after - chi
        return after, change * (self.driving_force - 0.5 * self.curvature * (chi + after)), self.driving_force * change

    def stored(self, chi):
        return 0.5 * self.curvature * chi ** 2


@dataclass
class SteelParameters:
    E0: float = 200e9
    nu: float = 0.30
    rho0: float = 7800.0
    temperature: float = 298.0  # K, uniform and constant
    T_ref: float = 298.0  # K, reference of the relaxation times
    molar_mass: float = 0.05585  # M_s, kg/mol
    relaxation: list = field(default_factory=list)
    pinning: list = field(default_factory=list)
    micro: Microplastic = field(default_factory=Microplastic)
    eta_lattice: float = 0.0  # Pa s, Eq. (47)
    eta_eddy: float = 0.0  # Pa s, Eq. (40)
    reaction_power: float = 0.0  # D_chi, W/m^3, prescribed: a source from outside with no state behind it
    reaction: Reaction = field(default_factory=Reaction)
    thermal: Thermal = field(default_factory=Thermal)
    phi_c0: float = 0.0  # initial impulse index
    phi_k0: float = 0.0  # initial stiffness index
    # the macroscopic yield stress of the steel, Pa: the law describes microplasticity and anelasticity
    # in a body that stays below it (ASTM A36: at least 250 MPa). It changes no result; the summary
    # reports where the von Mises stress has passed it.
    macro_yield: float = 250e6

    @property
    def K0(self):
        return self.E0 / (3 * (1 - 2 * self.nu))

    @property
    def mu0(self):
        return self.E0 / (2 * (1 + self.nu))

    @property
    def mu_b(self):
        """Eq. (15): the shear modulus left after the branch strengths."""
        return self.mu0 - sum(b.strength for b in self.relaxation) - sum(b.strength for b in self.pinning)

    @property
    def alpha(self):
        return self.molar_mass / R_GAS

    @property
    def eshelby(self):
        """b of Eq. (17)."""
        return 6 * (self.K0 + 2 * self.mu0) / (5 * (3 * self.K0 + 4 * self.mu0))

    def h_acc(self, f):
        return 2 * self.mu0 * (1 - self.eshelby) * (1 - f)

    def active_fraction(self, phi_k):
        m = self.micro
        if m.activation == "fixed":
            return m.f_max * m.seed + 0 * phi_k
        return m.f_max * (m.seed + (1 - m.seed) * phi_k)

    def relaxation_times(self, gk, temperature=None):
        """tau_j (P, branches) at the temperature, revised Eq. (27): the uniform T, or a value at
        each point (P,) when the temperature field is solved. gk (P,) only sets the shape: the
        relaxation times do not depend on the stiffness integrity."""
        if not self.relaxation:
            return np.zeros((len(gk), 0))
        ref = np.array([b.tau_ref for b in self.relaxation])
        H = np.array([b.enthalpy for b in self.relaxation])
        T = np.broadcast_to(np.asarray(self.temperature if temperature is None else temperature, float), gk.shape)
        arrhenius = np.exp(H / R_GAS * (1 / T[:, None] - 1 / self.T_ref))
        return ref * arrhenius

    def validate(self):
        problems = []
        if not self.E0 > 0:
            problems.append("Young's modulus must be positive")
        if not -1 < self.nu < 0.5:
            problems.append("Poisson's ratio must lie between -1 and 0.5")
        for name in ("rho0", "temperature", "T_ref", "molar_mass", "macro_yield"):
            if not getattr(self, name) > 0:
                problems.append(f"{name} must be positive")
        for name in ("eta_lattice", "eta_eddy", "reaction_power"):
            if getattr(self, name) < 0:
                problems.append(f"{name} cannot be negative")
        for name in ("phi_c0", "phi_k0"):
            if not 0 <= getattr(self, name) < 1:
                problems.append(f"{name} must be at least 0 and below 1")
        for b in self.relaxation:
            if not (b.strength > 0 and b.tau_ref > 0):
                problems.append(f"relaxation branch {b.name}: strength and relaxation time must be positive")
        for b in self.pinning:
            if not (b.strength > 0 and b.threshold >= 0 and b.saturation > 0):
                problems.append(f"pinning branch {b.name}: strength and saturation must be positive, "
                                "the threshold not negative")
        r = self.reaction
        if r.enabled and not (r.curvature >= 0 and r.mobility >= 0 and 0 <= r.progress0 <= 1):
            problems.append("structural reaction: the curvature H and the mobility L cannot be negative, and the "
                            "initial progress lies between 0 and 1")
        th = self.thermal
        if th.enabled and not (th.specific_heat > 0 and th.conductivity >= 0 and th.expansion >= 0):
            problems.append("temperature field: the specific heat must be positive, the conductivity and the "
                            "thermal expansion not negative")
        if self.E0 > 0 and -1 < self.nu < 0.5 and not self.mu_b > 0:
            problems.append(f"the branch strengths add up to more than the shear modulus mu0 = {self.mu0:.4g} Pa "
                            "(Eq. 15 needs mu_b > 0)")
        m = self.micro
        if m.enabled:
            if not (m.yield_stress > 0 and m.hardening >= 0):
                problems.append("microplasticity: the microscopic yield stress must be positive, "
                                "the hardening not negative")
            if not (0 < m.f_max < 1 and 0 < m.seed <= 1):
                problems.append("microplasticity: need 0 < f_max < 1 and 0 < a0 <= 1")
            if m.activation not in ("seeded", "fixed"):
                problems.append("microplasticity: activation must be 'seeded' or 'fixed'")
            if not problems and self.mu_b > 0:
                left = (self.h_acc(m.f_max) + m.hardening) / m.f_max
                right = 2 * self.mu0 ** 2 / self.mu_b
                if not left > right:
                    problems.append(f"Eq. (22) fails: (H_acc(f_max) + H)/f_max = {left:.4g} Pa must exceed "
                                    f"2 mu0^2/mu_b = {right:.4g} Pa")
        if problems:
            raise ValueError("; ".join(problems))
        return self


def benchmark_parameters():
    """The illustrative benchmark of the manuscript's Table 3 (not a fitted A36 card)."""
    return SteelParameters(
        relaxation=[
            Relaxation("Snoek C", 12e6, 2.2, 84100.0),
            Relaxation("Snoek N", 12e6, 0.107, 76600.0),
            Relaxation("cyclic relaxation", 0.10e9, 0.12, 0.0),
        ],
        pinning=[
            Pinning("magnetic walls", 1.4e9, 2000.0, 2.0e-5),
            Pinning("dislocation breakaway", 0.6e9, 4500.0, 4.0e-5),
        ],
        micro=Microplastic(True, 155e6, 1.0e9, 0.10, 0.20, "seeded"),
    )


LOSSES = ("relaxation", "pinning", "microplastic", "lattice", "eddy", "release")
RATIOS = ("yield_ratio", "pinning_ratio")  # the largest over a step's substeps


def source_names(p):
    """The physical sources of Eq. (8), each kept apart, in the order of update's "sources": the
    relaxation branches, the pinning branches, then the rest. Every one enters the physical ledger
    of Eq. (57) once; DRIVES says which of the two histories it also drives."""
    return ([b.name for b in p.relaxation] + [b.name for b in p.pinning]
            + ["microplastic", "lattice viscosity", "eddy viscosity", "stiffness release", "structural reaction"])


def source_drives(p):
    """Per source, whether it drives s_c and whether it drives s_k, Eq. (57)."""
    n = len(p.relaxation) + len(p.pinning)
    return (np.array([1.0] * n + [1, 1, 1, 0, 0]), np.array([0.0] * n + [1, 0, 0, 0, 1]))


class StrainPath:
    """The strain through one step at every point, for the material's substeps.

    The strain runs along the chord from eps0 to eps1, the endpoint data of JMPS Section 8.1. The
    rate is the backward rate of a static step, zero when still, or in a dynamic step the line
    between the Newmark end rates rate0 and rate1. The chord is also what the equilibrium sees: the
    work a step gives the material is the mean end stress times eps1 - eps0. (The cubic through the
    end strains with the end rates would follow a reversal inside the step. But a mode the step does
    not resolve flips its velocity every step with hardly any strain between, and the cubic then
    makes excursions, and heat, that no work in the equilibrium equations pays for.) A reversal of
    the strain inside a step is therefore resolved by the time step, not by the substeps.

    With the temperature field, the thermal strain alpha_T u(s) I, u linear in time, is taken off
    and T(s) = T0 + u(s) is returned."""

    def __init__(self, eps0, eps1, dt, rate0=None, rate1=None, u0=None, u1=None, alpha=0.0, T0=0.0, still=False):
        self.eps0, self.eps1, self.dt = eps0, eps1, dt
        self.rate0, self.rate1, self.still = rate0, rate1, still
        self.u0, self.u1, self.alpha, self.T0 = u0, u1, alpha, T0
        self.rate_path = "constant" if rate1 is None else "linear"

    def temperature(self, s, idx=slice(None)):
        """The temperature at s in [0, 1] (P,), or None when the analysis is isothermal."""
        if self.u0 is None:
            return None
        return self.T0 + self.u0[idx] + s * (self.u1[idx] - self.u0[idx])

    def at(self, s, idx=slice(None)):
        """(mechanical strain, engineering strain rate, temperature or None) at s in [0, 1]."""
        p0, p1 = self.eps0[idx], self.eps1[idx]
        eps = p0 + s * (p1 - p0)
        if self.rate1 is not None:
            rate = self.rate0[idx] + s * (self.rate1[idx] - self.rate0[idx])
        else:
            rate = np.zeros_like(p0) if self.still else (p1 - p0) / self.dt
        if self.u0 is None:
            return eps, rate, None
        u = self.u0[idx] + s * (self.u1[idx] - self.u0[idx])
        eps = eps.copy()
        eps[:, :3] -= (self.alpha * u)[:, None]
        return eps, rate, self.T0 + u


class SteelPoint:
    """The material law at P points: state arrays, the step update and its tangent."""

    def __init__(self, params):
        self.p = params.validate()

    def initial_state(self, count):
        p = self.p
        gc, gk = 1 - p.phi_c0, 1 - p.phi_k0
        return {
            "xi": np.zeros((count, len(p.relaxation), 6)),
            "zeta": np.zeros((count, len(p.pinning), 6)),
            "pbar": np.zeros((count, 6)),
            "rate": np.zeros((count, 6)),  # committed deviatoric strain rate (Mandel)
            "gc": np.full(count, gc),
            "gk": np.full(count, gk),
            "sc": np.full(count, -math.log(gc) / p.alpha),
            "sk": np.full(count, -math.log(gk) / p.alpha),
            "sphys": np.zeros(count),
            "chi": np.full(count, p.reaction.progress0 if p.reaction.enabled else 0.0),  # reaction progress
        }

    # ------------------------------------------------------------------ pieces of the update

    def _free_energy(self, eps_m, xi, zeta, pbar, f):
        """Psi_0 of Eq. (19), J/m^3."""
        p = self.p
        theta = eps_m[:, :3].sum(axis=1)
        e = deviator(eps_m)
        psi = 0.5 * p.K0 * theta ** 2 + p.mu_b * _norm(e) ** 2
        if p.micro.enabled:
            psi += -2 * p.mu0 * np.einsum("pi,pi->p", e, pbar)
            psi += (p.h_acc(f) + p.micro.hardening) / (2 * f) * _norm(pbar) ** 2
        for j, b in enumerate(p.relaxation):
            psi += b.strength * _norm(e - xi[:, j]) ** 2
        for l, b in enumerate(p.pinning):
            psi += b.strength * _norm(e - zeta[:, l]) ** 2
        return psi

    def _rest_stress(self, eps_m, zeta, pbar):
        """The part of s0 (Eq. 20) whose work is taken by the trapezoid rule (P, 6), Mandel: the
        elastic, pinning and microplastic terms (the relaxation and viscous work are exact)."""
        p = self.p
        e = deviator(eps_m)
        s = p.K0 * eps_m[:, :3].sum(axis=1)[:, None] * _ONES + 2 * p.mu_b * e
        if p.micro.enabled:
            s = s - 2 * p.mu0 * pbar
        for l, b in enumerate(p.pinning):
            s = s + 2 * b.strength * (e - zeta[:, l])
        return s

    def _pinning(self, e1, zeta_n, G, r, Z):
        """argmin over |z| <= Z of G|e1 - z|^2 + r|z - zeta_n|, Eq. (60), at every point."""
        t = np.broadcast_to(r / (2 * G), (len(e1),))
        z = _candidate(e1, zeta_n, t)
        over = np.flatnonzero(_norm(z) > Z * (1 + 1e-12))
        if len(over):
            z[over] = _on_the_ball(e1[over], zeta_n[over], t[over], Z)
        return z

    # ------------------------------------------------------------------ the step

    def update(self, state, eps_n, eps1, rate1, dt, rate_path="constant", temperature=None):
        """Advance every point from the committed state over one substep dt, with the frozen
        coefficients of JMPS Section 8.2 (gk, the relaxation times and the pinning thresholds of
        the substep's start; the strain linear in time between eps_n and eps1).

        eps_n, eps1: engineering strain at the two ends (P, 6); rate1: the engineering strain
        rate the viscous branches use at the end (P, 6); rate_path: how the strain rate runs
        through the substep, for the viscous heat: "constant" (rate1 throughout, as in a static
        step's backward rate) or "linear" (from the committed rate to rate1, as within a Newmark
        step). temperature: the temperature at each point (P,) at the middle of the substep, T_mid of
        Eqs. (57) and (63), when the temperature field is
        solved (eps_n and eps1 are then mechanical strains, the thermal strain taken off); None
        uses the uniform T.
        Returns (stress paired with engineering strain (P, 6), new state, per-point energies in
        J/m^3 over the substep, end stored energy gk Psi_0 (P,)). Besides the losses, the energies
        hold "work", the work done along the substep (exact for the elastic, relaxation and
        viscous parts, the trapezoid of the endpoint stresses for the pinning and microplastic
        parts), and "defect", the work defect of JMPS Eq. (64), work - Delta(gk Psi_0) - losses:
        zero to rounding where every branch is integrated exactly, and the measure of the rest.
        "yield_ratio" (with microplasticity) is the end |X| / (sqrt(2/3) sigma_y) with the end's own
        active fraction, and "pinning_ratio" the largest end |2 G (e - zeta)| / r(gk) of a sliding
        pinning branch inside its ball: each at most 1, but for the lag of the coefficients frozen
        at the substep's start, which refinement removes.
        """
        p = self.p
        if not dt > 0:
            raise ValueError("the time step must be positive")
        P = len(eps1)
        en_m, e1_m = mandel_strain(eps_n), mandel_strain(eps1)
        en, e1 = deviator(en_m), deviator(e1_m)
        gk_n, gc_n = state["gk"], state["gc"]
        phi_k_n = 1 - gk_n
        T = np.broadcast_to(np.asarray(p.temperature if temperature is None else temperature, float), (P,))
        rhoT = p.rho0 * T
        losses = {name: np.zeros(P) for name in LOSSES}
        f_n = p.active_fraction(phi_k_n) if p.micro.enabled else np.ones(P)
        stored_n = gk_n * self._free_energy(en_m, state["xi"], state["zeta"], state["pbar"], f_n)
        rest_n = gk_n[:, None] * self._rest_stress(en_m, state["zeta"], state["pbar"])
        work_relaxation = np.zeros(P)
        branches = []  # each branch's own heat (P,), Eqs. (28), (32) and (38)

        # relaxation branches: exact along e(t) = en + t v, Eq. (59). The imbalance r = e - xi
        # follows r(s) = A (1 - exp(-s/tau)) + c exp(-s/tau), A = tau v, c = r(0); written this way
        # no term cancels another, so a very slow branch (dt/tau -> 0) keeps its small heat
        xi1 = state["xi"].copy()
        if p.relaxation:
            tau = p.relaxation_times(gk_n, T)  # (P, nr)
            mu = np.array([b.strength for b in p.relaxation])
            v = (e1 - en) / dt
            A = tau[..., None] * v[:, None, :]
            c = en[:, None, :] - state["xi"]
            x = dt / tau
            one_minus_E = -np.expm1(-x)
            r1 = A * one_minus_E[..., None] + c * (1 - one_minus_E)[..., None]
            xi1 = e1[:, None, :] - r1
            integral = (np.einsum("pji,pji->pj", A, A) * tau * _ramp_integral(x)  # int (1 - e)^2
                        + np.einsum("pji,pji->pj", A, c) * tau * one_minus_E ** 2  # 2 int (1 - e) e
                        - np.einsum("pji,pji->pj", c, c) * 0.5 * tau * np.expm1(-2 * x))  # int e^2
            heat = 2 * gk_n[:, None] * mu / tau * np.maximum(integral, 0)
            branches += list(heat.T)
            losses["relaxation"] = heat.sum(axis=1)
            # the branch's work, 2 gk mu v . int r dt, int r dt = tau [A (x - (1 - E)) + c (1 - E)]
            r_integral = tau[..., None] * (A * _ramp_first(x)[..., None] + c * one_minus_E[..., None])
            work_relaxation = (2 * gk_n[:, None] * mu * np.einsum("pi,pji->pj", v, r_integral)).sum(axis=1)

        # bounded pinning branches, Eq. (60)
        zeta1 = state["zeta"].copy()
        for l, b in enumerate(p.pinning):
            r = b.threshold * gk_n ** b.exponent
            zeta1[:, l] = self._pinning(e1, state["zeta"][:, l], b.strength, r, b.saturation)
            branches.append(gk_n * r * _norm(zeta1[:, l] - state["zeta"][:, l]))
            losses["pinning"] += branches[-1]

        # structural reaction, Eqs. (55)-(56), and a prescribed power: the heat Q_chi and the work of
        # the external reservoir, which is that heat plus the chemical energy stored
        chi1, q_chi = state["chi"], np.full(P, p.reaction_power * dt)
        losses["chemical_work"] = q_chi
        if p.reaction.enabled:
            chi1, q_r, work_r = p.reaction.step(state["chi"], dt)
            losses["chemical_work"] = q_chi + work_r
            q_chi = q_chi + q_r
        losses["reaction"] = q_chi

        # stiffness index from the frozen-source substep, Eq. (63), for a microplastic heat q (P,)
        bchi = p.alpha * q_chi / rhoT
        h = np.where(bchi > 0, -np.expm1(-bchi) / np.where(bchi > 0, bchi, 1.0), 1.0)

        def stiffness_index(q):
            a = p.alpha * q / rhoT
            return gk_n * np.exp(-bchi) / (1 + a * gk_n * h), np.log1p(a * gk_n * h)

        # microplasticity: radial return, Eqs. (35)-(37), with f_n = f(Phi_k,n) held through the
        # return (Section 8.2). f then follows Phi_k at the end of the substep: a first-order lag,
        # controlled by refining the substeps
        pbar1 = state["pbar"].copy()
        q_mu0 = np.zeros(P)
        if p.micro.enabled:
            m = p.micro
            ry = math.sqrt(2 / 3) * m.yield_stress
            stiff = p.h_acc(f_n) + m.hardening
            X = 2 * p.mu0 * e1 - (stiff / f_n)[:, None] * state["pbar"]
            nX = _norm(X)
            dgamma = f_n / stiff * np.maximum(nX - ry, 0.0)
            q_mu0 = ry * dgamma
            flowing = dgamma > 0
            pbar1[flowing] += (dgamma[flowing] / nX[flowing])[:, None] * X[flowing]
        gk1, log_term = stiffness_index(q_mu0)
        dsk = (bchi + log_term) / p.alpha
        losses["microplastic"] = rhoT / p.alpha * log_term

        # viscous branches with the supplied rate, Eqs. (40) and (47). Their heat is the positive
        # power 2 gk eta |e'|^2 integrated along the step's declared rate path; a rate that reverses
        # within a step still heats, although the integrator's work, mean stress times strain
        # increment, is then zero. The difference is returned on its own, for the energy balance
        # gk runs linearly from gk_n to gk1 through the substep, the rate along its path
        d1 = deviator(mandel_strain(rate1))
        g0, g1 = gk_n, gk1 - gk_n
        if rate_path == "linear":
            a, b = state["rate"], d1 - state["rate"]
            aa, ab, bb = _norm(a) ** 2, np.einsum("pi,pi->p", a, b), _norm(b) ** 2
            path = g0 * (aa + ab + bb / 3) + g1 * (aa / 2 + 2 * ab / 3 + bb / 4)
        elif rate_path == "constant":
            path = (g0 + 0.5 * g1) * _norm(d1) ** 2
        else:
            raise ValueError(f"unknown rate path {rate_path!r}")
        losses["lattice"] = 2 * p.eta_lattice * dt * path
        losses["eddy"] = 2 * p.eta_eddy * dt * path

        # impulse index, Eqs. (10) and (57): vibration losses and shared microplastic friction
        q_o = losses["relaxation"] + losses["pinning"] + losses["lattice"] + losses["eddy"]
        dsc = (q_o + losses["microplastic"]) / rhoT
        gc1 = gc_n * np.exp(-p.alpha * dsc)

        # stress, Eq. (20), with every recoverable branch weighted by the new gk
        theta = e1_m[:, :3].sum(axis=1)
        s0 = p.K0 * theta[:, None] * _ONES + 2 * p.mu_b * e1
        if p.micro.enabled:
            s0 -= 2 * p.mu0 * pbar1
        for j, b in enumerate(p.relaxation):
            s0 += 2 * b.strength * (e1 - xi1[:, j])
        for l, b in enumerate(p.pinning):
            s0 += 2 * b.strength * (e1 - zeta1[:, l])
        sigma = gk1[:, None] * s0 + (2 * gk1 * (p.eta_lattice + p.eta_eddy))[:, None] * d1

        # stiffness-release energy at the midpoint state, Eq. (62)
        f_1 = p.active_fraction(1 - gk1) if p.micro.enabled else np.ones(P)
        if np.any(gk1 != gk_n):  # with no change of gk nothing is released
            mid = (0.5 * (en_m + e1_m), 0.5 * (state["xi"] + xi1), 0.5 * (state["zeta"] + zeta1),
                   0.5 * (state["pbar"] + pbar1))
            losses["release"] = np.maximum(gk_n * self._free_energy(*mid, f_n)
                                           - gk1 * self._free_energy(*mid, f_1), 0)

        stored = gk1 * self._free_energy(e1_m, xi1, zeta1, pbar1, f_1)
        if p.micro.enabled:  # |X| / (sqrt(2/3) sigma_y) with the end fraction f_n+1: above 1 only by the lag of f
            X1 = 2 * p.mu0 * e1 - ((p.h_acc(f_1) + p.micro.hardening) / f_1)[:, None] * pbar1
            losses["yield_ratio"] = _norm(X1) / (math.sqrt(2 / 3) * p.micro.yield_stress)
        if p.pinning:  # end check of Eq. (60) with the end threshold r(gk1), inside the ball
            ratio = np.zeros(P)
            for l, b in enumerate(p.pinning):
                r1 = b.threshold * gk1 ** b.exponent
                inside = _norm(zeta1[:, l]) < b.saturation * (1 - 1e-9)
                drive = 2 * b.strength * _norm(e1 - zeta1[:, l])
                ratio = np.maximum(ratio, np.where(inside & (r1 > 0), drive / np.where(r1 > 0, r1, 1.0), 0.0))
            losses["pinning_ratio"] = ratio
        # work along the substep and its defect, JMPS Eq. (64)
        rest_1 = gk1[:, None] * self._rest_stress(e1_m, zeta1, pbar1)
        losses["work"] = (0.5 * np.einsum("pi,pi->p", rest_n + rest_1, e1_m - en_m) + work_relaxation
                          + losses["lattice"] + losses["eddy"])
        losses["defect"] = losses["work"] - (stored - stored_n) - sum(losses[k] for k in LOSSES)
        dsphys = (q_o + losses["microplastic"] + q_chi + losses["release"]) / rhoT
        losses["sources"] = np.column_stack(branches + [losses["microplastic"], losses["lattice"], losses["eddy"],
                                                        losses["release"], q_chi])  # (P, sources), J/m^3
        losses["source_entropy"] = losses["sources"] / T[:, None]  # J/(m^3 K), at T_mid of the substep
        losses["slip"] = _norm(pbar1 - state["pbar"])  # |dp|, the microplastic strain walked
        new = {
            "xi": xi1, "zeta": zeta1, "pbar": pbar1, "rate": d1, "chi": chi1,
            "gc": gc1, "gk": gk1,
            "sc": state["sc"] + dsc,  # J/(kg K)
            "sk": state["sk"] + dsk,
            "sphys": state["sphys"] + dsphys,
        }
        return voigt_stress(sigma), new, losses, stored

    def integrate(self, state, path, dt, substeps):
        """Advance every point over a step along path (a StrainPath) in substeps (P,) uniform
        substeps each, JMPS Section 8.4: every substep is one update along the chord of the path
        between its ends, at the temperature of its middle (T_mid of Eqs. 57 and 63). Returns
        update's four results, with every energy summed over the substeps, "defect_abs" the sum of
        the absolute substep defects of Eq. (64), "travel" the length of the deviatoric strain path
        walked, and the admissibility ratios the largest over the substeps."""
        substeps = np.asarray(substeps)
        if np.all(substeps == 1):
            (eps0, _, _), (eps1, rate1, _) = path.at(0.0), path.at(1.0)
            out = self.update(state, eps0, eps1, rate1, dt, path.rate_path, path.temperature(0.5))
            out[2]["defect_abs"] = np.abs(out[2]["defect"])
            out[2]["travel"] = _norm(deviator(mandel_strain(eps1 - eps0)))
            return out
        P = len(substeps)
        stress, stored = np.empty((P, 6)), np.empty(P)
        new = {k: np.empty_like(v) for k, v in state.items()}
        losses = None
        for n in np.unique(substeps):
            idx = np.flatnonzero(substeps == n)
            sub = {k: v[idx] for k, v in state.items()}
            total = None
            before = path.at(0.0, idx)[0]
            for k in range(1, int(n) + 1):
                eps_k, rate_k, _ = path.at(k / n, idx)
                s_k, sub, L, psi = self.update(sub, before, eps_k, rate_k, dt / n, path.rate_path,
                                               path.temperature((k - 0.5) / n, idx))
                L["defect_abs"] = np.abs(L["defect"])
                L["travel"] = _norm(deviator(mandel_strain(eps_k - before)))
                if total is None:
                    total = L
                else:
                    for key, value in L.items():
                        total[key] = np.maximum(total[key], value) if key in RATIOS else total[key] + value
                before = eps_k
            if losses is None:
                losses = {key: np.zeros((P,) + value.shape[1:]) for key, value in total.items()}
            for key, value in total.items():
                losses[key][idx] = value
            stress[idx], stored[idx] = s_k, psi
            for key in new:
                new[key][idx] = sub[key]
        return stress, new, losses, stored

    def stress(self, state, eps_n, eps1, rate1, dt, temperature=None):
        return self.update(state, eps_n, eps1, rate1, dt, temperature=temperature)[0]

    def viscous_stress(self, state):
        """The committed Kelvin stress 2 gk (eta_lattice + eta_eddy) e' (P, 6), engineering pairing."""
        eta = self.p.eta_lattice + self.p.eta_eddy
        return voigt_stress((2 * eta * state["gk"])[:, None] * state["rate"])

    def tangent(self, state, eps_n, eps1, rate1, dt, rate_factor, step=1e-8, temperature=None):
        """d(stress)/d(eps1) by central differences of the whole update, plus rate_factor times
        the analytic derivative with respect to the strain rate (P, 6, 6), engineering pairing."""
        P = len(eps1)
        D = np.empty((P, 6, 6))
        for k in range(6):
            plus, minus = eps1.copy(), eps1.copy()
            plus[:, k] += step
            minus[:, k] -= step
            D[:, :, k] = (self.stress(state, eps_n, plus, rate1, dt, temperature)
                          - self.stress(state, eps_n, minus, rate1, dt, temperature)) / (2 * step)
        eta = self.p.eta_lattice + self.p.eta_eddy
        if eta > 0 and rate_factor:
            gk1 = self.update(state, eps_n, eps1, rate1, dt, temperature=temperature)[1]["gk"]
            D += (rate_factor * 2 * eta * gk1)[:, None, None] * VISCOUS_PROJECTOR
        return D

    def elastic_tangent(self, gk):
        """The unrelaxed recoverable tangent gk(K0 m m + 2 mu0 P_dev) (P, 6, 6), engineering pairing."""
        p = self.p
        C = p.K0 * np.outer(_ONES, _ONES) + 2 * p.mu0 * (np.eye(6) - np.outer(_ONES, _ONES) / 3)
        C = _SHEAR[:, None] * C * _SHEAR[None, :]
        return gk[:, None, None] * C


VISCOUS_PROJECTOR = _SHEAR[:, None] * (np.eye(6) - np.outer(_ONES, _ONES) / 3) * _SHEAR[None, :]


def isotropic_stiffness(E, nu):
    """C (6, 6) of a linear isotropic solid, K m m + 2 mu P_dev, in the pairing of elastic_tangent."""
    K, mu = E / (3 * (1 - 2 * nu)), E / (2 * (1 + nu))
    C = K * np.outer(_ONES, _ONES) + 2 * mu * (np.eye(6) - np.outer(_ONES, _ONES) / 3)
    return _SHEAR[:, None] * C * _SHEAR[None, :]


def _where_points(inside, a, b):
    """a at the points marked inside, b elsewhere, for arrays whose first axis runs over the points."""
    return np.where(inside.reshape(-1, *([1] * (np.ndim(b) - 1))), a, b)


class MeshedLayer:
    """The material of a body whose attachment layer is meshed in elements of its own: the steel of
    SteelPoint in the beam, and in the layer a linear isotropic elastic solid of the layer's E and nu.
    The layer loses nothing and carries no entropy and no state indices, as the springs of an
    attachment layer do not: the two represent the same assumed support, and can be compared.
    inside (P,) marks the Gauss points of the layer, C (P, 6, 6) their stiffness. The steel is still
    integrated at the layer's points and its answer there set aside: simple, at a small cost."""

    def __init__(self, steel, inside, C):
        self.steel, self.p, self.inside, self.C = steel, steel.p, inside, C

    def __getattr__(self, name):
        return getattr(self.steel, name)

    def _energy(self, eps):
        return 0.5 * np.einsum("pi,pij,pj->p", eps, self.C[self.inside], eps)

    def integrate(self, state, path, dt, substeps):
        stress, new, losses, stored = self.steel.integrate(state, path, dt, substeps)
        m = self.inside
        stress, stored = stress.copy(), stored.copy()
        stress[m] = np.einsum("pij,pj->pi", self.C[m], path.eps1[m])
        stored[m] = self._energy(path.eps1[m])
        new = {k: _where_points(m, state[k], v) if k in state else v for k, v in new.items()}
        losses = {k: _where_points(m, 0.0, v) if isinstance(v, np.ndarray) and v.shape[:1] == m.shape else v
                  for k, v in losses.items()}
        losses["work"][m] = stored[m] - self._energy(path.eps0[m])  # all of it stored: no loss, no defect
        return stress, new, losses, stored

    def tangent(self, state, eps_n, eps1, rate1, dt, rate_factor, step=1e-8, temperature=None):
        D = self.steel.tangent(state, eps_n, eps1, rate1, dt, rate_factor, step, temperature)
        D[self.inside] = self.C[self.inside]
        return D

    def elastic_tangent(self, gk):
        D = self.steel.elastic_tangent(gk)
        if len(gk) == len(self.inside):
            D[self.inside] = self.C[self.inside]
        return D

    def viscous_stress(self, state):
        out = self.steel.viscous_stress(state)
        out[self.inside] = 0.0
        return out


def _ramp_integral(x):
    """int_0^x (1 - exp(-u))^2 du = x - 3/2 + 2 exp(-x) - exp(-2x)/2, by its series below x = 0.05,
    where the closed form loses its digits (the integral is x^3/3 for small x)."""
    x = np.asarray(x, float)
    small = x < 0.05
    xs = np.where(small, x, 0.0)
    series = xs ** 3 * (1 / 3 + xs * (-1 / 4 + xs * (7 / 60 + xs * (-1 / 24 + xs * (31 / 2520 + xs * (
        -1 / 320 + xs * (127 / 181440 + xs * (-17 / 120960))))))))
    xl = np.where(small, 1.0, x)
    closed = xl - 2 * (-np.expm1(-xl)) + 0.5 * (-np.expm1(-2 * xl))
    return np.where(small, series, closed)


def _ramp_first(x):
    """x - (1 - exp(-x)) = int_0^x (1 - exp(-u)) du, by its series below x = 0.05 (x^2/2 for small x)."""
    x = np.asarray(x, float)
    small = x < 0.05
    xs = np.where(small, x, 0.0)
    series = xs ** 2 * (1 / 2 + xs * (-1 / 6 + xs * (1 / 24 + xs * (-1 / 120 + xs * (1 / 720 + xs * (
        -1 / 5040 + xs * (1 / 40320 + xs * (-1 / 362880))))))))
    xl = np.where(small, 1.0, x)
    return np.where(small, series, xl + np.expm1(-xl))


def _candidate(e, zeta_n, t):
    """The pinning minimiser without the bound: zeta_n, or on the way to e until the drive is at r."""
    b = e - zeta_n
    nb = _norm(b)
    return zeta_n + np.where(nb > t, 1 - t / np.maximum(nb, 1e-300), 0.0)[:, None] * b


def _on_the_ball(e, zn, t, Z):
    """The pinning minimiser where the bound |z| = Z is active. It lies in the plane of e and zeta_n,
    at an angle a from zeta_n toward e (itself at the angle w): z = Z (cos a, sin a) with
    h(a) = |e| sin(a - w) + t |zeta_n| sin(a) / D(a) = 0, D = |z - zeta_n|. The drive is far above the
    threshold there, so a is close to w and Newton from w takes a few iterations; a point where it
    does not settle is solved by bisection on the multiplier of the bound. Already on the ball,
    zeta_n stays where it is while the drive along the surface, |e| sin w, is below the threshold."""
    rho, size = _norm(zn), _norm(e)
    rho = np.where(rho >= Z * (1 - 1e-12), Z, rho)
    u = np.where((rho > 1e-9 * Z)[:, None], zn / np.maximum(rho, 1e-300)[:, None], e / size[:, None])
    along = np.einsum("pi,pi->p", e, u)
    v = e - along[:, None] * u
    across = _norm(v)
    v = np.where((across > 0)[:, None], v / np.maximum(across, 1e-300)[:, None], 0.0)
    w = np.arctan2(across, along)
    stays = (rho == Z) & (across <= t) & (along >= Z)
    a = np.where(stays, 0.0, w)
    change = np.full(len(a), np.inf)
    with np.errstate(divide="ignore", invalid="ignore"):
        for _ in range(12):
            sin, cos = np.sin(a), np.cos(a)
            D = np.sqrt((Z - rho) ** 2 + 4 * Z * rho * np.sin(0.5 * a) ** 2)
            h = size * np.sin(a - w) + t * rho * sin / D
            slope = size * np.cos(a - w) + t * rho * (cos / D - Z * rho * sin ** 2 / D ** 3)
            change = np.where(stays, 0.0, h / slope)
            a = a - change
            if np.all(np.abs(change) <= 1e-15 * w + 1e-16):
                break
        # the multiplier of the bound must not be negative: the drive less the friction points outward
        D = np.sqrt((Z - rho) ** 2 + 4 * Z * rho * np.sin(0.5 * a) ** 2)
        outward = size * np.cos(a - w) - Z - t * (Z - rho * np.cos(a)) / D
        good = stays | ((np.abs(change) <= 1e-13) & (a >= 0) & (a <= w) & (outward >= 0))
    z = Z * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * v)
    rest = np.flatnonzero(~good)
    if len(rest):
        z[rest] = _ball_by_bisection(e[rest], zn[rest], t[rest], Z)
    return z


def _ball_by_bisection(e, zn, t, Z):
    """The same minimiser from the multiplier lam of the bound: with c = 1 + lam and b = e - c zeta_n,
    z = [t zeta_n + (|b| - t) e / c] / |b|, and |z(c)| = Z is bisected on scalars."""
    ee, ez, zz = np.einsum("pi,pi->p", e, e), np.einsum("pi,pi->p", e, zn), np.einsum("pi,pi->p", zn, zn)

    def reach2(c):
        B = np.sqrt(np.maximum(ee - 2 * c * ez + c * c * zz, 0.0))
        slide = B > t
        Bs = np.where(slide, B, 1.0)
        r2 = (t ** 2 * zz + 2 * t * (Bs - t) * ez / c + (Bs - t) ** 2 * ee / c ** 2) / Bs ** 2
        return np.where(slide, r2, zz)

    lo, hi = np.ones(len(e)), np.maximum(2.0, 1.0 + 2.0 * np.sqrt(ee) / Z)
    for _ in range(200):
        still = reach2(hi) > Z * Z
        if not still.any():
            break
        hi = np.where(still, 2 * hi, hi)
    for _ in range(64):
        mid = 0.5 * (lo + hi)
        out = reach2(mid) > Z * Z
        lo, hi = np.where(out, mid, lo), np.where(out, hi, mid)
    B = np.sqrt(np.maximum(ee - 2 * hi * ez + hi * hi * zz, 0.0))
    slide = B > t
    Bs = np.where(slide, B, 1.0)
    z = np.where(slide[:, None], (t[:, None] * zn + ((Bs - t) / hi)[:, None] * e) / Bs[:, None], zn)
    return z * np.minimum(1.0, Z / np.maximum(_norm(z), 1e-300))[:, None]  # rounding: stay in the ball


# ==================================================================================================
# The mesh
# ==================================================================================================
# The beam as a body: a cross-section carried along x into 20-node hexahedra.
#
# x runs along the beam from 0 to its length; y and z are the section's axes, measured
# from its centroid. Corner stations are the planes x = x_k where the section's corner and
# midside nodes sit; supports and section loads are placed on stations, so the stations
# include every position the user names.

def stations(length, divisions, positions=()):
    """Station coordinates: an even division of the length with every named position added."""
    if not length > 0:
        raise ValueError("the beam length must be positive")
    if divisions < 1:
        raise ValueError("the beam needs at least one element along its length")
    named = sorted({float(np.clip(x, 0, length)) for x in positions} | {0.0, float(length)})
    for x in positions:
        if not -1e-12 * length <= x <= length * (1 + 1e-12):
            raise ValueError(f"position x = {x} is off the beam (0 to {length})")
    h = length / divisions
    even = np.linspace(0, length, divisions + 1)
    keep = [x for x in even if min(abs(x - y) for y in named) > 0.3 * h]
    return np.unique(np.round(np.concatenate([named, keep]), 12))


@dataclass(eq=False)
class BeamMesh:
    nodes: np.ndarray  # (n, 3)
    elements: np.ndarray  # (e, 20), VTK quadratic-hexahedron order
    stations: np.ndarray  # (k,) corner stations along x
    section: object  # umt_beam.section.Section
    section_nodes: np.ndarray  # (s8, 2) corner and midside nodes of the section
    section_cells: np.ndarray  # (m, 8)
    layer: np.ndarray  # (e,) which interval between stations each element fills

    @property
    def per_station(self):
        return len(self.section_nodes) + len(self.section.points)

    def station_index(self, x):
        k = int(np.argmin(np.abs(self.stations - x)))
        if abs(self.stations[k] - x) > 1e-9 * max(self.stations[-1], 1.0):
            raise ValueError(f"no station at x = {x}")
        return k

    def station_nodes(self, k):
        """Global numbers of the section's corner and midside nodes at station k (s8,)."""
        return k * self.per_station + np.arange(len(self.section_nodes))

    def nearest_node(self, point):
        return int(np.argmin(np.linalg.norm(self.nodes - np.asarray(point, float), axis=1)))

    def centre_node(self, k):
        """The node of station k nearest the beam axis."""
        nodes = self.station_nodes(k)
        return int(nodes[np.argmin(np.linalg.norm(self.nodes[nodes, 1:], axis=1))])

    def elements_between(self, x1, x2):
        middle = 0.5 * (self.stations[self.layer] + self.stations[self.layer + 1])
        return np.flatnonzero((middle > min(x1, x2)) & (middle < max(x1, x2)))

    def elements_at_station(self, k):
        return np.flatnonzero((self.layer == k) | (self.layer == k - 1))


def extrude(section, x):
    """Carry the quadratic section along the stations x into 20-node hexahedra."""
    s8, c8 = section.quad8()
    S8, nc = len(s8), len(section.points)
    per = S8 + nc
    x = np.asarray(x, dtype=float)
    blocks = []
    for k, xk in enumerate(x):
        blocks.append(np.column_stack([np.full(S8, xk), s8]))
        if k < len(x) - 1:
            blocks.append(np.column_stack([np.full(nc, 0.5 * (xk + x[k + 1])), s8[:nc]]))
    corners, mids = c8[:, :4], c8[:, 4:]
    elements, layer = [], []
    for k in range(len(x) - 1):
        lo, hi = k * per, (k + 1) * per
        elements.append(np.hstack([lo + corners, hi + corners, lo + mids, hi + mids, lo + S8 + corners]))
        layer.append(np.full(len(c8), k))
    return BeamMesh(np.vstack(blocks), np.vstack(elements), x, section, s8, c8, np.concatenate(layer))


# ==================================================================================================
# Galerkin assembly
# ==================================================================================================
# Galerkin assembly on the fixed reference mesh (spec Eqs. 13-15).
#
# With u = N d and virtual displacement eta = N delta_d, the element contributions are
# f_int,e = int B^T s_tot dV0, M_e = int rho0 N^T N dV0 (the ordinary consistent mass), and
# f_ext,e = int N^T b0 dV0 + int N^T t_phys dA0. B pairs engineering shear strains with
# physical shear stresses. Integrals use 3 x 3 x 3 Gauss points per hexahedron.

def strain_matrix(G):
    """B (..., 6, 60) from shape-function gradients G (..., 20, 3); dofs ordered (node, direction)."""
    shape = G.shape[:-2]
    B = np.zeros(shape + (6, 20, 3))
    B[..., 0, :, 0] = G[..., 0]
    B[..., 1, :, 1] = G[..., 1]
    B[..., 2, :, 2] = G[..., 2]
    B[..., 3, :, 1] = G[..., 2]
    B[..., 3, :, 2] = G[..., 1]
    B[..., 4, :, 0] = G[..., 2]
    B[..., 4, :, 2] = G[..., 0]
    B[..., 5, :, 0] = G[..., 1]
    B[..., 5, :, 1] = G[..., 0]
    return B.reshape(shape + (6, 60))


class Model:
    def __init__(self, mesh, rho0, chunk=400):
        self.mesh = mesh
        self.rho0 = rho0
        self.chunk = chunk
        self.ndof = 3 * len(mesh.nodes)
        xi, w = gauss_hex(3)
        self.N, dN = hex20(xi)  # (q, 20), (q, 20, 3)
        X = mesh.nodes[mesh.elements]  # (e, 20, 3)
        J = np.einsum("qnd,eni->eqid", dN, X)
        det = np.linalg.det(J)
        if np.any(det <= 0):
            raise ValueError("an element is turned inside out (non-positive Jacobian)")
        self.G = np.einsum("qnd,eqdi->eqni", dN, np.linalg.inv(J))  # dN/dX (e, q, 20, 3)
        self.w = det * w  # (e, q)
        E, Q = self.w.shape
        self._Gt = np.ascontiguousarray(self.G.transpose(0, 1, 3, 2).reshape(E, Q * 3, 20))  # rows (q, i)
        self._GtT = np.ascontiguousarray(self._Gt.transpose(0, 2, 1))
        self.points = np.einsum("qn,eni->eqi", self.N, X)  # Gauss point positions
        self.edofs = (3 * mesh.elements[:, :, None] + np.arange(3)).reshape(len(mesh.elements), 60)
        self._pattern()
        self.M = self.mass()

    @property
    def gauss_count(self):
        return self.w.size

    def _pattern(self):
        rows = np.repeat(self.edofs, 60, axis=1).ravel()
        cols = np.tile(self.edofs, (1, 60)).ravel()
        keys = rows.astype(np.int64) * self.ndof + cols
        unique, self._map = np.unique(keys, return_inverse=True)
        self._map = self._map.ravel()
        r, c = np.divmod(unique, self.ndof)
        indptr = np.searchsorted(r, np.arange(self.ndof + 1))
        self._indices, self._indptr = c.astype(np.int32), indptr.astype(np.int32)

    def assemble(self, blocks):
        """A sparse matrix from element blocks (e, 60, 60)."""
        data = np.bincount(self._map, weights=blocks.ravel(), minlength=len(self._indices))
        return sp.csr_matrix((data, self._indices, self._indptr), shape=(self.ndof, self.ndof))

    def mass(self):
        m = self.rho0 * np.einsum("eq,qa,qb->eab", self.w, self.N, self.N)
        blocks = np.einsum("eab,ij->eaibj", m, np.eye(3)).reshape(len(m), 60, 60)
        return self.assemble(blocks)

    def strains(self, d):
        """Engineering strains (e*q, 6) at every Gauss point from nodal values d (ndof,)."""
        u = d[self.edofs].reshape(-1, 20, 3)
        E, Q = self.w.shape
        H = (self._Gt @ u).reshape(E, Q, 3, 3)  # H[e, q, i, j] = du_j / dX_i
        eps = np.stack([H[..., 0, 0], H[..., 1, 1], H[..., 2, 2],
                        H[..., 1, 2] + H[..., 2, 1], H[..., 0, 2] + H[..., 2, 0], H[..., 0, 1] + H[..., 1, 0]],
                       axis=-1)
        return eps.reshape(-1, 6)

    def magnitudes(self, d):
        """|B| |d| at every Gauss point (e*q, 6): the size of the terms each strain of d is summed
        from, for the rounding scale of a residual."""
        if not hasattr(self, "_Gt_abs"):
            self._Gt_abs, self._GtT_abs = np.abs(self._Gt), np.abs(self._GtT)
        u = np.abs(d)[self.edofs].reshape(-1, 20, 3)
        E, Q = self.w.shape
        H = (self._Gt_abs @ u).reshape(E, Q, 3, 3)
        return np.stack([H[..., 0, 0], H[..., 1, 1], H[..., 2, 2], H[..., 1, 2] + H[..., 2, 1],
                         H[..., 0, 2] + H[..., 2, 0], H[..., 0, 1] + H[..., 1, 0]], axis=-1).reshape(-1, 6)

    def force_magnitudes(self, size):
        """sum int |B|^T |s| dV0 from stress sizes (e*q, 6): the size of the terms each internal force
        is summed from."""
        self.magnitudes(np.zeros(self.ndof)) if not hasattr(self, "_Gt_abs") else None
        s = np.abs(size).reshape(self.w.shape + (6,))
        S = np.empty(self.w.shape + (3, 3))
        S[..., 0, 0], S[..., 1, 1], S[..., 2, 2] = s[..., 0], s[..., 1], s[..., 2]
        S[..., 1, 2] = S[..., 2, 1] = s[..., 3]
        S[..., 0, 2] = S[..., 2, 0] = s[..., 4]
        S[..., 0, 1] = S[..., 1, 0] = s[..., 5]
        E, Q = self.w.shape
        f = (self._GtT_abs @ (S * self.w[..., None, None]).reshape(E, Q * 3, 3)).reshape(-1, 60)
        return np.bincount(self.edofs.ravel(), weights=f.ravel(), minlength=self.ndof)

    def internal_force(self, stress):
        """f_int = sum int B^T s dV0 from stresses (e*q, 6) paired with engineering strain."""
        s = stress.reshape(self.w.shape + (6,))
        S = np.empty(self.w.shape + (3, 3))
        S[..., 0, 0], S[..., 1, 1], S[..., 2, 2] = s[..., 0], s[..., 1], s[..., 2]
        S[..., 1, 2] = S[..., 2, 1] = s[..., 3]
        S[..., 0, 2] = S[..., 2, 0] = s[..., 4]
        S[..., 0, 1] = S[..., 1, 0] = s[..., 5]
        E, Q = self.w.shape
        f = (self._GtT @ (S * self.w[..., None, None]).reshape(E, Q * 3, 3)).reshape(-1, 60)
        return np.bincount(self.edofs.ravel(), weights=f.ravel(), minlength=self.ndof)

    def stiffness(self, D):
        """sum int B^T D B dV0 from tangents (e*q, 6, 6)."""
        D = D.reshape(self.w.shape + (6, 6))
        E = len(self.w)
        blocks = np.empty((E, 60, 60))
        for start in range(0, E, self.chunk):
            part = slice(start, start + self.chunk)
            B = strain_matrix(self.G[part])  # (c, q, 6, 60)
            DB = np.einsum("cqab,cqbj->cqaj", D[part] * self.w[part][..., None, None], B)
            c = B.shape[0]
            blocks[part] = np.einsum("cxi,cxj->cij", B.reshape(c, -1, 60), DB.reshape(c, -1, 60))
        return self.assemble(blocks)

    def body_force(self, density, elements=None, scale=None):
        """int N^T b0 dV0 for a force per reference volume density (3,), over some elements; scale
        (len(elements), q), if given, multiplies the density at each Gauss point."""
        elements = np.arange(len(self.w)) if elements is None else np.asarray(elements)
        w = self.w[elements] if scale is None else self.w[elements] * scale
        f = np.einsum("eq,qn,j->enj", w, self.N, np.asarray(density, float)).reshape(-1, 60)
        return np.bincount(self.edofs[elements].ravel(), weights=f.ravel(), minlength=self.ndof)

    def section_force(self, k, traction, scale=None):
        """int N^T t dA over the section at station k; traction maps (y, z) points (p, 2) to (p, 3);
        scale (m, 9), if given, multiplies the traction at each cell's 3 x 3 quadrature points."""
        mesh = self.mesh
        xi, w = gauss_quad(3)
        N, dN = quad8(xi)
        coords = mesh.section_nodes[mesh.section_cells]  # (m, 8, 2)
        J = np.einsum("qnd,mnk->mqkd", dN, coords)
        dA = np.abs(np.linalg.det(J)) * w
        if scale is not None:
            dA = dA * scale
        yz = np.einsum("qn,mnk->mqk", N, coords)
        t = traction(yz.reshape(-1, 2)).reshape(yz.shape[:2] + (3,))
        f = np.einsum("mq,qn,mqj->mnj", dA, N, t)
        nodes = mesh.station_nodes(k)[mesh.section_cells]
        dofs = (3 * nodes[..., None] + np.arange(3)).reshape(-1)
        return np.bincount(dofs, weights=f.reshape(-1), minlength=self.ndof)

    def section_stiffness(self, k, normal, shear):
        """int N^T diag(normal, shear, shear) N dA over the section at station k: springs per unit
        area (Pa/m) between the section and a rigid base."""
        mesh = self.mesh
        xi, w = gauss_quad(3)
        N, dN = quad8(xi)
        coords = mesh.section_nodes[mesh.section_cells]
        dA = np.abs(np.linalg.det(np.einsum("qnd,mnk->mqkd", dN, coords))) * w
        blocks = np.einsum("mq,qa,qb->mab", dA, N, N)
        nodes = mesh.station_nodes(k)[mesh.section_cells]  # (m, 8)
        rows, cols = np.repeat(nodes, 8, axis=1).ravel(), np.tile(nodes, (1, 8)).ravel()
        parts = [sp.csr_matrix((c * blocks.ravel(), (3 * rows + i, 3 * cols + i)), shape=(self.ndof, self.ndof))
                 for i, c in enumerate((normal, shear, shear))]
        return (parts[0] + parts[1] + parts[2]).tocsr()

    def element_average(self, values):
        """Volume average over each element of a Gauss-point quantity (e*q,) -> (e,)."""
        v = values.reshape(self.w.shape)
        return (v * self.w).sum(axis=1) / self.w.sum(axis=1)

    def volume_integral(self, values):
        return float((values.reshape(self.w.shape) * self.w).sum())

    def at_gauss(self, d):
        """A nodal vector field (ndof,) interpolated to every Gauss point (e*q, 3)."""
        return np.einsum("qa,eai->eqi", self.N, d[self.edofs].reshape(-1, 20, 3)).reshape(-1, 3)

    def volume_mean(self, values):
        """sum_q w_q v_q / sum_q w_q over the whole mesh, w_q the Jacobian-weighted quadrature volumes."""
        return self.volume_integral(values) / float(self.w.sum())


# ==================================================================================================
# Temperature field
# ==================================================================================================
# The temperature field of spec Section 10, when it is switched on.
#
# Temperature is a nodal unknown on the same 20-node mesh, with the weak form of spec Eq. (27):
#   int w rho0 c T' dV0 + int grad w . k_h grad T dV0
#     = int w [H_irr + T (d_T sigma_rev) : eps' + T Psi_TZ . Z'] dV0 - int w q_n dA0.
# H_irr is every mechanical loss of the step (relaxation, pinning, microplastic, lattice, eddy
# and stiffness release) and the heat Q_chi of the structural reaction (manuscript Eq. 57).
# With the thermal strain alpha_T (T - T0) I of manuscript Eq. (14) the reversible source is
# -3 alpha_T gk K0 T tr eps' + 3 T K0 alpha_T theta Phi_k', at the step's mean T: linearised
# about T0 it would give back over a cycle all the heat it took. rho0 c is the fixed-strain heat capacity, entered as the total, so no
# mechanical correction is subtracted from it again (the spec's calibration remark). The
# Crank-Nicolson rule takes the step's own heat, so the heat the field receives is exactly
# what the mechanics releases. The field is solved for the rise u = T - T0 above the initial
# temperature, so a rise of a thousandth of a kelvin is not lost in the rounding of 298 K. The
# outer surfaces are insulated, or convect to surroundings held at the initial temperature. The
# Fourier entropy k_h |grad T|^2 / T^2 (manuscript Eq. 41) always enters the
# physical entropy in full. Only the part identified as generated by vibration advances Phi_c
# (spec Eq. 11, Sigma_q,vib), and a magnitude cannot identify it: the gradient's origin must be
# known. So by default the Fourier entropy is kept as "unresolved": out of Phi_c, and reported with
# the Phi_c it would give if all of it belonged there, an interval. The option
# "fourier_to_phi_c": "vibration" assigns it to Phi_c, and is honoured only in the dynamic steps
# of a run that starts at a uniform temperature with no independent heat source, where every
# gradient has come from the motion.

class ThermalField:
    """Nodal temperature rises u = T - T0: the capacity and conduction matrices, the surfaces, the step."""

    def __init__(self, model, params, boundary=None):
        th = params.thermal
        self.model = model
        self.T0 = params.temperature
        self.rho0 = params.rho0
        self.alpha_T = th.expansion
        self.k = th.conductivity
        self.theta = 0.5  # Crank-Nicolson: second order, like the mechanics
        boundary = boundary or {}
        self.surfaces = boundary.get("surfaces", "insulated")
        if self.surfaces not in ("insulated", "convection"):
            raise ValueError("the outer surfaces are 'insulated' or 'convection'")
        self.h = float(boundary.get("h", 0.0)) if self.surfaces == "convection" else 0.0
        if self.h < 0:
            raise ValueError("the heat transfer coefficient cannot be negative")
        self.elements = model.mesh.elements
        self.n = len(model.mesh.nodes)
        capacity = params.rho0 * th.specific_heat
        self.C = self._assemble(capacity * np.einsum("eq,qa,qb->eab", model.w, model.N, model.N))
        K = self._assemble(self.k * np.einsum("eq,eqai,eqbi->eab", model.w, model.G, model.G))
        self.H = self._surfaces()
        self.L = (K + self.H).tocsr()
        self._lu, self._dt = None, None

    def _assemble(self, blocks, elements=None):
        E = self.elements if elements is None else elements
        rows = np.repeat(E, E.shape[1], axis=1).ravel()
        cols = np.tile(E, (1, E.shape[1])).ravel()
        return sp.coo_matrix((blocks.ravel(), (rows, cols)), shape=(self.n, self.n)).tocsr()

    def _surfaces(self):
        """int h N N dA over the outer surface: the outline carried along the length, and the two ends."""
        n, mesh = self.n, self.model.mesh
        if self.h == 0:
            return sp.csr_matrix((n, n))
        cells = mesh.section_cells
        m, layers = len(cells), len(mesh.stations) - 1
        corners = cells[:, :4]
        pairs = np.sort(np.stack([corners, np.roll(corners, -1, axis=1)], axis=-1), axis=-1)  # (m, 4 edges, 2)
        keys, counts = np.unique(pairs.reshape(-1, 2), axis=0, return_counts=True)
        outline = {tuple(key) for key, count in zip(keys, counts) if count == 1}
        faces = []
        # quad edges 0-1, 1-2, 2-3, 3-0 lie on the hex faces eta = -1, xi = +1, eta = +1, xi = -1
        for j, (axis, side) in enumerate([(1, -1), (0, 1), (1, 1), (0, -1)]):
            ids = np.array([c for c in range(m) if tuple(pairs[c, j]) in outline], dtype=int)
            if len(ids):
                faces.append(((np.arange(layers)[:, None] * m + ids).ravel(), axis, side))
        faces += [(np.arange(m), 2, -1), ((layers - 1) * m + np.arange(m), 2, 1)]  # the ends
        x, w = gauss_1d(3)
        A, B = np.meshgrid(x, x, indexing="ij")
        W = np.outer(w, w).ravel()
        H = sp.csr_matrix((n, n))
        for elems, axis, side in faces:
            free = [a for a in range(3) if a != axis]
            points = np.zeros((9, 3))
            points[:, free[0]], points[:, free[1]], points[:, axis] = A.ravel(), B.ravel(), side
            N, dN = hex20(points)
            X = mesh.nodes[self.elements[elems]]
            t1 = np.einsum("qa,fai->fqi", dN[:, :, free[0]], X)
            t2 = np.einsum("qa,fai->fqi", dN[:, :, free[1]], X)
            dA = np.linalg.norm(np.cross(t1, t2), axis=-1) * W
            H = H + self._assemble(self.h * np.einsum("fq,qa,qb->fab", dA, N, N), self.elements[elems])
        return H.tocsr()

    def gauss(self, u):
        """A nodal field (n,) at every Gauss point (e*q,)."""
        return np.einsum("qa,ea->eq", self.model.N, u[self.elements]).reshape(-1)

    def gradient(self, u):
        return np.einsum("eqai,ea->eqi", self.model.G, u[self.elements]).reshape(-1, 3)

    def step(self, un, heat, dt):
        """The rise at the end of a step from the rise at its start and the step's heat at each
        Gauss point (J/m^3): Crank-Nicolson on C u' + (K + H) u = f, solved for the increment."""
        if self._dt != dt:
            self._lu = spla.splu((self.C + self.theta * dt * self.L).tocsc())
            self._dt = dt
        f = np.einsum("eq,qa->ea", self.model.w * heat.reshape(self.model.w.shape), self.model.N)
        rhs = np.bincount(self.elements.ravel(), weights=f.ravel(), minlength=self.n) - dt * (self.L @ un)
        return un + self._lu.solve(rhs)

    def to_surroundings(self, un, u1, dt):
        """Heat given to the surroundings over the step, dt int h (T - T0) dA (J)."""
        if self.h == 0:
            return 0.0
        return dt * float((self.H @ (self.theta * u1 + (1 - self.theta) * un)).sum())

    def entropy_to_surroundings(self, un, u1, dt):
        """Entropy that leaves with that heat, dt int h (T - T0) / T dA (J/K)."""
        if self.h == 0:
            return 0.0
        mean = self.theta * u1 + (1 - self.theta) * un
        return dt * float((1 / (self.T0 + mean)) @ (self.H @ mean))

    def stored(self, u, u_base):
        """int rho0 c (u - u_base) dV0 (J)."""
        return float((self.C @ (u - u_base)).sum())

    def _fourier_rate(self, u):
        grad = self.gradient(u)
        return self.k * np.einsum("pi,pi->p", grad, grad) / (self.T0 + self.gauss(u)) ** 2

    def conduction_entropy(self, un, u1, dt):
        """Fourier entropy per unit mass at every Gauss point over the step, J/(kg K): k_h |grad T|^2
        / T^2 (manuscript Eq. 41), divided by rho0, integrated in time by two-point Gauss over the
        temperature interpolated linearly through the step. It is positive, and exact while T stays
        near T0: the gradient g0 -> g1 gives (|g0|^2 + g0.g1 + |g1|^2) / 3 per unit time. The
        endpoint mean would give (|g0|^2 + |g1|^2) / 2 and the midpoint |g0 + g1|^2 / 4: for a gradient
        that reverses in the step (g1 = -g0) three times and zero times the true |g0|^2 / 3."""
        if self.k == 0:
            return np.zeros(self.model.gauss_count)
        a = 0.5 - 0.5 / math.sqrt(3.0)
        early, late = (1 - a) * un + a * u1, a * un + (1 - a) * u1
        return 0.5 * dt * (self._fourier_rate(early) + self._fourier_rate(late)) / self.rho0

    def conduction_within_step(self, un, u1, dt):
        """The part of the step's Fourier entropy that comes from the change of the gradient inside
        the step, k |g1 - g0|^2 / (12 T^2) dt / rho0 (the Gauss value less the midpoint one): when it
        is not small against the whole, the step does not resolve the thermal history."""
        if self.k == 0:
            return np.zeros(self.model.gauss_count)
        change = self.gradient(u1 - un)
        T = self.T0 + self.gauss(0.5 * (un + u1))
        return dt * self.k * np.einsum("pi,pi->p", change, change) / (12 * T ** 2) / self.rho0


# ==================================================================================================
# Loads
# ==================================================================================================
# Loads on the beam and their variation in time.
#
# Every load is a resultant placed on the body:
#
# - "point": a force (Fx, Fy, Fz) at station x, spread uniformly over the section there, so
#   that it acts through the centroid;
# - "moment": a moment (Mx, My, Mz) at station x: Mx twists (traction around the centroid),
#   My and Mz bend (normal traction linear in y and z, with no net force);
# - "line": a force per unit length (qx, qy, qz) from x1 to x2, as a body force q/A;
# - "gravity": the body's own weight, rho0 g along a direction.
#
# Each load carries a time function and an impulse convention (spec Section 2). A
# "physical" load is the transmitted traction itself. A "reference" load is a reference
# impulse channel: it transmits t_phys = gc t_ref at the transmitting point (spec Eq. 3), so
# f = int N^T gc t_ref dA carries gc inside the integral: at each quadrature point of the
# loaded face, gc extrapolated from the 27 Gauss values of the element behind it
# (tri-quadratically, exact for any quadratic field; the mean of the two sides at an inner
# station), and at each Gauss point for a line load. gc is the trial state's, re-evaluated at
# every Newton iteration (spec Section 5); the tangent leaves out the load's derivative,
# which slows convergence a little but does not change the converged answer.

TIME_FUNCTIONS = {
    "constant": "full value at every time",
    "ramp": "rises linearly from 0 to full value at t_ramp, then holds",
    "harmonic": "sin(2 pi f t)",
    "half_sine": "a half-sine pulse sin(pi t / t_d) for t <= t_d, then zero",
    "triangle": "rises to full value at t_d/2 and back to zero at t_d",
    "rectangle": "full value up to t_d, then zero",
    "table": "linear between (time, factor) pairs; holds the last factor",
}


def time_events(spec):
    """The times after 0 at which a time function jumps or changes slope: a step never crosses one."""
    kind = spec.get("type", "constant")
    times = {"ramp": lambda: [spec["t_ramp"]], "half_sine": lambda: [spec["t_d"]],
             "triangle": lambda: [spec["t_d"] / 2, spec["t_d"]], "rectangle": lambda: [spec["t_d"]],
             "table": lambda: [float(x) for x in spec["times"]]}.get(kind, lambda: [])()
    return [x for x in times if x > 0]


def time_factor(spec, t, after=False):
    """The time function at t: at a jump the value before it, or with after the value after it."""
    kind = spec.get("type", "constant")
    if kind == "constant":
        return 1.0
    if kind == "ramp":
        return min(t / spec["t_ramp"], 1.0) if spec["t_ramp"] > 0 else 1.0
    if kind == "harmonic":
        return math.sin(2 * math.pi * spec["frequency"] * t + spec.get("phase", 0.0))
    if kind == "half_sine":
        return math.sin(math.pi * t / spec["t_d"]) if 0 <= t <= spec["t_d"] else 0.0
    if kind == "triangle":
        td = spec["t_d"]
        return max(0.0, 1 - abs(2 * t / td - 1)) if 0 <= t <= td else 0.0
    if kind == "rectangle":
        td = spec["t_d"]
        if abs(t - td) <= 1e-9 * td:
            return 0.0 if after else 1.0
        return 1.0 if 0 <= t < td else 0.0
    if kind == "table":
        times, values = np.asarray(spec["times"], float), np.asarray(spec["values"], float)
        return float(np.interp(t, times, values, left=values[0], right=values[-1]))
    raise ValueError(f"unknown time function {kind!r}")


def time_impulse(spec, t):
    """int_0^t of the time function, exactly (t >= 0): the impulse a unit load delivers by time t."""
    kind = spec.get("type", "constant")
    if kind == "constant":
        return t
    if kind == "ramp":
        tr = spec["t_ramp"]
        return t if tr <= 0 else (t * t / (2 * tr) if t <= tr else tr / 2 + t - tr)
    if kind == "harmonic":
        w, phase = 2 * math.pi * spec["frequency"], spec.get("phase", 0.0)
        return (math.cos(phase) - math.cos(w * t + phase)) / w
    if kind == "half_sine":
        td = spec["t_d"]
        return td / math.pi * (1 - math.cos(math.pi * min(t, td) / td))
    if kind == "triangle":
        td = spec["t_d"]
        x = min(t, td) / td
        return td * x * x if x <= 0.5 else td * (2 * x - x * x - 0.5)
    if kind == "rectangle":
        return min(t, spec["t_d"])
    if kind == "table":
        times, values = np.asarray(spec["times"], float), np.asarray(spec["values"], float)
        points = np.unique(np.concatenate([[0.0, t], times[(times > 0) & (times < t)]]))
        f = np.interp(points, times, values, left=values[0], right=values[-1])
        return float(np.sum(0.5 * (f[1:] + f[:-1]) * np.diff(points)))
    raise ValueError(f"unknown time function {kind!r}")


def check_time_function(spec):
    kind = spec.get("type", "constant")
    if kind not in TIME_FUNCTIONS:
        raise ValueError(f"unknown time function {kind!r}")
    need = {"ramp": ["t_ramp"], "harmonic": ["frequency"], "half_sine": ["t_d"], "triangle": ["t_d"],
            "rectangle": ["t_d"], "table": ["times", "values"]}.get(kind, [])
    for key in need:
        if key not in spec:
            raise ValueError(f"time function {kind} needs {key}")
    if kind in ("half_sine", "triangle", "rectangle") and not spec["t_d"] > 0:
        raise ValueError("a pulse needs a positive duration t_d")
    if kind == "harmonic" and not spec["frequency"] > 0:
        raise ValueError("a harmonic load needs a positive frequency")
    if kind == "table":
        times = np.asarray(spec["times"], float)
        if len(times) < 2 or len(times) != len(spec["values"]) or np.any(np.diff(times) <= 0):
            raise ValueError("a table needs at least two increasing times, each with a factor")


class LoadSet:
    """Unit nodal vectors of the loads, scaled by their time functions and conventions."""

    def __init__(self, model, loads, section_properties, rho0):
        self.model = model
        mesh = model.mesh
        props = section_properties
        area = props["area"]
        self.items = []
        for i, load in enumerate(loads):
            kind = load["kind"]
            check_time_function(load.get("time", {"type": "constant"}))
            convention = load.get("convention", "physical")
            if convention not in ("physical", "reference"):
                raise ValueError(f"load {i + 1}: convention must be 'physical' or 'reference'")
            if kind == "point":
                k = mesh.station_index(load["x"])
                F = np.asarray(load["force"], float)
                traction = (lambda yz, F=F: np.tile(F / area, (len(yz), 1)))
                vector = model.section_force(k, traction)
                elements, resultant = mesh.elements_at_station(k), F
            elif kind == "moment":
                k = mesh.station_index(load["x"])
                Mx, My, Mz = np.asarray(load["moment"], float)
                Iz, Iy, Iyz, J = props["I_z"], props["I_y"], props["I_yz"], props["polar"]
                # normal traction a y + b z with -int y t = Mz and int z t = My
                a, b = np.linalg.solve(np.array([[-Iz, -Iyz], [Iyz, Iy]]), np.array([Mz, My]))
                c = Mx / J

                def traction(yz, a=a, b=b, c=c):
                    y, z = yz[:, 0], yz[:, 1]
                    return np.column_stack([a * y + b * z, -c * z, c * y])

                vector = model.section_force(k, traction)
                elements, resultant = mesh.elements_at_station(k), np.zeros(3)
            elif kind == "line":
                x1, x2 = float(load["x1"]), float(load["x2"])
                if not x2 > x1:
                    raise ValueError(f"load {i + 1}: a line load needs x2 > x1")
                mesh.station_index(x1), mesh.station_index(x2)
                q = np.asarray(load["force_per_length"], float)
                elements = mesh.elements_between(x1, x2)
                vector = model.body_force(q / area, elements)
                resultant = q * (x2 - x1)
                k, traction = None, q / area
            elif kind == "gravity":
                direction = np.asarray(load.get("direction", [0, -1, 0]), float)
                direction = direction / np.linalg.norm(direction)
                elements = np.arange(len(mesh.elements))
                vector = model.body_force(rho0 * load.get("g", 9.81) * direction, elements)
                resultant = rho0 * load.get("g", 9.81) * direction * area * mesh.stations[-1]
                convention, k, traction = "physical", None, None
            else:
                raise ValueError(f"unknown load kind {kind!r}")
            self.items.append({"load": load, "kind": kind, "vector": vector, "elements": elements,
                               "resultant": resultant, "convention": convention, "station": k,
                               "traction": traction, "time": load.get("time", {"type": "constant"})})
        self.has_reference = any(item["convention"] == "reference" for item in self.items)
        self.reference_faces = sorted({item["station"] for item in self.items
                                       if item["convention"] == "reference" and item["station"] is not None})

    def vector(self, item, gc_points, face_gc=None):
        """The load's nodal vector at full value, with gc at its transmitting points if a reference
        load: a line load's are the Gauss points (gc_points), a section load's the quadrature points
        of its face (face_gc: {station: gc (cells, 9)}, the histories of FacePoints)."""
        if item["convention"] != "reference":
            return item["vector"]
        if item["kind"] == "line":
            e = item["elements"]
            return self.model.body_force(item["traction"], e, gc_points.reshape(self.model.w.shape)[e])
        k = item["station"]
        return self.model.section_force(k, item["traction"], face_gc[k])

    def time_steps(self, dt, steps):
        """[(end, length)] of every step of a dynamic run: steps of dt, split at each event of a time
        function that falls inside one."""
        events = sorted({e for item in self.items for e in time_events(item["time"])})
        out = []
        for n in range(1, steps + 1):
            t0, t1 = (n - 1) * dt, n * dt
            t1 = next((e for e in events if abs(e - t1) <= 1e-9 * dt), t1)
            inside = [e for e in events if t0 + 1e-9 * dt < e < t1 - 1e-9 * dt]
            if inside:
                points = [t0, *inside, t1]
                out += [(b, b - a) for a, b in zip(points[:-1], points[1:])]
            else:
                out.append((t1, dt))
        return out

    def jumps(self, t):
        """True when some load jumps at t."""
        return any(time_factor(i["time"], t) != time_factor(i["time"], t, after=True) for i in self.items)

    def at(self, t, gc_points, scale=None, kinds=None, after=False, face_gc=None):
        """(f_ext,phys (ndof,), reference resultant (3,), transmitted resultant (3,)) at time t, with
        gc_points (and face_gc, at the loaded faces) the impulse integrity of the state the load acts on; kinds,
        if given, keeps only those kinds of load; at a jump, the value before it, or after it."""
        f = np.zeros(self.model.ndof)
        ref, trans = np.zeros(3), np.zeros(3)
        for item in self.items:
            if kinds is not None and item["kind"] not in kinds:
                continue
            factor = time_factor(item["time"], t, after) if scale is None else scale
            if factor == 0:
                continue
            vector = self.vector(item, gc_points, face_gc)
            f += factor * vector
            if item["convention"] == "reference":
                ref += factor * item["resultant"]
                trans += factor * vector.reshape(-1, 3).sum(axis=0)
        return f, ref, trans


# ==================================================================================================
# Static and dynamic solution
# ==================================================================================================
# Static and dynamic solution of the beam (spec Sections 5, 6 and 9).
#
# Physical displacement is the unknown. The dynamic residual is spec Eq. (24),
# R(d) = M a(d) + f_int - f_ext,phys, with the Newmark update of Eq. (23) and the consistent
# mass (Eq. 15 already holds the whole momentum rate: no -pi0 dPhi_c/dt term is added).
# The viscous branches use the Newmark endpoint rate r = B v(d), and the tangent is Eq. (25):
# K_eff = a0 M + sum int B^T [d_eps s + a1 d_r s] B dV0, with d_eps s a central difference of
# the whole material update. The static residual is R(d) = f_int - f_ext at each load step,
# with the backward rate (eps - eps_n)/dt, so relaxation still runs on the clock.
#
# Every trial starts from the committed material state, and only a converged step commits.
# After each step the program records the energy balance of Eq. (18), with the losses the
# material reports, and the physical momentum.

SUBSTEP_TOLERANCE, MAX_SUBSTEPS = 1e-2, 64  # defaults of the substep check, JMPS Section 8.4
ROUNDING_ACCEPT = 16  # a residual within this many eps of its terms' size is at machine precision


class SolverError(RuntimeError):
    pass


def update_disagreement(before, one, two, largest):
    """The acceptance of JMPS Section 8.4 at each of P material points, the same for the Gauss points,
    the traced points and the points of a loaded face. one and two are the update with n and with 2n
    substeps, each (state, losses, stored energy), from the committed state before. Returns
    (the largest disagreement of each point (P,), to be held against substep_tolerance; the updated
    largest changes).

    They must agree in each mechanism's loss, the stored energy, the three entropies (s_c and s_k
    carry Phi_c and Phi_k) and every internal variable. Each difference is measured against the
    point's own change over the step plus a hundredth of the largest change of that quantity any
    point has had in a step so far (largest), so that a point where almost nothing happens cannot
    demand substeps. The update accepted must also meet Eq. (64): the sum of its absolute substep
    work defects against the update's loss (plus a hundredth of the largest loss of a point in a step
    so far). It cannot see the error of the trapezoid work of the step's end stresses, which the
    equilibrium uses and which substeps do not reduce (a strain reversal inside the step); the
    run-wide checks of assess measure that against the mechanical loss, and only the time step
    reduces it."""
    (state1, loss1, stored1), (state2, loss2, stored2) = one, two
    seen = dict(largest)

    def against(key, change, floor=0.0):
        seen[key] = max(seen.get(key, 0.0), float(change.max(initial=0.0)))
        return change + 1e-2 * seen[key] + floor + 1e-300

    worst = np.zeros(len(stored1))
    whole = against("loss", sum(loss2[k] for k in LOSSES))
    for k in LOSSES:
        if loss2[k].any() or loss1[k].any():
            worst = np.maximum(worst, np.abs(loss2[k] - loss1[k]) / against(k, loss2[k], 1e-2 * whole))
    worst = np.maximum(worst, np.abs(stored2 - stored1) / (whole + 1e-3 * np.abs(stored2)))
    rounding = 1e-10 * float(np.abs(stored1).max(initial=0.0))  # the defect's digits, from the energies
    worst = np.maximum(worst, loss1["defect_abs"] / (whole + rounding))  # Eq. (64) at every point
    for k in ("sphys", "sc", "sk"):
        rounding = 8 * np.finfo(float).eps * np.abs(before[k])  # a history far larger than its change
        apart = np.maximum(np.abs(state2[k] - state1[k]) - rounding, 0.0)
        worst = np.maximum(worst, apart / against(k, np.abs(state2[k] - before[k])))
    travel = against("travel", loss2["travel"])
    for k in ("xi", "zeta", "pbar"):
        if state2[k].size:
            apart = np.linalg.norm((state2[k] - state1[k]).reshape(len(worst), -1, 6), axis=2).max(axis=1)
            worst = np.maximum(worst, apart / travel)
    return worst, seen


def next_substeps(n, worst, tol, limit):
    """(True and the substeps to solve the step again with, or False and those for the next step)."""
    more = (worst > tol) & (n < limit)
    if np.any(more):  # the error falls at least in proportion to 1/n: go straight to what that asks for
        factor = 2 ** np.ceil(np.log2(np.clip(worst / tol, 2, 8)))
        return True, np.where(more, np.minimum(limit, n * factor), n).astype(int)
    return False, np.where(worst < 0.2 * tol, np.maximum(1, n // 2), n)


def von_mises(s):
    return np.sqrt(0.5 * ((s[:, 0] - s[:, 1]) ** 2 + (s[:, 1] - s[:, 2]) ** 2 + (s[:, 2] - s[:, 0]) ** 2)
                   + 3 * (s[:, 3] ** 2 + s[:, 4] ** 2 + s[:, 5] ** 2))


def _slugs(names):
    """Column names for the sources: lower case, underscores, and a number where two would be the same."""
    out = []
    for name in names:
        slug = re.sub(r"[^0-9a-z]+", "_", name.lower()).strip("_") or "branch"
        out.append(slug if slug not in out else f"{slug}_{len(out) + 1}")
    return out


class MaterialPoints:
    """Material points outside the quadrature, each with a state of its own: the material law of the
    Gauss points integrated along the strain the displacement field gives at the point (and the
    temperature, when solved), under the same acceptance (update_disagreement). So 0 <= Phi_c, Phi_k < 1
    and g = exp(-alpha s) hold exactly however localized the field. A polynomial through the Gauss
    points' states would hold neither: it can overshoot its bounds, and s and g interpolated apart
    break their map.

    sides: a list of (elements (P,), natural coordinates (P, 3)): one, or the two elements that meet
    at the points, whose strains are then averaged."""

    def __init__(self, mesh, material, sides):
        self.material = material
        self.sides = []
        for elements, natural in sides:
            N, dN = hex20(natural)  # (P, 20), (P, 20, 3)
            nodes = mesh.elements[elements]
            J = np.einsum("pni,pnd->pid", mesh.nodes[nodes], dN)
            G = np.einsum("pnd,pdi->pni", dN, np.linalg.inv(J))  # dN/dX (P, 20, 3)
            self.sides.append({"N": N, "G": G, "B": strain_matrix(G), "nodes": nodes,
                               "dofs": (3 * nodes[:, :, None] + np.arange(3)).reshape(len(nodes), 60)})
        self.count = P = len(self.sides[0]["nodes"])
        self.state = material.initial_state(P)
        self.eps, self.stress = np.zeros((P, 6)), np.zeros((P, 6))
        self.slip = np.zeros(P)  # the microplastic strain walked, int |dp|
        self.lost, self.defect_abs = np.zeros(P), np.zeros(P)  # the heat of every source, and Eq. (64)'s defects, J/m^3
        self.negative_heat = 0.0  # the most negative heat a source has admitted in a step, J/m^3
        self.substeps = np.ones(P, dtype=int)
        self.unresolved, self.unresolved_points = 0.0, 0  # disagreement left at the substep limit, and where
        self.largest = {}
        self.pending = None

    def strains(self, d):
        return sum(np.einsum("pab,pb->pa", s["B"], d[s["dofs"]]) for s in self.sides) / len(self.sides)

    def temperature_rise(self, u):
        return None if u is None else sum(np.einsum("pn,pn->p", s["N"], u[s["nodes"]]) for s in self.sides) / len(self.sides)

    def start(self, rise, alpha_T):
        """A body that starts undeformed at a temperature, under its thermal stress."""
        if rise is not None:
            eps = np.zeros((self.count, 6))
            eps[:, :3] -= alpha_T * self.temperature_rise(rise)[:, None]
            self.stress = np.einsum("pab,pb->pa", self.material.elastic_tangent(self.state["gk"]), eps)

    def trial(self, run, step, v1, dt, still=False):
        """The points at the end of a step of the run whose displacement increment is step, from the
        run's committed v and temperature to v1 (None in a static step) and the trial temperature."""
        th = run.thermal
        eps1 = self.eps + self.strains(step)
        rates = (None, None) if v1 is None else (self.strains(run.v), self.strains(v1))
        path = StrainPath(self.eps, eps1, dt, *rates, self.temperature_rise(run.u), self.temperature_rise(run.u_trial),
                          th.alpha_T if th else 0.0, th.T0 if th else 0.0, still)
        stress, state, losses, stored = self.material.integrate(self.state, path, dt, self.substeps)
        self.pending = {"path": path, "dt": dt, "eps": eps1, "stress": stress, "own": state, "losses": losses,
                        "stored": stored, "state": self._with_fourier(run, state, dt)}

    def refine(self, run):
        """The acceptance of the pending update. True when some point was given more substeps, and
        trial must run again; a point that stays apart at the limit is counted in unresolved."""
        now, n = self.pending, self.substeps
        tol = run.s.get("substep_tolerance", SUBSTEP_TOLERANCE)
        limit = run.s.get("max_substeps", MAX_SUBSTEPS)
        _, state2, loss2, stored2 = self.material.integrate(self.state, now["path"], now["dt"], 2 * n)
        largest = {k: max(self.largest.get(k, 0.0), run._largest.get(k, 0.0)) for k in {*self.largest, *run._largest}}
        worst, seen = update_disagreement(self.state, (now["own"], now["losses"], now["stored"]),
                                          (state2, loss2, stored2), largest)
        again, substeps = next_substeps(n, worst, tol, limit)
        if not again:
            self.largest = seen
            bad = worst > tol
            if bad.any():
                self.unresolved = max(self.unresolved, float(worst[bad].max()))
                self.unresolved_points = max(self.unresolved_points, int(bad.sum()))
        self.used, self.substeps = n, substeps
        return again

    def commit(self):
        now, self.pending = self.pending, None
        self.state, self.eps, self.stress = now["state"], now["eps"], now["stress"]
        losses = now["losses"]
        self.slip = self.slip + losses["slip"]
        self.lost = self.lost + sum(losses[k] for k in LOSSES)
        self.defect_abs = self.defect_abs + losses["defect_abs"]
        self.negative_heat = max(self.negative_heat, float(-losses["sources"].min(initial=0.0)))

    def advance(self, run, step, v1, dt, still=False):
        """One whole step of points that feed nothing back to the equilibrium."""
        self.trial(run, step, v1, dt, still)
        while self.refine(run):
            self.trial(run, step, v1, dt, still)
        self.commit()

    def hold_still(self):
        """The motion is stopped: no rate, and no viscous stress."""
        self.stress = self.stress - self.material.viscous_stress(self.state)
        self.state = {**self.state, "rate": np.zeros_like(self.state["rate"])}

    def _with_fourier(self, run, state, dt):
        """The state with the Fourier entropy at the points, as conduction_entropy at a Gauss point."""
        th = run.thermal
        if th is None or th.k == 0:
            return state
        a, un, u1 = 0.5 - 0.5 / math.sqrt(3.0), run.u, run.u_trial

        def rate(u):
            g2 = sum((np.einsum("pni,pn->pi", s["G"], u[s["nodes"]]) ** 2).sum(axis=1) for s in self.sides) / len(self.sides)
            return th.k * g2 / (th.T0 + self.temperature_rise(u)) ** 2

        ds = 0.5 * dt * (rate((1 - a) * un + a * u1) + rate(a * un + (1 - a) * u1)) / th.rho0
        dc = ds if run.attribution == "vibration" else np.zeros_like(ds)
        return {**state, "sc": state["sc"] + dc, "sphys": state["sphys"] + ds,
                "gc": state["gc"] * np.exp(-self.material.p.alpha * dc)}


class Probe(MaterialPoints):
    """A material point named by its position, fixed in space whatever the mesh, traced through the
    run; it feeds nothing back to the equilibrium."""

    def __init__(self, model, mesh, point, material):
        self.point = np.asarray(point, float)
        X = mesh.nodes[mesh.elements]  # (e, 20, 3)
        size = float(np.ptp(mesh.nodes, axis=0).max())
        near = np.flatnonzero(np.all((X.min(axis=1) - 1e-9 * size <= self.point)
                                     & (self.point <= X.max(axis=1) + 1e-9 * size), axis=1))
        for e in near:
            xi = np.zeros(3)
            for _ in range(30):
                N, dN = hex20(xi)
                miss = self.point - N[0] @ X[e]
                xi = xi + np.linalg.solve(X[e].T @ dN[0], miss)
                if np.linalg.norm(miss) < 1e-12 * size:
                    break
            if np.all(np.abs(xi) <= 1 + 1e-9):
                super().__init__(mesh, material, [(np.array([e]), xi[None])])
                return
        raise ValueError(f"the point {tuple(float(v) for v in self.point)} is not inside the body")

    def read(self):
        sigma, st = self.stress[0], self.state
        return {"von_mises": float(von_mises(sigma[None])[0]), "stress_xx": float(sigma[0]),
                "phi_c": float(1 - st["gc"][0]), "phi_k": float(1 - st["gk"][0]),
                "s_c": float(st["sc"][0]), "s_k": float(st["sk"][0]), "s_phys": float(st["sphys"][0]),
                "microplastic_strain": math.sqrt(2 / 3) * float(self.slip[0]), "heat": float(self.lost[0])}


class FacePoints(MaterialPoints):
    """The 3 x 3 quadrature points of every section cell at a loaded station, as material points: a
    reference traction there transmits g_c of these points' own histories, g_c = exp(-alpha s_c),
    and needs no value extrapolated from the Gauss points inside the elements, which can leave
    (0, 1] where the field is localized. At an inner station the two elements that meet give the
    strain by their mean."""

    def __init__(self, mesh, material, k):
        m, last = len(mesh.section_cells), len(mesh.stations) - 1
        cells = np.repeat(np.arange(m), 9)
        face = np.tile(gauss_quad(3)[0], (m, 1))  # the points of Model.section_force, in its order

        def side(layer, zeta):
            return layer * m + cells, np.column_stack([face, np.full(len(face), zeta)])

        super().__init__(mesh, material, ([side(k, -1.0)] if k < last else []) + ([side(k - 1, 1.0)] if k > 0 else []))

    def gc(self):
        """g_c (cells, 9) of the pending update, or of the committed state when none is pending."""
        return (self.state if self.pending is None else self.pending["state"])["gc"].reshape(-1, 9)


def layer_stiffness(support):
    """(normal, shear) stiffness per unit area, Pa/m, of an elastic attachment layer: E/t and G/t of a
    layer of thickness t bonded to the end of the beam and to a rigid base behind it."""
    t, E, nu = float(support["thickness"]), float(support["E"]), float(support["nu"])
    if not (t > 0 and E > 0 and -1 < nu < 0.5):
        raise ValueError("an attachment layer needs a positive thickness, a positive E and -1 < nu < 0.5")
    return E / t, E / (2 * (1 + nu)) / t


def layer_base(mesh, support):
    """x of the rigid base behind an attachment layer meshed in elements of its own: the end of the
    mesh one thickness beyond the end of the beam the layer is bonded to."""
    x, t = float(support["x"]), float(support["thickness"])
    ends = (mesh.stations[0], mesh.stations[-1])
    for base in (x - t, x + t):
        if any(abs(base - e) <= 1e-9 * max(abs(e), t) for e in ends):
            return base
    raise ValueError("a meshed attachment layer lies between an end of the beam and its base, at an end of the mesh")


def support_dofs(mesh, supports):
    """Constrained degrees of freedom and, per support, the dofs whose reactions it carries (none
    for an attachment layer of springs, which holds the section through them and not by its nodes;
    the base of a meshed layer, which holds the layer's far face)."""
    groups = []
    for s in supports:
        k = mesh.station_index(s["x"])
        nodes = mesh.station_nodes(k)
        kind = s["type"]
        if kind == "fixed":
            dofs = (3 * nodes[:, None] + np.arange(3)).ravel()
        elif kind in ("pinned", "roller"):
            dofs = (3 * nodes[:, None] + np.array([1, 2])).ravel()
            if kind == "pinned":
                dofs = np.append(dofs, 3 * mesh.centre_node(k))
        elif kind == "layer" and s.get("meshed"):
            nodes = mesh.station_nodes(mesh.station_index(layer_base(mesh, s)))
            dofs = (3 * nodes[:, None] + np.arange(3)).ravel()
        elif kind == "layer":
            if k not in (0, len(mesh.stations) - 1):
                raise ValueError("an attachment layer sits on an end of the beam")
            dofs = np.zeros(0, int)
        else:
            raise ValueError(f"unknown support type {kind!r}")
        groups.append(dofs)
    fixed = np.unique(np.concatenate(groups)) if groups else np.zeros(0, int)
    return fixed, groups


class Problem:
    def __init__(self, mesh, params, supports, loads, thermal=None):
        self.mesh = mesh
        self.params = params
        self.material = SteelPoint(params)
        self.model = Model(mesh, params.rho0)
        self.props = mesh.section.properties()
        self.loads = LoadSet(self.model, loads, self.props, params.rho0)
        self.fixed, self.support_groups = support_dofs(mesh, supports)
        self.free = np.setdiff1d(np.arange(self.model.ndof), self.fixed)
        self.supports = supports
        # attachment layers: per support, the springs between its section and the rigid base (None: held nodes)
        self.layers = [self.model.section_stiffness(mesh.station_index(s["x"]), *layer_stiffness(s))
                       if s["type"] == "layer" and not s.get("meshed") else None for s in supports]
        held = [K for K in self.layers if K is not None]
        self.springs = sum(held[1:], held[0]) if held else None
        # an attachment layer meshed in elements of its own: elastic and lossless there (MeshedLayer);
        # the specimen is the rest, and the reports of stress, volume and state indices are over it
        x = self.model.points.reshape(-1, 3)[:, 0]
        self.in_layer = np.zeros(self.model.gauss_count, bool)
        self.layer_spans = []  # (x from, x to) of each meshed layer
        C = np.zeros((self.model.gauss_count, 6, 6))
        for s in supports:
            if s["type"] == "layer" and s.get("meshed"):
                layer_stiffness(s)  # checks its values
                base = layer_base(mesh, s)
                self.layer_spans.append((min(base, s["x"]), max(base, s["x"])))
                inside = (x < s["x"]) if base < s["x"] else (x > s["x"])
                self.in_layer |= inside
                C[inside] = isotropic_stiffness(float(s["E"]), float(s["nu"]))
        if self.in_layer.any() and params.thermal.enabled:
            raise ValueError("a meshed attachment layer is not available with the temperature field")
        self.specimen = ~self.in_layer
        self.gauss_material = MeshedLayer(self.material, self.in_layer, C) if self.in_layer.any() else self.material
        self.thermal = thermal or {"surfaces": "insulated"}  # the outer surfaces, when T is solved


class Run:
    """One analysis: the committed fields, the history it records and the Newton loop."""

    def __init__(self, problem, settings, monitor=None, progress=None, probes=None):
        self.pb = problem
        self.s = settings
        model = problem.model
        self.progress = progress
        n = model.ndof
        self.d, self.v, self.a = np.zeros(n), np.zeros(n), np.zeros(n)
        self.state = problem.material.initial_state(model.gauss_count)
        self.eps = np.zeros((model.gauss_count, 6))
        self.stress = np.zeros((model.gauss_count, 6))
        self.fext = np.zeros(n)
        self.stored = np.zeros(model.gauss_count)
        self.losses = {k: 0.0 for k in LOSSES}
        self.beyond = 0.0  # work along the resolved path inside the steps beyond their endpoint quadrature
        self.material_defect = 0.0  # sum of the absolute substep work defects, JMPS Eq. (64)
        self.peak_stress = np.zeros(model.gauss_count)  # the largest von Mises stress at each point so far
        self.layer_peak = 0.0  # the largest von Mises stress in a meshed layer, elastic by assumption
        self.negative_heat = 0.0  # the most negative heat any source has admitted at a point in a step, J/m^3
        self.loss_density = np.zeros(model.gauss_count)  # the energy each point has dissipated, J/m^3
        self.source_names = source_names(problem.params)  # every physical source apart, Eq. (8)
        self.sources = np.zeros(len(self.source_names))  # the heat of each over the body, J
        self.source_entropy = np.zeros(len(self.source_names))  # its entropy int Q / T_mid, J/K
        self.slip = np.zeros(model.gauss_count)  # the microplastic strain each point has walked, int |dp|
        # the end zones: within one section size of a support that holds its nodes, whose idealized edge makes
        # the stress singular (Saint-Venant): the loss beyond them is the body's, independent of that edge.
        # An attachment layer has no such edge, and no end zone
        span = np.ptp(problem.mesh.nodes, axis=0)
        x = model.points.reshape(-1, 3)[:, 0]
        self.end_zone = max(span[1], span[2])
        self.near_support = np.zeros(model.gauss_count, bool)
        for sup in problem.supports:
            if sup["type"] != "layer":
                self.near_support |= np.abs(x - sup["x"]) <= self.end_zone
        self.substeps = np.ones(model.gauss_count, dtype=int)  # material substeps at each point
        self.substep_check = {}  # the last step's substep acceptance, for the history
        self.unresolved, self.unresolved_points = 0.0, 0  # disagreement left at the substep limit, and where
        self._largest = {}  # the largest change of each quantity at a point in one step so far
        self.work = 0.0
        self.J_ref, self.J_tr = np.zeros(3), np.zeros(3)
        self._last_ref, self._last_trans = np.zeros(3), np.zeros(3)
        self.baseline = None  # kinetic plus stored energy when the record starts
        self.monitor = problem.mesh.nearest_node(monitor) if monitor is not None else None
        self.lu, self.lu_key = None, None
        self.newton_iterations = 0
        self._largest_force = 0.0  # the largest force scale of a step so far
        self.newton_last = {}  # iterations and achieved residual / force scale of the last step
        self.factorizations = 0
        self.thermal = None
        self.u = self.u_base = self.uq = None  # temperature rise at the nodes, its baseline, at Gauss points
        if problem.params.thermal.enabled:
            self.thermal = ThermalField(model, problem.params, problem.thermal)
            rise = problem.thermal.get("initial_rise")  # T - T0 at every node, K; none: uniform T0
            self.u = np.zeros(len(problem.mesh.nodes)) if rise is None else np.array(rise, float)
            self.uq = self.thermal.gauss(self.u)
            if rise is not None:  # the body starts undeformed at this temperature, under its thermal stress
                eps, gk = self._mech(self.eps, self.uq), self.state["gk"]
                self.stress = np.einsum("pab,pb->pa", problem.material.elastic_tangent(gk), eps)
                f = problem.params.active_fraction(1 - gk) if problem.params.micro.enabled else np.ones(len(gk))
                self.stored = gk * problem.material._free_energy(
                    mandel_strain(eps), self.state["xi"], self.state["zeta"], self.state["pbar"], f)
            if problem.thermal.get("fourier_to_phi_c", "unresolved") not in ("unresolved", "vibration"):
                raise ValueError("fourier_to_phi_c is 'unresolved' or 'vibration'")
        self.su = np.zeros(model.gauss_count)  # Fourier entropy of unresolved origin, J/(kg K)
        self.probes = [Probe(model, problem.mesh, point, problem.material) for point in (probes or [])]
        for probe in self.probes:  # a traced point is the steel's: none in a meshed layer
            if any(lo < probe.point[0] < hi for lo, hi in problem.layer_spans):
                raise ValueError(f"the traced point at x = {probe.point[0]:.6g} m lies in the meshed attachment layer, "
                                 f"which is not the steel")
        for probe in self.probes:  # interior material points traced
            probe.start(problem.thermal.get("initial_rise") if self.thermal else None,
                        self.thermal.alpha_T if self.thermal else 0.0)
        self.faces = {k: FacePoints(problem.mesh, problem.material, k) for k in problem.loads.reference_faces}
        for face in self.faces.values():  # the points of the faces a reference load acts on
            face.start(problem.thermal.get("initial_rise") if self.thermal else None,
                       self.thermal.alpha_T if self.thermal else 0.0)
        self.attribution = "unresolved"  # where the Fourier entropy of the current steps goes
        self.attribution_why = "no origin was declared for the temperature gradients"
        self.u_trial, self.uq_trial = self.u, self.uq
        self._reset_heat()
        self.yield_check = None  # largest end-of-step |X| / (sqrt(2/3) sigma_y) of the last step
        self.pinning_check = None  # largest end-of-step pinning drive / r(gk) inside the ball, last step
        self.audit = None  # the impulse audit of spec Eq. (16) for the last dynamic step
        self.preparation = None  # totals of the preparation before a release, kept apart from the run's
        self.applied_impulse = None  # each load's exact impulse against the one the integrator applied
        self.history = []
        self.peak = None

    def _reset_heat(self):
        self.heat = {"generated": 0.0, "surroundings": 0.0}
        self.caloric = 0.0  # int 9 alpha_T^2 gk K0 T dT dV: the constant-stress part of the heat content
        self.state_entropy = 0.0  # change of the body's entropy
        self.entropy_out = 0.0  # entropy given to the surroundings with the heat, int int h (T - T0) / T dA dt
        self.reaction_heat = self.chemical_work = 0.0  # Q_chi, and what the external reservoir supplied
        self._chemical0 = None  # the chemical energy stored when the record starts
        self._coupling0 = self._sphys0 = None
        self.exchange = 0.0  # mechanical energy turned into heat through the thermal strain
        self.conduction = 0.0  # int int k_h |grad T|^2 / T dV dt: the conduction loss
        self.fourier = 0.0  # int rho0 s_q dV: the Fourier entropy, J/K
        self.fourier_within = 0.0  # of which from the change of the gradient inside the steps
        self._heat_now = None
        self._u_rate = None  # the last step's temperature rate, to start the next step's rounds
        if self.u is not None:
            self.u_base = self.u.copy()

    # ------------------------------------------------------------------ temperature

    @property
    def T(self):
        """Nodal temperatures, K (None when the analysis is isothermal)."""
        return None if self.u is None else self.thermal.T0 + self.u

    def _temperature(self, uq):
        return None if uq is None else self.thermal.T0 + uq

    def _mech(self, eps, uq):
        """Mechanical strain: the thermal strain alpha_T (T - T0) I taken off (manuscript Eq. 14)."""
        if uq is None:
            return eps
        out = eps.copy()
        out[:, :3] -= (self.thermal.alpha_T * uq)[:, None]
        return out

    def _tangent(self, eps_n, eps, rate, dt, rate_factor):
        mid = None if self.uq is None else 0.5 * (self.uq + self.uq_trial)  # T_mid, as the update uses
        return self.pb.gauss_material.tangent(self.state, self._mech(eps_n, self.uq), self._mech(eps, self.uq_trial),
                                        rate, dt, rate_factor, temperature=self._temperature(mid))

    def _heat(self, trial, eps_n):
        """The step's heat at every Gauss point, J/m^3 (spec Eq. 27): every mechanical loss plus the
        reversible thermoelastic source -3 T alpha_T K0 d(gk theta')/dt of spec Section 10, at the step's
        mean temperature T. (Linearised about T0 it would return over a cycle exactly the heat it
        took, and the mechanical energy lost to thermoelastic damping would appear nowhere.)"""
        eps, state, losses = trial[0], trial[3], trial[4]
        th, K0 = self.thermal, self.pb.params.K0
        gk0, gk1 = self.state["gk"], state["gk"]
        theta = 0.5 * (self._mech(eps_n, self.uq)[:, :3].sum(axis=1) + self._mech(eps, self.uq_trial)[:, :3].sum(axis=1))
        reversible = 3 * th.alpha_T * K0 * (th.T0 + 0.5 * (self.uq + self.uq_trial)) * (
            -0.5 * (gk0 + gk1) * (eps[:, :3].sum(axis=1) - eps_n[:, :3].sum(axis=1)) + theta * (gk0 - gk1))
        return sum(losses[k] for k in LOSSES) + losses["reaction"] + reversible

    def _coupled(self, solve, d0, eps_n, dt):
        """The step's displacement from solve(d0) -> (d, packed). With the temperature field on, the
        heat equation and the displacement are solved in turn until the temperature settles: the
        coupling is weak in steel (each round shrinks the change some 500 times), so a few rounds
        suffice, and the settled pair solves both. The first round starts from the last step's
        temperature rate. The heat balance holds exactly whatever the rounds, since the field
        always takes the heat that produced it."""
        if self.thermal is None:
            return solve(d0)
        rate = self._u_rate if self._u_rate is not None else 0.0
        self.u_trial = self.u + rate * dt
        self.uq_trial = self.thermal.gauss(self.u_trial)
        d = d0
        for _ in range(30):
            d, packed = solve(d)
            heat = self._heat(packed[0], eps_n)
            u_new = self.thermal.step(self.u, heat, dt)
            change = np.abs(u_new - self.u_trial).max()
            tolerance = 1e-6 * np.abs(u_new - self.u).max() + 1e-12 * self.thermal.T0
            self.u_trial, self.uq_trial = u_new, self.thermal.gauss(u_new)
            if change <= tolerance:
                self._heat_now = heat
                self._u_rate = (u_new - self.u) / dt
                return d, packed
        raise SolverError("the temperature and the displacement did not settle together; try a smaller time step")

    def _solve(self, newton, y0, eps_n, dt):
        """The step's equilibrium with the material's substeps held fixed through the iterations,
        then the substep check of JMPS Section 8.4 at the solution; where it fails, those points
        take more substeps and the step is solved again from where it stood."""
        for _ in range(16):
            y, packed = self._coupled(newton, y0, eps_n, dt)
            if not self._refine(packed[0], dt):
                return y, packed
            y0 = y
        raise SolverError("the material substeps did not settle; try a smaller time step")

    def _refine(self, trial, dt):
        """The acceptance of JMPS Section 8.4 (update_disagreement) at every Gauss point, and at the
        points of the loaded faces. True when some point was given more substeps."""
        n = self.substeps
        tol = self.s.get("substep_tolerance", SUBSTEP_TOLERANCE)
        _, state2, loss2, stored2 = self.pb.gauss_material.integrate(self.state, self._path, dt, 2 * n)
        own = {**trial[3], **self._entropies}  # the material's entropies alone, not the Fourier entropy
        worst, seen = update_disagreement(self.state, (own, trial[4], trial[5]), (state2, loss2, stored2), self._largest)
        self.substep_check = {"substeps_max": int(n.max()), "substeps_refined": int((n > 1).sum()),
                              "substep_disagreement": float(worst.max())}
        body, substeps = next_substeps(n, worst, tol, self.s.get("max_substeps", MAX_SUBSTEPS))
        more = {k: face.refine(self) for k, face in self.faces.items()}
        again = body or any(more.values())
        self.substeps = n if again and not body else substeps
        for k, face in self.faces.items():
            if again and not more[k]:  # the step is solved again: these points keep the substeps they passed with
                face.substeps = face.used
        if not again:
            self._largest = seen
            bad = worst > tol
            if np.any(bad):
                self.unresolved = max(self.unresolved, float(worst[bad].max()))
                self.unresolved_points = max(self.unresolved_points, int(bad.sum()))
        return again

    # ------------------------------------------------------------------ linear algebra

    def _factor(self, K):
        try:
            lu = spla.splu(K[self.pb.free][:, self.pb.free].tocsc())
            pivots = np.abs(lu.U.diagonal())
            if not pivots.min() > 1e-11 * pivots.max():
                raise RuntimeError("near-zero pivot")
        except RuntimeError as exc:
            raise SolverError("the stiffness matrix is singular: the supports do not hold the beam against "
                              "rigid motion (a static analysis needs a fixed support, or a pinned support "
                              "and a second pinned or roller support)") from exc
        self.factorizations += 1
        return lu

    def _trial(self, step, v, eps_n, dt, still=False):
        """The material at the end of a step whose displacement increment is step (ndof,). The strain
        is built from the increment, eps_n + B step, never from the total displacement: in a slender
        body or a very short step the increment is far smaller than the displacement, and B d would
        lose its digits to rounding (eps |d| / h against the strain itself)."""
        model, mat = self.pb.model, self.pb.gauss_material
        eps = eps_n + model.strains(step)
        if still:  # loaded infinitely slowly: no viscous stress
            rate = np.zeros_like(eps)
        else:
            rate = model.strains(v) if v is not None else (eps - eps_n) / dt
        th = self.thermal
        self._path = StrainPath(eps_n, eps, dt, self._rate_n if v is not None else None,
                                rate if v is not None else None, self.uq, self.uq_trial,
                                th.alpha_T if th else 0.0, th.T0 if th else 0.0, still)
        stress, state, losses, stored = mat.integrate(self.state, self._path, dt, self.substeps)
        self._entropies = {k: state[k] for k in ("sphys", "sc", "sk")}  # the material's own, for _refine
        if self.thermal is not None:  # the Fourier entropy of the trial temperatures, spec Eq. (11)
            ds = self.thermal.conduction_entropy(self.u, self.u_trial, dt)
            dc = ds if self.attribution == "vibration" else np.zeros_like(ds)
            state = {**state, "sc": state["sc"] + dc, "sphys": state["sphys"] + ds,
                     "gc": state["gc"] * np.exp(-mat.p.alpha * dc)}
        for face in self.faces.values():
            face.trial(self, step, v, dt, still)
        return eps, rate, stress, state, losses, stored, self._internal(stress, self.d + step)

    def _internal(self, stress, d):
        """f_int: the stress of the beam and the springs of an attachment layer."""
        f = self.pb.model.internal_force(stress)
        return f if self.pb.springs is None else f + self.pb.springs @ d

    def _tangent_matrix(self, D):
        K = self.pb.model.stiffness(D)
        return K if self.pb.springs is None else K + self.pb.springs

    def _rounding(self, step, vel, acc, fext):
        """The size of the terms the residual of a step is summed from, at every dof: |K| |strain|
        through the unrelaxed stiffness, the viscous stress of the rate, |M| |a| and the load. A
        residual within a few eps of it is as small as double precision can make it."""
        model, p = self.pb.model, self.pb.params
        gk = self.state["gk"]
        strain = model.magnitudes(step) + np.abs(self.eps)
        if self.uq_trial is not None:
            strain[:, :3] += self.thermal.alpha_T * np.abs(self.uq_trial)[:, None]
        size = np.einsum("pab,pb->pa", np.abs(self.pb.gauss_material.elastic_tangent(gk)), strain)
        if vel is not None and p.eta_lattice + p.eta_eddy > 0:
            size += (2 * (p.eta_lattice + p.eta_eddy) * gk)[:, None] * model.magnitudes(vel)
        r = model.force_magnitudes(size) + np.abs(fext)
        if self.pb.springs is not None:
            r += abs(self.pb.springs) @ (np.abs(self.d) + np.abs(step))
        if acc is not None:
            r += abs(model.M) @ np.abs(acc)
        return r

    def _newton(self, d0, residual, matrix, dt, key):
        """Solve R(y) = 0 on the free dofs, from y0 = d0, for the step's unknown y (the displacement
        increment of a static step, the Newmark corrector d - d_pred of a dynamic one). A step is
        accepted when the force residual meets tol times the force scale, or, in a body so slender
        or a step so short that rounding holds the residual above that, when the residual is
        within ROUNDING_ACCEPT eps of the size of the terms it is summed from (a backward error at
        machine precision: the step then solves equations that differ from the true ones only in
        the last digits of their terms). The full equilibrium residual of the accepted state (not a
        correction: M a + f_int - f_ext on the free dofs, in N), its ratio to the force scale, the
        iterations and which test stopped the step are kept for the history. residual(y) -> (R, trial, scale, rounding), with
        rounding() the term sizes; matrix(y, trial) -> K_eff."""
        free = self.pb.free
        d = d0.copy()
        full = self.s.get("tangent", "modified") == "full"
        tol = self.s.get("tolerance", 1e-8)
        max_iter = self.s.get("max_iterations", 40)
        depth = self.s.get("anderson", 4)  # Anderson acceleration of the reused-tangent iteration
        previous = np.inf
        for attempt in range(2):
            d = d0.copy()
            xs, fs = [], []
            for it in range(max_iter):
                R, trial, reference, rounding = residual(d)
                norm = np.linalg.norm(R[free])
                stop = None
                if norm <= tol * reference or reference == 0:
                    stop = 0
                elif norm <= 1e4 * tol * max(reference, self._largest_force):  # a body coasting free has no force left
                    floor = np.finfo(float).eps * np.abs(rounding()[free]).max()
                    if np.abs(R[free]).max() <= ROUNDING_ACCEPT * floor:
                        stop = 1
                if stop is not None:
                    self._largest_force = max(self._largest_force, reference)
                    self.newton_iterations += it
                    self.newton_last = {"newton_iterations": it,
                                        "newton_residual": norm / reference if reference else 0.0,
                                        "newton_force_residual": norm, "newton_force_scale": reference,
                                        "newton_at_rounding": stop}
                    return d, trial
                stale = self.lu is None or self.lu_key != key or full or it >= 8 or norm > previous
                if stale:
                    self.lu = self._factor(matrix(d, trial))
                    self.lu_key = key
                    xs, fs = [], []  # a new matrix is a new fixed-point map
                previous = norm
                x = d[free]
                f = -self.lu.solve(R[free])
                xs.append(x.copy())
                fs.append(f)
                if depth and len(fs) > 1:
                    xs, fs = xs[-(depth + 1):], fs[-(depth + 1):]
                    dF = np.column_stack([b - a for a, b in zip(fs[:-1], fs[1:])])
                    dX = np.column_stack([b - a for a, b in zip(xs[:-1], xs[1:])])
                    g = np.linalg.lstsq(dF, f, rcond=None)[0]
                    d[free] = x + f - (dX + dF) @ g
                else:
                    d[free] = x + f
            full = True  # try once more with a fresh tangent at every iteration
            previous = np.inf
        raise SolverError(f"Newton did not converge in {max_iter} iterations: the force residual stopped at "
                          f"{norm:.3e} N against a force scale of {reference:.3e} N (a ratio of "
                          f"{norm / reference:.2e}, tolerance {tol:.0e}); try a smaller time step")

    # ------------------------------------------------------------------ bookkeeping

    def _commit(self, t, d, v, a, trial, fext, ref, trans, dt):
        eps, rate, stress, state, losses, stored, fint = trial
        model = self.pb.model
        for probe in self.probes:  # before the run's own d, v and temperature move on
            probe.advance(self, d - self.d, v if self._path.rate1 is not None else None, dt, self._path.still)
        for face in self.faces.values():
            face.commit()
        self.work += float((d - self.d) @ (0.5 * (self.fext + fext)))
        for k in LOSSES:
            self.losses[k] += model.volume_integral(losses[k])
            self.loss_density += losses[k]
        w = model.w.reshape(-1)
        self.sources += w @ losses["sources"]
        self.source_entropy += w @ losses["source_entropy"]
        self.slip += losses["slip"]
        self.negative_heat = max(self.negative_heat, float(-losses["sources"].min(initial=0.0)))
        vm = von_mises(stress)
        self.peak_stress = np.maximum(self.peak_stress, np.where(self.pb.specimen, vm, 0.0))
        if self.pb.in_layer.any():
            self.layer_peak = max(self.layer_peak, float(vm[self.pb.in_layer].max()))
        # the step's endpoint (trapezoid) work at each point, which the structure delivers, against the
        # work along the resolved path inside the step, which the material's heat and storage account for
        step_work = 0.5 * np.einsum("pi,pi->p", self.stress + stress,
                                    self._mech(eps, self.uq_trial) - self._mech(self.eps, self.uq))
        self.beyond += model.volume_integral(losses["work"] - step_work)
        self.material_defect += model.volume_integral(losses["defect_abs"])
        self.reaction_heat += model.volume_integral(losses["reaction"])
        self.chemical_work += model.volume_integral(losses["chemical_work"])
        if "yield_ratio" in losses:
            self.yield_check = float(losses["yield_ratio"].max())
        if "pinning_ratio" in losses:
            self.pinning_check = float(losses["pinning_ratio"].max())
        if self.thermal is not None:
            th, p = self.thermal, self.pb.params
            gk = 0.5 * (self.state["gk"] + state["gk"])
            theta = 0.5 * (self._mech(self.eps, self.uq)[:, :3].sum(axis=1)
                           + self._mech(eps, self.uq_trial)[:, :3].sum(axis=1))
            # sigma : eps' = Psi' + losses + 3 alpha_T gk K0 theta T': the last term leaves the mechanics
            self.exchange += model.volume_integral(3 * th.alpha_T * p.K0 * gk * theta * (self.uq_trial - self.uq))
            T_mid, du = th.T0 + 0.5 * (self.uq + self.uq_trial), self.uq_trial - self.uq
            theta0 = self._mech(self.eps, self.uq)[:, :3].sum(axis=1)
            theta1 = self._mech(eps, self.uq_trial)[:, :3].sum(axis=1)
            swell = 9 * th.alpha_T ** 2 * p.K0 * gk * du
            self.caloric += model.volume_integral(swell * T_mid)
            self.state_entropy += model.volume_integral(
                p.rho0 * p.thermal.specific_heat * np.log1p(du / (th.T0 + self.uq)) + swell
                + 3 * th.alpha_T * p.K0 * (state["gk"] * theta1 - self.state["gk"] * theta0))
            self.entropy_out += th.entropy_to_surroundings(self.u, self.u_trial, dt)
            self.heat["generated"] += model.volume_integral(self._heat_now)
            self.heat["surroundings"] += th.to_surroundings(self.u, self.u_trial, dt)
            ds = th.conduction_entropy(self.u, self.u_trial, dt)
            self.conduction += model.volume_integral(p.rho0 * ds * (th.T0 + 0.5 * (self.uq + self.uq_trial)))
            self.fourier += model.volume_integral(p.rho0 * ds)
            if self.attribution == "unresolved":
                self.su = self.su + ds
            self.fourier_within += model.volume_integral(p.rho0 * th.conduction_within_step(self.u, self.u_trial, dt))
            self.u, self.uq = self.u_trial, self.uq_trial
        self.J_ref += 0.5 * dt * (self._last_ref + ref)
        self.J_tr += 0.5 * dt * (self._last_trans + trans)
        self._last_ref, self._last_trans = ref, trans
        self.d, self.v, self.a = d, v, a
        self.state, self.eps, self.stress, self.stored, self.fext = state, eps, stress, stored, fext
        self._record(t, fint)

    def _mean(self, values):
        """The volume mean over the specimen: the whole body, or the body without a meshed layer."""
        model, inside = self.pb.model, self.pb.in_layer
        if not inside.any():
            return model.volume_mean(values)
        return model.volume_integral(np.where(inside, 0.0, values)) / model.volume_integral(1.0 - inside)

    def _record(self, t, fint):
        pb, model = self.pb, self.pb.model
        inertia = model.M @ self.a
        reaction = fint + inertia - self.fext
        kinetic = 0.5 * float(self.v @ (model.M @ self.v))
        held = 0.5 * float(self.d @ (pb.springs @ self.d)) if pb.springs is not None else 0.0
        meshed = pb.in_layer.any()
        if meshed:  # the elastic energy of a meshed layer, which is in the stored energy already
            held = model.volume_integral(np.where(pb.in_layer, self.stored, 0.0))
        stored = model.volume_integral(self.stored) + (0.0 if meshed else held)
        lost = sum(self.losses.values())
        if self.baseline is None:
            self.baseline = kinetic + stored
        momentum = (model.M @ self.v).reshape(-1, 3).sum(axis=0)
        row = {
            "time": t,
            "kinetic": kinetic, "stored": stored, "work": self.work, "lost": lost,
            **({"stored_in_supports": held} if pb.springs is not None or meshed else {}),  # of stored: elastic, no loss
            # Eq. (18) with the heat of the resolved path; of it, the path's work beyond the steps'
            # endpoint quadrature (shrinks with the step) and the material's own defect, Eq. (64)
            "energy_defect": kinetic + stored - self.baseline - self.work + lost + self.exchange,
            "path_work_beyond_steps": self.beyond,
            "material_work_defect": self.material_defect,
            **self.substep_check,
            **{f"loss_{k}": v for k, v in self.losses.items()},
            "phi_c_max": float(1 - self.state["gc"].min()), "phi_c_mean": 1 - self._mean(self.state["gc"]),
            "phi_k_max": float(1 - self.state["gk"].min()), "phi_k_mean": 1 - self._mean(self.state["gk"]),
            "entropy_generated": model.volume_integral(self.pb.params.rho0 * self.state["sphys"]),
            "entropy_c": model.volume_integral(self.pb.params.rho0 * self.state["sc"]),
            "entropy_k": model.volume_integral(self.pb.params.rho0 * self.state["sk"]),
            **{f"heat_{name}": value for name, value in zip(_slugs(self.source_names), self.sources)},
            **{f"entropy_from_{name}": value for name, value in zip(_slugs(self.source_names), self.source_entropy)},
            "microplastic_strain_max": math.sqrt(2 / 3) * float(self.slip.max()),
            "volume_microplastic": model.volume_integral((self.slip > 0) * 1.0),
            "von_mises_max": float(von_mises(self.stress)[pb.specimen].max()),
            "lost_beyond_end_zones": model.volume_integral(np.where(self.near_support, 0.0, self.loss_density)),
            "volume_above_yield": model.volume_integral((self.peak_stress > self.pb.params.macro_yield) * 1.0),
            **({"yield_check": self.yield_check} if self.yield_check is not None else {}),
            **({"pinning_check": self.pinning_check} if self.pinning_check is not None else {}),
            **(self.audit or {}),
            **self.newton_last,
            "momentum_x": momentum[0], "momentum_y": momentum[1], "momentum_z": momentum[2],
            "J_ref_x": self.J_ref[0], "J_ref_y": self.J_ref[1], "J_ref_z": self.J_ref[2],
            "J_tr_x": self.J_tr[0], "J_tr_y": self.J_tr[1], "J_tr_z": self.J_tr[2],
        }
        chemical = 0.0
        if self._reacts():
            p = self.pb.params
            psi = model.volume_integral(p.reaction.stored(self.state["chi"])) if p.reaction.enabled else 0.0
            if self._chemical0 is None:
                self._chemical0 = psi
            chemical = psi - self._chemical0
            row.update({"chemical_work": self.chemical_work, "chemical_stored": chemical,
                        "reaction_heat": self.reaction_heat,
                        "chemical_defect": self.chemical_work - chemical - self.reaction_heat,
                        "reaction_progress_mean": model.volume_mean(self.state["chi"]),
                        "reaction_progress_max": float(self.state["chi"].max())})
        if self.thermal is not None:
            heat = self.thermal.stored(self.u, self.u_base)
            T0 = self.thermal.T0
            row.update({"T_min": T0 + float(self.u.min()), "T_max": T0 + float(self.u.max()),
                        "T_mean": T0 + model.volume_mean(self.uq),
                        "heat_generated": self.heat["generated"], "heat_to_surroundings": self.heat["surroundings"],
                        "heat_stored": heat, "heat_defect": heat - self.heat["generated"] + self.heat["surroundings"],
                        "thermoelastic_exchange": self.exchange, "conduction_loss": self.conduction,
                        "fourier_entropy": self.fourier, "fourier_entropy_within_steps": self.fourier_within})
            p, th, gk = self.pb.params, self.thermal, self.state["gk"]
            theta = self._mech(self.eps, self.uq)[:, :3].sum(axis=1)
            coupling = model.volume_integral(3 * th.alpha_T * p.K0 * gk * theta * (T0 + self.uq))
            if self._coupling0 is None:
                self._coupling0, self._sphys0 = coupling, row["entropy_generated"]
            # internal energy U = stored + T (3 alpha_T gk K0 theta) + heat content; the first law of the
            # whole body is kinetic + U + chemical energy + heat to the surroundings = mechanical work +
            # chemical work, with no loss term left
            recoverable = coupling - self._coupling0 + self.caloric
            produced = row["entropy_generated"] - self._sphys0
            upper = self.state["gc"] * np.exp(-p.alpha * self.su)
            row.update({"coupling_energy": recoverable,
                        "first_law_defect": kinetic + stored - self.baseline + recoverable + heat
                        + self.heat["surroundings"] + chemical - self.work - self.chemical_work,
                        "entropy_state": self.state_entropy, "entropy_to_surroundings": self.entropy_out,
                        "entropy_defect": self.state_entropy - produced + self.entropy_out,
                        "fourier_unresolved": model.volume_integral(p.rho0 * self.su),
                        "phi_c_upper_max": float(1 - upper.min()), "phi_c_upper_mean": 1 - model.volume_mean(upper)})
        for i, dofs in enumerate(pb.support_groups):
            r = np.zeros(model.ndof)
            if pb.layers[i] is not None:  # the force of the layer on the beam
                r = -(pb.layers[i] @ self.d)
            r[dofs] = reaction[dofs]
            total = r.reshape(-1, 3).sum(axis=0)
            row.update({f"support{i + 1}_Fx": total[0], f"support{i + 1}_Fy": total[1], f"support{i + 1}_Fz": total[2]})
        for i, probe in enumerate(self.probes, 1):
            row.update({f"probe{i}_{k}": v for k, v in probe.read().items()})
        if self.monitor is not None:
            u = self.d[3 * self.monitor:3 * self.monitor + 3]
            row.update({"ux": u[0], "uy": u[1], "uz": u[2]})
            size = float(np.linalg.norm(u))
            if self.peak is None or size > self.peak["size"]:
                self.peak = {"size": size, "time": t, "d": self.d.copy(), "fields": self.fields(), "T": self.T}
        self.history.append(row)

    def fields(self):
        model = self.pb.model
        return {
            "von_mises": model.element_average(von_mises(self.stress)),
            "phi_c": 1 - model.element_average(self.state["gc"]),
            "phi_k": 1 - model.element_average(self.state["gk"]),
            **({"temperature": self.thermal.T0 + model.element_average(self.uq)} if self.thermal else {}),
        }

    def _reacts(self):
        return self.pb.params.reaction.enabled or self.pb.params.reaction_power > 0

    def _attribute(self):
        """Where the Fourier entropy of the dynamic steps goes, decided once at their start."""
        if self.thermal is None or self.pb.thermal.get("fourier_to_phi_c", "unresolved") != "vibration":
            return
        if float(np.ptp(self.u)) > 1e-9 * self.thermal.T0:
            self.attribution_why = ("'vibration' was asked for, but the dynamic steps start from a non-uniform "
                                    "temperature, whose gradient the vibration did not make")
        elif self._reacts():
            self.attribution_why = "'vibration' was asked for, but the structural reaction is an independent heat source"
        else:
            self.attribution = "vibration"
            self.attribution_why = ("declared by the user; the dynamic steps start at a uniform temperature with no "
                                    "independent heat source, so every gradient comes from the motion")

    def _tell(self, step, steps, t):
        if self.progress and (step == steps or step % max(1, steps // 10) == 0):
            self.progress(f"  step {step}/{steps}, t = {t:.6g} s")

    def _impulse_audit(self, v1, fext1, fint1, gc1, dt, gamma):
        """Spec Eq. (16) over the step just solved, before it is committed.

        Nodes: Delta(M d') against the Newmark quadrature dt [(1 - gamma) F_n + gamma F_n+1] of
        F = f_ext - f_int on the free dofs (the support reactions balance the constrained ones),
        relative to the step's impulse. Points: pi0_q = rho0 N_q d' / gc_q at both ends of the
        step, the identity Delta(gc pi0) = mean(gc) Delta(pi0) - mean(pi0) Delta(Phi_c), and the
        volume integral of gc pi0 against the nodal momentum sum M d'."""
        pb, model = self.pb, self.pb.model
        free = pb.free
        F1 = (fext1 - fint1)[free]
        dh = (model.M @ (v1 - self.v))[free]
        quad = dt * ((1 - gamma) * self._F + gamma * F1)
        size = max(np.linalg.norm(dh), np.linalg.norm(quad))
        nodal = float(np.linalg.norm(dh - quad) / size) if size > 0 else 0.0
        self._F = F1
        rho, gc0 = pb.params.rho0, self.state["gc"]
        pi0, pi1 = rho * model.at_gauss(self.v) / gc0[:, None], rho * model.at_gauss(v1) / gc1[:, None]
        change = gc1[:, None] * pi1 - gc0[:, None] * pi0
        product = 0.5 * (gc0 + gc1)[:, None] * (pi1 - pi0) - 0.5 * (pi0 + pi1) * (gc0 - gc1)[:, None]
        size = max(np.abs(gc1[:, None] * pi1).max(), np.abs(gc0[:, None] * pi0).max())
        identity = float(np.abs(change - product).max() / size) if size > 0 else 0.0
        points = (model.w.reshape(-1, 1) * gc1[:, None] * pi1).sum(axis=0)
        nodes = (model.M @ v1).reshape(-1, 3).sum(axis=0)
        size = max(np.linalg.norm(nodes), np.linalg.norm(points))
        integral = float(np.linalg.norm(points - nodes) / size) if size > 0 else 0.0
        self.audit = {"impulse_audit_nodes": nodal, "impulse_audit_nodes_abs": float(np.linalg.norm(dh - quad)),
                      "impulse_audit_identity": identity, "impulse_audit_momentum": integral}

    def _applied_impulse(self, plan, gamma):
        """Each load's impulse, in every step and over the run: the exact integral of its time
        function against the Newmark quadrature h [(1 - gamma) f(t_n, after) + gamma f(t_n+1, before)]
        of its samples, which is what the integrator applied. A pulse that falls between the
        samples shows here, where the equilibrium and the impulse audit cannot see it (both use
        the samples). "interval" is the largest error of one step over the load's full value times
        that step (or its exact impulse, if larger); "relative" is the error of the whole run."""
        out = []
        ends = np.array([0.0] + [t for t, _ in plan])
        h = np.array([h for _, h in plan])
        for i, item in enumerate(self.pb.loads.items):
            spec = item["time"]
            before = np.array([time_factor(spec, t) for t in ends[1:]])
            after = np.array([time_factor(spec, t, after=True) for t in ends[:-1]])
            applied = h * ((1 - gamma) * after + gamma * before)
            exact = np.diff([time_impulse(spec, t) for t in ends])
            full = max(np.abs(before).max(), np.abs(after).max())
            size = np.maximum(np.maximum(full * h, np.abs(exact)), 1e-300)
            total = max(abs(exact.sum()), float(np.sum(h * ((1 - gamma) * np.abs(after) + gamma * np.abs(before)))))
            out.append({"load": i + 1, "kind": item["kind"], "time": spec.get("type", "constant"),
                        "convention": item["convention"], "exact": float(exact.sum()), "applied": float(applied.sum()),
                        "relative": float(abs(applied.sum() - exact.sum()) / total) if total > 0 else 0.0,
                        "interval": float(np.max(np.abs(applied - exact) / size)),
                        "resultant": np.asarray(item["resultant"], float)})
        return out

    # ------------------------------------------------------------------ analyses

    def _load(self, t, trial_state, scale=None, kinds=None, fixed=None):
        """The external load at time t, with a reference load's gc from the trial state."""
        return fixed if fixed is not None else self._loads(t, trial_state, scale, kinds)

    def _loads(self, t, state=None, scale=None, kinds=None, after=False):
        """The loads at time t under the gc of a state (the committed one by default) and of the faces."""
        gc = (self.state if state is None else state)["gc"]
        return self.pb.loads.at(t, gc, scale, kinds, after, {k: face.gc() for k, face in self.faces.items()})

    def static_step(self, t, dt, scale=None, key=None, still=False):
        pb = self.pb
        fixed = None if pb.loads.has_reference else self._loads(t, scale=scale)
        eps_n = self.eps

        def residual(d):  # d: the step's displacement increment
            trial = self._trial(d, None, eps_n, dt, still)
            load = self._load(t, trial[3], scale, fixed=fixed)
            fint, fext = trial[-1], load[0]
            R = fint - fext
            reference = max(np.linalg.norm(fext[pb.free]), np.linalg.norm(fint[pb.free]),
                            np.linalg.norm(fint[pb.fixed]) if len(pb.fixed) else 0.0)
            return R, (trial, load), reference, (lambda: self._rounding(d, None, None, fext))

        def matrix(d, packed):
            eps, rate = packed[0][0], packed[0][1]
            return self._tangent_matrix(self._tangent(eps_n, eps, rate, dt, 0.0 if still else 1.0 / dt))

        newton = (lambda d0: self._newton(d0, residual, matrix, dt, key or ("static", dt, still)))
        y, (trial, (fext, ref, trans)) = self._solve(newton, np.zeros_like(self.d), eps_n, dt)
        d = self.d + y
        self._commit(t, d, np.zeros_like(d), np.zeros_like(d), trial, fext, ref, trans, dt)

    def static(self, duration, steps):
        if not (duration > 0 and steps >= 1):
            raise ValueError("a static analysis needs a positive duration and at least one step")
        dt = duration / steps
        self.fext, self._last_ref, self._last_trans = self._loads(0.0)
        self._record(0.0, np.zeros(self.pb.model.ndof))
        for n in range(1, steps + 1):
            self.static_step(n * dt, dt)
            self._tell(n, steps, n * dt)
        return self

    def _prepare(self, preload):
        """The preparation of _prepare_once with its steps doubled until the released state agrees
        with that of half the steps within "tolerance", in every quantity of _released, or until
        "max_steps"; the finer one is kept, and the agreement reached is reported either way.
        With "tolerance" None the given steps are used as they are, and reported as not checked."""
        pre = {"ramp": 1.0, "hold": 0.0, "steps": 10, "rates": True, "velocity": "zero", "tolerance": 1e-2,
               "max_steps": 320, **(preload or {})}
        tol, n = pre["tolerance"], int(pre["steps"])
        if tol is None:
            self._prepare_once(pre)
            self.preparation["check"] = None
            return
        if not tol > 0:
            raise ValueError("the preparation tolerance must be positive, or None for no check")
        points = [probe.point for probe in self.probes]  # traced through every trial preparation
        coarse = Run(self.pb, self.s, probes=points)
        coarse.monitor = self.monitor
        coarse._prepare_once({**pre, "steps": n})
        iterations, factorizations = coarse.newton_iterations, coarse.factorizations
        checks = []
        while True:
            n *= 2
            fine = Run(self.pb, self.s, probes=points)
            fine.monitor = self.monitor
            fine._prepare_once({**pre, "steps": n})
            iterations, factorizations = iterations + fine.newton_iterations, factorizations + fine.factorizations
            apart = fine._apart(coarse)
            checks.append({"steps": n, **apart})
            coarse = fine
            if max(apart.values()) <= tol or 2 * n > pre["max_steps"]:
                break
        own = {"progress": self.progress, "newton_iterations": iterations,
               "factorizations": factorizations}
        self.__dict__.update({**fine.__dict__, **own})
        self.preparation["check"] = {"tolerance": tol, "converged": max(apart.values()) <= tol, "doublings": checks}

    def _apart(self, other):
        """How far this preparation's released state is from another's, each quantity relative to its
        own largest size; a loss below a hundredth of the total loss is measured against that."""
        def gap(a, b):
            size = max(np.abs(a).max(initial=0.0), np.abs(b).max(initial=0.0))
            return float(np.abs(a - b).max(initial=0.0) / size) if size > 0 else 0.0

        out = {"displacement": gap(self.d, other.d), "velocity": gap(self.v, other.v),
               "stress": gap(self.stress, other.stress),
               "stored energy": gap(*(np.array([r.preparation["stored"]]) for r in (self, other))),
               "physical entropy": gap(self.state["sphys"], other.state["sphys"]),
               "s_c": gap(self.state["sc"], other.state["sc"]), "s_k": gap(self.state["sk"], other.state["sk"]),
               "Phi_c": gap(1 - self.state["gc"], 1 - other.state["gc"]),
               "Phi_k": gap(1 - self.state["gk"], 1 - other.state["gk"])}
        total = sum(self.losses.values())
        for k in LOSSES:
            a, b = self.losses[k], other.losses[k]
            size = max(abs(a), abs(b), 1e-2 * total)
            out[f"{k} loss"] = abs(a - b) / size if size > 0 else 0.0
        if self.u is not None:
            out["temperature"] = gap(self.u, other.u)
        return out

    def _prepare_once(self, pre):
        """The specimen before a release at t = 0: the loads come on over a ramp and are held, on the
        preload's own clock and in its own steps (so the specimen released is the same whatever the
        vibration step), with the strain rates of that schedule in every rate-dependent branch.
        Then the release velocity: "zero" (default: the specimen is held still at the release) stops
        it and recomputes its stress without the viscous part; "continuous" keeps the motion of the
        last preparation step (d_N - d_N-1) / h, with which the committed stress already agrees (a
        specimen let go while it still creeps). rates False is the limiting
        infinitely slow preparation (no viscous stress at any time). The preparation's totals and
        history are kept on their own; the run's totals start at the release."""
        n_pre = int(pre["steps"])
        if not (pre["ramp"] > 0 and pre["hold"] >= 0 and n_pre >= 1):
            raise ValueError("the preload needs a positive ramp time, a hold time not below 0 and steps")
        if pre["velocity"] not in ("continuous", "zero"):
            raise ValueError("the release velocity is 'continuous' or 'zero'")
        still = not pre["rates"]
        model = self.pb.model
        self._record(0.0, np.zeros(model.ndof))
        self.history[-1]["time"] = -(pre["ramp"] + pre["hold"])
        schedule = [(pre["ramp"] / n_pre, n / n_pre, ("preload", "ramp")) for n in range(1, n_pre + 1)]
        schedule += [(pre["hold"] / n_pre, 1.0, ("preload", "hold")) for _ in range(n_pre if pre["hold"] > 0 else 0)]
        clock = -(pre["ramp"] + pre["hold"])
        for h, scale, key in schedule:
            before = self.d.copy()
            clock += h
            self.static_step(0.0, h, scale=scale, key=key, still=still)
            self.history[-1]["time"] = clock
            velocity = np.zeros_like(before) if still else (self.d - before) / h
        if pre["velocity"] == "zero" and not still:
            mat = self.pb.gauss_material
            self.stress = self.stress - mat.viscous_stress(self.state)
            self.state = {**self.state, "rate": np.zeros_like(self.state["rate"])}
            for points in (*self.probes, *self.faces.values()):
                points.hold_still()
            velocity = np.zeros_like(velocity)
        self.v = velocity
        last = self.history[-1]
        self.preparation = {
            "ramp": pre["ramp"], "hold": pre["hold"], "steps": n_pre, "rates": not still,
            "velocity": pre["velocity"], "work": self.work, "lost": sum(self.losses.values()),
            **{f"loss_{k}": v for k, v in self.losses.items()},
            "stored": last["stored"], "entropy_generated": last["entropy_generated"],
            "release_speed_max": float(np.abs(velocity).max()),
            **({k: last[k] for k in ("heat_generated", "heat_to_surroundings", "heat_stored")} if "heat_stored" in last else {}),
        }
        self.preparation_history = list(self.history)
        self.release_state = {"d": self.d.copy(), "v": self.v.copy(), "eps": self.eps.copy(),
                              "stress": self.stress.copy()}

    def _jump(self, t, lu_m):
        """A load jumps at t, the end of the step just committed. The displacement, the velocity, the
        material and the temperature are continuous; the acceleration is not, and is solved again
        from M a = f_ext(t, after) - f_int. The next step starts from the force after the jump."""
        pb, free = self.pb, self.pb.free
        fint = self._internal(self.stress, self.d)
        before = self.a.copy()
        self.fext, self._last_ref, self._last_trans = self._loads(t, after=True)
        self._F = (self.fext - fint)[free]
        self.a = np.zeros_like(self.a)
        self.a[free] = lu_m.solve(self._F)
        self.events.append({"time": t, "acceleration_change": float(np.abs(self.a - before).max())})

    def dynamic(self, dt, steps, beta=0.25, gamma=0.5, release=False, preload=None):
        pb, model = self.pb, self.pb.model
        if not (dt > 0 and steps >= 1 and beta > 0 and gamma >= 0):
            raise ValueError("a dynamic analysis needs dt > 0, at least one step, beta > 0 and gamma >= 0")
        free = pb.free
        if release:
            self._prepare(preload)
            self.history.clear()
            self.peak, self.baseline = None, None
            self.work, self.losses = 0.0, {k: 0.0 for k in LOSSES}
            self.beyond = self.material_defect = 0.0
            self.loss_density = np.zeros_like(self.loss_density)  # the peak stress keeps the preparation's
            self.sources, self.source_entropy = np.zeros_like(self.sources), np.zeros_like(self.source_entropy)
            self.slip = np.zeros_like(self.slip)
            for points in (*self.probes, *self.faces.values()):
                points.slip = np.zeros_like(points.slip)
            self._reset_heat()
            self.J_ref, self.J_tr = np.zeros(3), np.zeros(3)
            f0, self._last_ref, self._last_trans = self._loads(0.0, None, 1.0, ("gravity",))
        else:
            f0, self._last_ref, self._last_trans = self._loads(0.0)
        self.fext = f0
        if release:
            self.preparation["release_kinetic"] = 0.5 * float(self.v @ (model.M @ self.v))
        fint0 = self._internal(self.stress, self.d)
        self.a = np.zeros(model.ndof)
        lu_m = spla.splu(model.M[free][:, free].tocsc())
        self.a[free] = lu_m.solve((f0 - fint0)[free])
        self._F = (f0 - fint0)[free]  # f_ext - f_int at the start of the step, for the impulse audit
        self._attribute()
        self._record(0.0, fint0)
        self.lu = None
        plan = [(n * dt, dt) for n in range(1, steps + 1)] if release else pb.loads.time_steps(dt, steps)
        self.events = []  # the jumps of the loads the run stopped at, and the momentum across each
        for n, (t, h) in enumerate(plan, 1):
            a0, a1 = 1 / (beta * h ** 2), gamma / (beta * h)
            if release:  # only the beam's own weight, which is a physical load, stays
                fixed = self._loads(t, None, 1.0, ("gravity",))
            else:
                fixed = None if pb.loads.has_reference else self._loads(t)
            xp = h * self.v + (0.5 - beta) * h ** 2 * self.a  # the predictor's increment d_pred - d_n
            vp = self.v + (1 - gamma) * h * self.a
            eps_n = self.eps

            def residual(y):  # y = d - d_pred: no difference of nearly equal displacements is formed
                acc = a0 * y
                vel = vp + a1 * y
                d = self.d + xp + y
                trial = self._trial(xp + y, vel, eps_n, h)
                load = self._load(t, trial[3], fixed=fixed)
                fint, fext = trial[-1], load[0]
                inertia = model.M @ acc
                R = inertia + fint - fext
                reference = max(np.linalg.norm(fext[free]), np.linalg.norm(fint[free]),
                                np.linalg.norm(inertia[free]), 1e-300)
                if not np.any(fext) and not np.any(d) and not np.any(vel):
                    reference = 0.0
                return R, (trial, acc, vel, load), reference, (lambda: self._rounding(xp + y, vel, acc, fext))

            def matrix(d, packed):
                (eps, rate, *_), *_ = packed
                return a0 * model.M + self._tangent_matrix(self._tangent(eps_n, eps, rate, h, a1))

            guess = beta * h ** 2 * self.a  # start from a_{n+1} = a_n, not from a_{n+1} = 0
            newton = (lambda d0: self._newton(d0, residual, matrix, h, ("dynamic", h, beta, gamma)))
            self._rate_n = model.strains(self.v)
            y, packed = self._solve(newton, guess, eps_n, h)
            d = self.d + xp + y
            trial, acc, vel, (fext, ref, trans) = packed
            self._impulse_audit(vel, fext, trial[-1], trial[3]["gc"], h, gamma)
            self._commit(t, d, vel, acc, trial, fext, ref, trans, h)
            if not release and n < len(plan) and pb.loads.jumps(t):
                self._jump(t, lu_m)
            self._tell(n, len(plan), t)
        if not release:  # a release removes the loads at t = 0 (gravity, constant, stays)
            self.applied_impulse = self._applied_impulse(plan, gamma)
        return self


def solve(problem, analysis, monitor=None, progress=None, probes=None):
    """Run the analysis described by a dict: {"type": "static", "duration", "steps"} or
    {"type": "dynamic", "dt", "steps", "beta", "gamma", "initial": "rest" | "release",
    "preload": {"ramp": s, "hold": s, "steps": n, "rates": True, "velocity": "zero" | "continuous",
    "tolerance": 1e-2, "max_steps": 320}}
    (the preload only for a release; rates False is the limiting infinitely slow preparation; its
    steps are doubled until the released state settles within the tolerance). probes: points (x, y, z)
    inside the body whose stress, Phi_c and Phi_k are recorded at every step."""
    started = clock.time()
    run = Run(problem, analysis, monitor, progress, probes)
    if analysis["type"] == "static":
        run.static(analysis["duration"], analysis["steps"])
    elif analysis["type"] == "dynamic":
        run.dynamic(analysis["dt"], analysis["steps"], analysis.get("beta", 0.25), analysis.get("gamma", 0.5),
                    analysis.get("initial", "rest") == "release", analysis.get("preload"))
    else:
        raise ValueError(f"unknown analysis type {analysis['type']!r}")
    run.seconds = clock.time() - started
    return run


# ==================================================================================================
# Results: CSV, summary, plots, VTK
# ==================================================================================================
# Results of a run: a CSV of the history, a plain-text summary, PNG plots and VTK files
# (ParaView opens result.vtk and peak.vtk as quadratic hexahedra, with displacement, von
# Mises stress, Phi_c and Phi_k).

SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
TEXT, MUTED, GRID = "#191919", "#666666", "#e6e6e6"


# ------------------------------------------------------------------ numerical acceptance
#
# A run ends "ACCEPTED" only when every check below passes, the convergence studies included; "NOT
# ACCEPTED" when one fails; and "NOT ASSESSED" when nothing failed but the studies were not asked
# for, as in an exploratory run. In the strict mode anything but ACCEPTED is an error. Acceptance is
# about the numbers: it says nothing of whether the material parameters describe a real steel.

ACCEPTANCE_TOLERANCE = 1e-2  # default largest change of any outcome when the step or the mesh is halved


class NotAccepted(SolverError):
    """A strict run that failed a numerical check, or could not be assessed."""


def vibration_frequency(run):
    """The frequency of the monitored displacement, Hz, from the times it crosses the middle of its
    range, half a period apart: the component that moves most. None with fewer than two crossings."""
    if run.monitor is None or len(run.history) < 4:
        return None
    t = np.array([r["time"] for r in run.history])
    u = np.array([[r["ux"], r["uy"], r["uz"]] for r in run.history])
    u = u[:, np.argmax(np.ptp(u, axis=0))]
    u = u - 0.5 * (u.max() + u.min())
    k = np.flatnonzero(u[:-1] * u[1:] < 0)
    if len(k) < 2:
        return None
    zeros = t[k] - u[k] * (t[k + 1] - t[k]) / (u[k + 1] - u[k])
    return float((len(zeros) - 1) / (2 * (zeros[-1] - zeros[0])))


def outcomes(run):
    """(whole-body outcomes and those at the interior points traced, largest values at one Gauss point)
    of a run, for the convergence studies.
    Energies that swing within a cycle are taken at their largest over the run, not at its last
    instant, where a small change of the frequency alone would move them."""
    h = run.history
    last = h[-1]
    whole = {"largest kinetic energy": max(r["kinetic"] for r in h), "largest stored energy": max(r["stored"] for r in h),
             "total loss": last["lost"], **{f"{k} loss": last[f"loss_{k}"] for k in LOSSES},
             "physical entropy": last["entropy_generated"],
             "mean Phi_c": last["phi_c_mean"], "mean Phi_k": last["phi_k_mean"]}
    if "lost_beyond_end_zones" in last:  # the loss beyond one section size of a support
        whole["bulk loss"] = last["lost_beyond_end_zones"]
    if run.peak is not None:
        whole["largest displacement"] = run.peak["size"]
    frequency = vibration_frequency(run) if run.s["type"] == "dynamic" else None
    if frequency is not None:
        whole["vibration frequency"] = frequency
    if "reaction_heat" in last:
        whole["reaction heat"] = last["reaction_heat"]
    for i in range(1, len(getattr(run, "probes", [])) + 1):  # a point away from the supports has a limit
        whole.update({f"probe {i} largest von Mises stress": max(r[f"probe{i}_von_mises"] for r in h),
                      f"probe {i} Phi_c": last[f"probe{i}_phi_c"], f"probe {i} Phi_k": last[f"probe{i}_phi_k"]})
    if run.thermal is not None:
        whole.update({"Fourier entropy": last["fourier_entropy"],
                      "largest thermoelastic exchange": max(abs(r["thermoelastic_exchange"]) for r in h)})
    local = {"largest von Mises stress": max(r["von_mises_max"] for r in h), "largest Phi_c": last["phi_c_max"],
             "largest Phi_k": last["phi_k_max"]}
    return whole, local


def changes(a, b):
    """The relative change of every outcome from a to b; a single loss below a hundredth of the total
    is measured against that."""
    floor = 1e-2 * max(a.get("total loss", 0.0), b.get("total loss", 0.0))
    out = {}
    for k in b:
        if k not in a:
            continue
        size = max(abs(a[k]), abs(b[k]), floor if k.endswith(" loss") else 0.0)
        out[k] = abs(a[k] - b[k]) / size if size > 0 else 0.0
    return out


def convergence_studies(config, run, say=print):
    """The run again with the time step halved, then with twice the elements along the length, then
    with half the element size across the section: how much each changes every outcome."""
    def again(name, **edit):
        c = copy.deepcopy(config)
        if "steps" in edit:
            c["analysis"]["steps"] = 2 * int(c["analysis"]["steps"])
            if "dt" in c["analysis"]:
                c["analysis"]["dt"] = 0.5 * c["analysis"]["dt"]
        if "along" in edit:
            c["geometry"]["elements_along"] = 2 * int(c["geometry"]["elements_along"])
            for sup in c["supports"]:
                if sup.get("meshed"):
                    sup["meshed"] = 2 * int(sup["meshed"])
        if "across" in edit:
            size = c["geometry"]["section"]["element_size"]
            c["geometry"]["section"]["element_size"] = 0.5 * size if np.isscalar(size) else [0.5 * v for v in size]
        say(f"\nConvergence study: {name}")
        out = c.get("output", {})
        finer = solve(build(c), c["analysis"], out.get("monitor"), say, out.get("probes"))
        (whole, local), (whole2, local2) = outcomes(run), outcomes(finer)
        return {"whole": changes(whole, whole2), "local": changes(local, local2)}

    return {name: again(name, **edit) for name, edit in (
        ("half the time step", {"steps": True}), ("twice the elements along the length", {"along": True}),
        ("half the element size across the section", {"across": True}))}


def assess(config, run, studies=None):
    """The numerical checks of a run: {"status", "checks": [{"check", "value", "tolerance", "passed"}], ...},
    written to acceptance.json. passed None: not assessed."""
    h = run.history
    tol = config.get("acceptance", {}).get("tolerance", ACCEPTANCE_TOLERANCE)
    checks = []

    def check(name, value, tolerance, passed=None, absolute=None):
        checks.append({"check": name, "value": value, "tolerance": tolerance,
                       "passed": bool(value <= tolerance) if passed is None else passed,
                       **({} if absolute is None else {"absolute": absolute})})

    solved = [r for r in h if "newton_residual" in r]
    off = [r["newton_residual"] for r in solved if not r["newton_at_rounding"]]
    check("equilibrium: largest residual over the force scale (steps stopped at rounding aside)",
          max(off, default=0.0), run.s.get("tolerance", 1e-8))
    check("material substeps: largest disagreement left at the substep limit", run.unresolved, 0.0)
    apart = [*getattr(run, "probes", []), *getattr(run, "faces", {}).values()]
    if apart:  # points outside the quadrature, under the same acceptance
        check("material substeps at the traced points and on the loaded faces: largest disagreement left at the limit",
              max(points.unresolved for points in apart), 0.0)
    if hasattr(run, "negative_heat"):
        largest = max(run._largest.get("loss", 0.0), *(q.largest.get("loss", 0.0) for q in apart), 1e-300)
        check("admitted dissipation, JMPS Eq. (8): the most negative heat of any source in an accepted update at any "
              "point, over the largest heat of a point in a step",
              max([run.negative_heat, *(q.negative_heat for q in apart)]) / largest, 1e-9)
    if run.preparation is not None:
        c = run.preparation["check"]
        worst = max(v for k, v in c["doublings"][-1].items() if k != "steps") if c else None
        checks.append({"check": "preparation: change of the released state when its steps are doubled", "value": worst,
                       "tolerance": c["tolerance"] if c else None, "passed": c["converged"] if c else None})
    if run.applied_impulse:
        check("applied impulse: worst error of a load, in one step or over the run",
              max(max(r["relative"], r["interval"]) for r in run.applied_impulse), 1e-2)
    # the mechanical energy on its own scale, the mechanical loss: a chemical or thermal energy far larger
    # than the damping must not hide an error in it (with no loss, the mechanical energy in play)
    last = h[-1]
    mechanical = max(abs(last["work"]), max(r["kinetic"] + r["stored"] for r in h), 1e-300)
    lost = last["lost"]
    scale, over = (lost, "the mechanical loss") if lost > 1e-12 * mechanical else (mechanical, "the mechanical energy")
    check(f"material work defect, JMPS Eq. (64): absolute substep defects summed over the run, over {over}",
          last["material_work_defect"] / scale, tol, absolute=last["material_work_defect"])
    worst = max(abs(r["energy_defect"]) for r in h)
    check(f"mechanical energy, spec Eq. (18): largest imbalance of the work, the kinetic and stored energy and "
          f"the losses, over {over}", worst / scale, tol, absolute=worst)
    body = getattr(run, "pb", None) is not None
    if body:
        gaps = ledger_identities(run)
        check("entropy ledger, JMPS Eq. (57): the sources summed once against s_phys, s_c and s_k, and Phi against its s",
              max(gaps.values()), 1e-9)
    if "chemical_defect" in last:
        check("chemical energy: imbalance over the work supplied",
              abs(last["chemical_defect"]) / max(abs(last["chemical_work"]), 1e-300), 1e-9,
              absolute=abs(last["chemical_defect"]))
    if run.thermal is not None:
        play = max(abs(last["work"]), abs(last.get("chemical_work", 0.0)), abs(last["heat_stored"]),
                   max(r["kinetic"] + r["stored"] for r in h), 1e-300)
        worst = max(abs(r["first_law_defect"] - r["path_work_beyond_steps"]) for r in h)
        check("first law of the whole body, mechanical, thermal and chemical: largest imbalance less the path "
              "work, over the energy in play", worst / play, 1e-3, absolute=worst)
        produced = last["entropy_generated"] - run._sphys0
        if produced > 0:
            check("entropy balance: imbalance over the entropy produced", abs(last["entropy_defect"]) / produced, 1e-2)
    for name in ("half the time step", "twice the elements along the length", "half the element size across the section"):
        if studies is None:
            checks.append({"check": f"{name}: largest change of an outcome", "value": None, "tolerance": tol, "passed": None})
        else:
            whole = studies[name]["whole"]
            worst = max(whole, key=whole.get)
            check(f"{name}: largest change of an outcome ({worst})", whole[worst], tol)
    failed = any(c["passed"] is False for c in checks)
    open_ = any(c["passed"] is None for c in checks)
    converged = None if studies is None else all(max(st["whole"].values()) <= tol for st in studies.values())
    return {"status": "NOT ACCEPTED" if failed else "NOT ASSESSED" if open_ else "ACCEPTED", "checks": checks,
            "convergence": {None: "NOT STUDIED", True: "CONVERGED", False: "NOT CONVERGED"}[converged],
            "validity": model_validity(run) if body else None, "studies": studies, "program": __version__, "source_sha256": source_sha256(), "manuscripts": MANUSCRIPTS}


def acceptance_lines(result):
    say = {"ACCEPTED": "every numerical check passed", "NOT ACCEPTED": "a numerical check FAILED: do not quote these results",
           "NOT ASSESSED": "exploratory run, its convergence in time step and mesh was not studied: do not quote "
                           "these results as converged (choose the strict acceptance, or --strict)"}
    lines = [f"Numerical status: {result['status']} - {say[result['status']]}",
             "Convergence: " + {"CONVERGED": "CONVERGED - halving the time step and refining the mesh each change every "
                                             "outcome by no more than the tolerance",
                                "NOT CONVERGED": "NOT CONVERGED - an outcome still changes by more than the tolerance",
                                "NOT STUDIED": "NOT STUDIED - the run was not repeated with a finer step or mesh"}[
                 result["convergence"]]]
    if result["validity"]:
        v = result["validity"]
        lines.append(f"Physical model: {v['status']} its range of validity"
                     + (" - results from outside it are not predictions, however well converged" if v["status"] == "OUTSIDE" else ""))
        for c in v["checks"]:
            lines.append(f"  [{'pass' if c['passed'] else 'OUTSIDE'}] {c['check']} {c['value']:.3f} (limit {c['limit']:g})"
                         + (f", above it in {c['volume_fraction_outside']:.2%} of the volume"
                            if c.get("volume_fraction_outside") else ""))
    for c in result["checks"]:
        mark = {True: "pass", False: "FAIL", None: "not assessed"}[c["passed"]]
        value = "" if c["value"] is None else f" {c['value']:.2e} (tolerance {c['tolerance']:.0e})"
        if "absolute" in c:
            value += f", {c['absolute']:.3e} J"
        lines.append(f"  [{mark}] {c['check']}{value}")
    if result["studies"]:
        lines.append("  largest values at a single Gauss point, reported but not tested (the stress at the edge of a "
                     "clamped end grows without limit as the mesh is refined):")
        for name, study in result["studies"].items():
            lines.append(f"    {name}: " + ", ".join(f"{k} {v:.1e}" for k, v in study["local"].items()))
    return lines + ["  acceptance is numerical only: it does not say the material parameters describe a real steel", ""]


def write_all(folder, config, problem, run):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "inputs.json").write_text(json.dumps(config, indent=2))
    if getattr(run, "acceptance", None):
        (folder / "acceptance.json").write_text(json.dumps(run.acceptance, indent=2))
    write_history(folder / "history.csv", run.history)
    (folder / "mechanisms.json").write_text(json.dumps(mechanism_report(run), indent=2))
    if run.preparation is not None:
        write_history(folder / "preparation.csv", run.preparation_history)
    write_vtk(folder / "result.vtk", problem, run.d, run.fields(), f"t = {run.history[-1]['time']:.6g} s", run.T)
    if run.peak is not None:
        write_vtk(folder / "peak.vtk", problem, run.peak["d"], run.peak["fields"],
                  f"largest monitor displacement, t = {run.peak['time']:.6g} s", run.peak["T"])
    text = summary(config, problem, run)
    (folder / "summary.txt").write_text(text)
    plots = []
    try:
        plots = plot_all(folder, problem, run)
    except ImportError:  # matplotlib is optional
        pass
    return text, plots


def write_history(path, history):
    keys = list(dict.fromkeys(k for row in history for k in row))
    with open(path, "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=keys)
        writer.writeheader()
        writer.writerows(history)


def write_vtk(path, problem, d, fields, title, temperature=None):
    mesh = problem.mesh
    u = d.reshape(-1, 3)
    lines = ["# vtk DataFile Version 3.0", f"UMT beam: {title}", "ASCII", "DATASET UNSTRUCTURED_GRID",
             f"POINTS {len(mesh.nodes)} double"]
    lines += [f"{x:.9g} {y:.9g} {z:.9g}" for x, y, z in mesh.nodes]
    lines.append(f"CELLS {len(mesh.elements)} {21 * len(mesh.elements)}")
    lines += ["20 " + " ".join(map(str, e)) for e in mesh.elements]
    lines.append(f"CELL_TYPES {len(mesh.elements)}")
    lines += ["25"] * len(mesh.elements)
    lines += [f"POINT_DATA {len(mesh.nodes)}", "VECTORS displacement double"]
    lines += [f"{a:.9g} {b:.9g} {c:.9g}" for a, b, c in u]
    if temperature is not None:
        lines += ["SCALARS temperature double 1", "LOOKUP_TABLE default"]
        lines += [f"{v:.12g}" for v in temperature]
    lines.append(f"CELL_DATA {len(mesh.elements)}")
    for name, values in fields.items():
        lines += [f"SCALARS {name} double 1", "LOOKUP_TABLE default"]
        lines += [f"{v:.9g}" for v in values]
    Path(path).write_text("\n".join(lines) + "\n")


def element_aspect(mesh):
    """Longest element length over the typical (median) section cell size."""
    corners = mesh.section_nodes[mesh.section_cells[:, :4]]
    y, z = corners[..., 0], corners[..., 1]
    areas = 0.5 * np.abs(np.sum(y * np.roll(z, -1, axis=1) - np.roll(y, -1, axis=1) * z, axis=1))
    return float(np.diff(mesh.stations).max() / np.sqrt(np.median(areas)))


def _fmt(value, unit=""):
    return f"{value:.4g} {unit}".strip()


def strain_drift(run):
    """Largest |eps - B d| over the largest |eps| at the end of a run: the strain the steps carried,
    each built from its whole increment d_n+1 - d_n (predictor and corrector together), against the
    strain of the final displacement. Rounding alone separates them."""
    eps = run.eps
    size = np.abs(eps).max()
    return float(np.abs(eps - run.pb.model.strains(run.d)).max() / size) if size > 0 else 0.0


def _loading_period(run):
    """The period of the loading, s, when every varying load is harmonic at one frequency, or None."""
    frequencies = {i["time"]["frequency"] for i in run.pb.loads.items if i["time"].get("type") == "harmonic"}
    others = any(i["time"].get("type", "constant") not in ("harmonic", "constant") for i in run.pb.loads.items)
    return None if len(frequencies) != 1 or others else 1 / frequencies.pop()


def cycle_losses(run):
    """The net thermoelastic loss over each full period of the loading, J: the change of the
    thermoelastic exchange from period to period, when every varying load is harmonic at one
    frequency. Within a period most of the exchange is heat borrowed and returned; only what is
    left after it is lost, and the conduction that causes it is not a further loss."""
    h, period = run.history, _loading_period(run)
    if "thermoelastic_exchange" not in h[-1] or period is None:
        return np.zeros(0)
    t = np.array([r["time"] for r in h])
    ends = period * np.arange(int(t[-1] / period * (1 + 1e-9)) + 1)
    return np.diff(np.interp(ends, t, [r["thermoelastic_exchange"] for r in h]))


def cycle_ends(run):
    """The times that bound the full cycles of the record: the periods of a harmonic loading, or else
    the extremes of the monitored displacement on one side (a release starts at one)."""
    h, t = run.history, np.array([r["time"] for r in run.history])
    period = _loading_period(run)
    if period is not None and run.s.get("initial", "rest") != "release":
        return period * np.arange(int(t[-1] / period * (1 + 1e-9)) + 1)
    if run.monitor is None or len(h) < 4:
        return np.zeros(0)
    u = np.array([[r["ux"], r["uy"], r["uz"]] for r in h])
    u = u[:, np.argmax(np.ptp(u, axis=0))]
    u = u - 0.5 * (u.max() + u.min())
    cuts = np.flatnonzero(u[:-1] * u[1:] < 0) + 1  # one extreme between each crossing of the middle and the next
    ends = []
    for i, j in zip([0, *cuts], [*cuts, len(u)]):
        k = i + int(np.argmax(np.abs(u[i:j])))
        if k == len(u) - 1:
            break  # still rising when the record stops
        when = t[k]
        if 0 < k:  # the top of the parabola through the three samples about it
            (a, b, c), (d0, d1) = np.abs(u[k - 1:k + 2]), np.diff(t[k - 1:k + 2])
            bend = a - 2 * b + c
            when += 0.0 if bend >= 0 or not math.isclose(d0, d1, rel_tol=1e-6) else 0.5 * d0 * (a - c) / bend
        ends.append(when)
    return np.array(ends[::2])


def ledger_identities(run):
    """The single count of Eq. (57), from quantities accumulated apart: the entropy Q / T_mid of every
    physical source summed over the body, once, against the change of int rho0 s_phys dV that the
    points' states carry; the sources that drive each history against int rho0 s_c dV and
    int rho0 s_k dV; and Phi = 1 - exp(-(m_s/R) s) at every point. Each relative to what it checks."""
    p, first, last = run.pb.params, run.history[0], run.history[-1]
    q = np.array([last[f"entropy_from_{name}"] for name in _slugs(source_names(p))])
    to_c, to_k = source_drives(p)
    fourier = last.get("fourier_entropy", 0.0)
    vibration = fourier if run.attribution == "vibration" else 0.0
    size = max(float(q.sum()) + fourier, 1e-300)

    def apart(key, expected):
        change, held = last[key] - first[key], max(abs(last[key]), abs(first[key]))
        return max(abs(change - expected) - 64 * np.finfo(float).eps * held, 0.0) / size

    gaps = {"physical entropy": apart("entropy_generated", float(q.sum()) + fourier),
            "s_c": apart("entropy_c", float(q @ to_c) + vibration), "s_k": apart("entropy_k", float(q @ to_k))}
    st, alpha = run.state, p.alpha
    gaps["Phi_c and Phi_k"] = float(max(np.abs(st["gc"] - np.exp(-alpha * st["sc"])).max(),
                                        np.abs(st["gk"] - np.exp(-alpha * st["sk"])).max()))
    return gaps


def mechanism_report(run):
    """Where the energy went, for mechanisms.json and the summary: the heat of every physical source
    apart, per cycle and over the record, with the entropy it makes and the histories it drives; the
    microplastic strain, where it lies and in how much of the volume; and the von Mises stress over the
    body. Only the specimen loses energy: an attachment layer is elastic, and nothing models a fixture
    or the air."""
    pb, p, model, h = run.pb, run.pb.params, run.pb.model, run.history
    names, (to_c, to_k) = source_names(p), source_drives(p)
    t = np.array([r["time"] for r in h])
    volume = model.volume_integral(pb.specimen * 1.0)  # the specimen: without a meshed layer

    def between(a, b):
        def change(key):
            return float(np.diff(np.interp([a, b], t, [r[key] for r in h]))[0]) if key in h[-1] else 0.0

        heat = {name: change(f"heat_{slug}") for name, slug in zip(names, _slugs(names))}
        out = {"from": float(a), "to": float(b), "heat_J": heat,
               "entropy_J_per_K": {name: change(f"entropy_from_{slug}") for name, slug in zip(names, _slugs(names))},
               "mechanical_loss_J": change("lost"),
               "stored_at_start_J": float(np.interp(a, t, [r["kinetic"] + r["stored"] for r in h])), "entropy_physical_J_per_K": change("entropy_generated"),
               "entropy_c_J_per_K": change("entropy_c"), "entropy_k_J_per_K": change("entropy_k"),
               "phi_c_mean": change("phi_c_mean"), "phi_k_mean": change("phi_k_mean"),
               "microplastic_strain_max": change("microplastic_strain_max")}
        if "fourier_entropy" in h[-1]:
            out["entropy_J_per_K"]["Fourier conduction"] = change("fourier_entropy")
        return out

    ends = cycle_ends(run)
    points = model.points.reshape(-1, 3)
    order = np.flatnonzero(pb.specimen)
    order = order[np.argsort(run.peak_stress[order])]
    share = np.cumsum(model.w.reshape(-1)[order]) / volume
    slip, peak = math.sqrt(2 / 3) * run.slip, run.peak_stress
    return {
        "drives": {name: [k for k, yes in (("s_c", c), ("s_k", d)) if yes] for name, c, d in zip(names, to_c, to_k)},
        "record": between(t[0], t[-1]),
        "cycles": [between(a, b) for a, b in zip(ends[:-1], ends[1:])],
        "identities": ledger_identities(run),
        "microplastic": {
            "accumulated_strain_max": float(slip.max()), "at": [float(v) for v in points[int(slip.argmax())]],
            "active_volume_fraction": model.volume_integral((slip > 0) * 1.0) / volume,
            "active_up_to_x": float(points[slip > 0, 0].max()) if slip.any() else None,
            "heat_within_one_section_of_a_rigid_support_J": h[-1]["lost"] - h[-1]["lost_beyond_end_zones"]},
        "von_mises": {
            "max_Pa": float(peak.max()), "at": [float(v) for v in points[int(peak.argmax())]],
            "ratio_to_macroscopic_yield": float(peak.max() / p.macro_yield),
            "volume_percentiles_Pa": {str(q): float(peak[order][min(int(np.searchsorted(share, q / 100)), len(order) - 1)])
                                      for q in (50, 90, 99)},
            "volume_fraction_above_macroscopic_yield": model.volume_integral((peak > p.macro_yield) * 1.0) / volume},
    }


def model_validity(run):
    """Whether the run stayed where the adopted physical model holds, a question apart from whether
    its numbers are converged: {"status": "WITHIN" or "OUTSIDE", "checks": [...]}."""
    p, model = run.pb.params, run.pb.model
    volume = model.volume_integral(run.pb.specimen * 1.0)  # without a meshed layer, elastic by assumption
    peak = float(run.peak_stress.max())
    above = model.volume_integral((run.peak_stress > p.macro_yield) * 1.0) / volume
    checks = [{"check": "largest von Mises stress over the macroscopic yield stress (the law describes a body below it)",
               "value": peak / p.macro_yield, "limit": 1.0, "passed": peak <= p.macro_yield,
               "volume_fraction_outside": above}]
    if p.micro.enabled:
        m = p.micro
        checks.append({"check": "microscopic yield stress over the macroscopic one",
                       "value": m.yield_stress / p.macro_yield, "limit": 1.0, "passed": m.yield_stress <= p.macro_yield})
        need = 2 * p.mu0 ** 2 / p.mu_b
        have = (p.h_acc(m.f_max) + m.hardening) / m.f_max
        checks.append({"check": "positive storage, JMPS Eq. (22): 2 mu0^2 / mu_b over (H_acc(f_max) + H) / f_max",
                       "value": float(need / have), "limit": 1.0, "passed": bool(need < have)})
    return {"status": "WITHIN" if all(c["passed"] for c in checks) else "OUTSIDE", "checks": checks}


def _mechanism_lines(run):
    """The loss and entropy of every mechanism, for the summary. JMPS Eqs. (67)-(68) are this ledger for
    an isothermal specimen: rho0 T ds_c = Q_vib, rho0 T ds_k = Q_mu, rho0 T ds_phys = Q_vib + Q_release."""
    r = mechanism_report(run)
    total = sum(r["record"]["heat_J"].values())
    lines = ["Loss and entropy by mechanism, JMPS Eqs. (8) and (57): every physical source once (mechanisms.json)"]
    for name, heat in r["record"]["heat_J"].items():
        if heat:
            drives = " and ".join(r["drives"][name]) or "neither history (the physical entropy only)"
            lines.append(f"  {name}: {heat:.4e} J ({heat / total:.2%}), {r['record']['entropy_J_per_K'][name]:.4e} J/K, "
                         f"drives {drives}")
    rec, gap = r["record"], r["identities"]
    if total:
        lines += [f"  over the body: int rho0 s_phys {rec['entropy_physical_J_per_K']:.4e}, int rho0 s_c "
                  f"{rec['entropy_c_J_per_K']:.4e}, int rho0 s_k {rec['entropy_k_J_per_K']:.4e} J/K (microplastic heat is "
                  f"in both histories, so s_c + s_k is not the physical entropy)",
                  f"  the sources summed once against the states' own entropies, of the physical entropy: s_phys "
                  f"{gap['physical entropy']:.1e}, s_c {gap['s_c']:.1e}, s_k {gap['s_k']:.1e}; Phi = 1 - exp(-(m_s/R) s) "
                  f"at every point to {gap['Phi_c and Phi_k']:.1e}"]
    for i, c in enumerate(r["cycles"], 1):
        parts = ", ".join(f"{name} {v:.3e}" for name, v in c["heat_J"].items() if v)
        lines.append(f"  cycle {i} ({c['from']:.5g} to {c['to']:.5g} s): {c['mechanical_loss_J']:.4e} J"
                     + (f" ({parts})" if parts else "")
                     + (f", {c['mechanical_loss_J'] / c['stored_at_start_J']:.3%} of the energy at its start"
                        if c["stored_at_start_J"] > 0 else ""))
    m, v = r["microplastic"], r["von_mises"]
    if m["accumulated_strain_max"]:
        x, y, z = m["at"]
        lines.append(f"  microplastic strain: largest accumulated {m['accumulated_strain_max']:.3e} at ({x:.4g}, {y:.4g}, "
                     f"{z:.4g}) m; active in {m['active_volume_fraction']:.2%} of the volume, up to x = {m['active_up_to_x']:.4g} m")
    q = v["volume_percentiles_Pa"]
    lines.append(f"  largest von Mises stress of the run over the body: half of the volume stays below {q['50'] / 1e6:.4g} MPa, "
                 f"90 % below {q['90'] / 1e6:.4g}, 99 % below {q['99'] / 1e6:.4g}; the largest is "
                 f"{v['ratio_to_macroscopic_yield']:.3f} of the macroscopic yield stress")
    return lines


def _domain_lines(run):
    """Where the stress has passed the macroscopic yield stress, and how much of the loss lies within
    one section size of a support, where a clamp's idealized edge makes the stress singular."""
    pb, last = run.pb, run.history[-1]
    model, Y = pb.model, pb.params.macro_yield
    over = run.peak_stress > Y
    volume = model.volume_integral(pb.specimen * 1.0)
    lines = [f"  macroscopic yield stress {_fmt(Y / 1e6, 'MPa')}: the largest von Mises stress of the run "
             f"{_fmt(run.peak_stress.max() / 1e6, 'MPa')}"]
    if over.any():
        x = model.points.reshape(-1, 3)[:, 0]
        far = min((float(np.abs(x[over] - s["x"]).max()) for s in pb.supports), default=float("nan"))
        lines[-1] += (f" - WARNING: above it in {last['volume_above_yield'] / volume:.2%} of the volume, up to "
                      f"{far:.4g} m from a support; the law describes a body below its macroscopic yield, so "
                      f"there these results are outside its domain")
    else:
        lines[-1] += ", below it everywhere"
    if any(s["type"] != "layer" for s in pb.supports) and last["lost"] > 0:
        near = last["lost"] - last["lost_beyond_end_zones"]
        lines.append(f"  loss within one section size ({run.end_zone:.4g} m) of a support, where an idealized "
                     f"clamp's edge makes the stress singular: {near:.4e} J ({near / last['lost']:.1%} of the "
                     f"total); beyond it {last['lost_beyond_end_zones']:.4e} J")
    return lines


def summary(config, problem, run):
    pb, h = problem, run.history
    last = h[-1]
    props = pb.props
    p = pb.params
    lines = ["UMT 3-D beam analysis (Galerkin, 20-node hexahedra, 27 Gauss points)",
             f"umt_beam.py {__version__}, SHA-256 {source_sha256()}",
             "compared with " + " and ".join(MANUSCRIPTS), ""]
    if getattr(run, "acceptance", None):
        lines += acceptance_lines(run.acceptance)
    g = config["geometry"]
    lines += ["Geometry",
              f"  length {_fmt(g['length'], 'm')}, section {pb.mesh.section.name}",
              f"  area {_fmt(props['area'], 'm^2')}, I_z {_fmt(props['I_z'], 'm^4')}, "
              f"I_y {_fmt(props['I_y'], 'm^4')}, polar {_fmt(props['polar'], 'm^4')}",
              f"  the section was moved by (y, z) = ({pb.mesh.section.shift[0]:.6g}, {pb.mesh.section.shift[1]:.6g}) m "
              "so that its centroid lies on the beam axis",
              f"  mesh: {len(pb.mesh.elements)} elements, {len(pb.mesh.nodes)} nodes, {pb.model.ndof} unknowns, "
              f"{len(pb.mesh.section.quads)} cells across the section, {len(pb.mesh.stations) - 1} along the length",
              ""]
    lines += ["Material (all values as entered)",
              f"  E0 {_fmt(p.E0, 'Pa')}, nu {p.nu}, rho0 {_fmt(p.rho0, 'kg/m^3')}, T {_fmt(p.temperature, 'K')}, "
              f"T_ref {_fmt(p.T_ref, 'K')}, M_s {_fmt(p.molar_mass, 'kg/mol')}",
              f"  mu0 {_fmt(p.mu0, 'Pa')}, mu_b {_fmt(p.mu_b, 'Pa')}, K0 {_fmt(p.K0, 'Pa')}"]
    for b in p.relaxation:
        lines.append(f"  relaxation '{b.name}': mu {_fmt(b.strength, 'Pa')}, tau_ref {_fmt(b.tau_ref, 's')}, "
                     f"H {_fmt(b.enthalpy, 'J/mol')}")
    for b in p.pinning:
        lines.append(f"  pinning '{b.name}': G {_fmt(b.strength, 'Pa')}, r0 {_fmt(b.threshold, 'Pa')}, "
                     f"Z {b.saturation:.4g}, q {b.exponent}")
    m = p.micro
    lines.append(f"  microplasticity: {'on' if m.enabled else 'off'}" + (
        f", sigma_y {_fmt(m.yield_stress, 'Pa')}, H {_fmt(m.hardening, 'Pa')}, f_max {m.f_max}, a0 {m.seed}, "
        f"{m.activation} activation" if m.enabled else ""))
    lines += [f"  lattice viscosity {_fmt(p.eta_lattice, 'Pa s')}, eddy viscosity {_fmt(p.eta_eddy, 'Pa s')}, "
              f"prescribed reaction power {_fmt(p.reaction_power, 'W/m^3')}",
              "  structural reaction: " + (f"on, G {_fmt(p.reaction.driving_force, 'J/m^3')}, "
                                          f"H {_fmt(p.reaction.curvature, 'J/m^3')}, "
                                          f"L {_fmt(p.reaction.mobility, 'm^3/(J s)')}, initial progress "
                                          f"{p.reaction.progress0:g}" if p.reaction.enabled else "off"),
              f"  initial Phi_c {p.phi_c0}, initial Phi_k {p.phi_k0}"]
    th = p.thermal
    lines += [f"  temperature field: {'on' if th.enabled else 'off'}" + (
        f", specific heat {_fmt(th.specific_heat, 'J/(kg K)')}, conductivity {_fmt(th.conductivity, 'W/(m K)')}, "
        f"thermal expansion {_fmt(th.expansion, '1/K')}" if th.enabled else ""), ""]
    a = config["analysis"]
    if run.thermal is not None:
        f = run.thermal
        where = (f"convect with h = {_fmt(f.h, 'W/(m^2 K)')} to surroundings at {_fmt(p.temperature, 'K')}"
                 if f.surfaces == "convection" else "are insulated")
        temperature = (f"  temperature field solved with the displacement from {_fmt(p.temperature, 'K')} (spec "
                       f"Section 10, Crank-Nicolson): the outer surfaces {where}; thermoelastic (Zener) loss included")
    else:
        temperature = (f"  isothermal at {_fmt(p.temperature, 'K')}: no temperature field is solved, so "
                       "thermoelastic (Zener) loss is not included (spec Section 10)")
    lines += ["Analysis", "  " + ", ".join(f"{k} {v}" for k, v in a.items()), temperature]
    aspect = element_aspect(pb.mesh)
    if run.thermal is not None and aspect > 6:
        lines.append(f"  the elements are up to {aspect:.0f} times longer than the section cells: in bending that "
                     "overstates the thermoelastic loss (against Zener's beam, about 5 % at 12 times, 10 % at 24, "
                     "20 % at 50); more elements along the length bring it down")
    lines += [f"  {len(h) - 1} steps in {run.seconds:.1f} s, {run.newton_iterations} Newton iterations, "
              f"{run.factorizations} factorizations"]
    solved = [r for r in h if "newton_residual" in r]
    if solved:
        tol = run.s.get("tolerance", 1e-8)
        at_rounding = sum(r["newton_at_rounding"] for r in solved)
        worst = max(r["newton_residual"] for r in solved)
        newtons = max(r["newton_force_residual"] for r in solved)
        line = (f"  equilibrium: largest full force residual M a + f_int - f_ext {worst:.2e} of the step's force scale "
                f"(tolerance {tol:.0e}), largest in newtons {newtons:.2e} N")
        if at_rounding:
            line += (f"; {at_rounding} of {len(solved)} steps stopped at rounding, the residual within "
                     f"{ROUNDING_ACCEPT} eps of the size of the terms it is summed from")
        lines.append(line)
        lines.append(f"  strain: built step by step from the increments, eps_n + B (d_n+1 - d_n); against B d of the "
                     f"final displacement it differs by {strain_drift(run):.1e} of the largest strain")
        if pb.loads.has_reference:
            lines.append("  tangent: approximate. A reference load transmits gc t_ref, and gc evolves with the state; "
                         "the tangent leaves out d f_ext / d d, which may slow or stop convergence but not change a "
                         "converged answer: every step is accepted on the full residual above")
    lines.append("")
    lines += [f"Results at t = {last['time']:.6g} s"]
    if "uy" in last:
        monitor = np.round(pb.mesh.nodes[run.monitor], 9) + 0.0  # no rounding noise such as 2.8e-17
        lines.append(f"  monitor node at ({monitor[0]:.4g}, {monitor[1]:.4g}, {monitor[2]:.4g}) m: "
                     f"u = ({last['ux']:.4e}, {last['uy']:.4e}, {last['uz']:.4e}) m")
        if run.peak is not None:
            lines.append(f"  largest monitor displacement {run.peak['size']:.4e} m at t = {run.peak['time']:.6g} s")
    if getattr(run, "probes", None):
        lines.append("  interior material points traced (the material law integrated at each point along the strain "
                     "the displacement field gives there: the same material point in every mesh, its indices "
                     "bounded and Phi = 1 - exp(-alpha s) exactly):")
        for i, probe in enumerate(run.probes, 1):
            x, y, z = probe.point
            lines.append(f"    point {i} at ({x:.4g}, {y:.4g}, {z:.4g}) m: von Mises {last[f'probe{i}_von_mises']:.4e} Pa "
                         f"(largest {max(r[f'probe{i}_von_mises'] for r in h):.4e} Pa), stress_xx "
                         f"{last[f'probe{i}_stress_xx']:.4e} Pa, Phi_c {last[f'probe{i}_phi_c']:.6e}, "
                         f"Phi_k {last[f'probe{i}_phi_k']:.6e}")
    for i, s in enumerate(pb.supports):
        kind = s["type"]
        if kind == "layer" and s.get("meshed"):
            kind = (f"an elastic layer {_fmt(s['thickness'], 'm')} thick, E {_fmt(s['E'], 'Pa')}, nu {s['nu']}, meshed "
                    f"in {int(s['meshed'])} elements through its thickness and held at its base x = "
                    f"{layer_base(pb.mesh, s):.6g} m; the stress in it, elastic by assumption, reached "
                    f"{_fmt(run.layer_peak / 1e6, 'MPa')} (a rigid base's edge makes it singular there), and none of "
                    f"the stresses, volumes and state indices below includes it;")
        elif kind == "layer":
            normal, shear = layer_stiffness(s)
            kind = (f"an elastic layer {_fmt(s['thickness'], 'm')} thick, E {_fmt(s['E'], 'Pa')}, nu {s['nu']}: "
                    f"{_fmt(normal, 'Pa/m')} normal and {_fmt(shear, 'Pa/m')} in shear,")
        lines.append(f"  support {i + 1} ({kind} at x = {s['x']} m): reaction "
                     f"({last[f'support{i + 1}_Fx']:.4e}, {last[f'support{i + 1}_Fy']:.4e}, "
                     f"{last[f'support{i + 1}_Fz']:.4e}) N")
    lines += [f"  largest von Mises stress {_fmt(last['von_mises_max'] / 1e6, 'MPa')} (at a Gauss point)"]
    lines += _domain_lines(run)
    lines += [
              f"  Phi_c: largest {last['phi_c_max']:.4e}, volume mean {last['phi_c_mean']:.4e}"
              + ("" if not last.get("fourier_entropy") else
                 " - includes all the Fourier entropy, DECLARED vibration-generated by the input"
                 if run.attribution == "vibration" else
                 f" - without the Fourier entropy, whose origin is unresolved: largest up to {last['phi_c_upper_max']:.4e}"),
              f"  Phi_k: largest {last['phi_k_max']:.4e}, volume mean {last['phi_k_mean']:.4e}",
              f"  physical entropy generated {_fmt(last['entropy_generated'], 'J/K')}"]
    if "T_max" in last:
        lines.append(f"  temperature: lowest {last['T_min']:.6f} K, highest {last['T_max']:.6f} K, "
                     f"volume mean {last['T_mean']:.6f} K")
    lines.append("")
    if run.preparation is not None:
        pr = run.preparation
        how = ("with the strain rates of that schedule in every rate-dependent branch" if pr["rates"] else
               "infinitely slowly, the limiting case with no viscous stress")
        lost = [f"{k} {_fmt(pr[f'loss_{k}'], 'J')}" for k in LOSSES if pr[f"loss_{k}"]]
        lines += ["Preparation before the release (preparation.csv; not in the totals below, which start at "
                  "the release)",
                  f"  loads ramped over {pr['ramp']:g} s and held {pr['hold']:g} s, {pr['steps']} steps each, {how}",
                  f"  external work {_fmt(pr['work'], 'J')}, dissipated {_fmt(pr['lost'], 'J')}"
                  + (f" ({', '.join(lost)})" if lost else "") + f", stored at the release {_fmt(pr['stored'], 'J')}",
                  f"  release velocity {'kept from the last preparation step' if pr['velocity'] == 'continuous' else 'set to zero'}"
                  f": largest {pr['release_speed_max']:.3e} m/s, kinetic energy {_fmt(pr['release_kinetic'], 'J')}"]
        check = pr["check"]
        if check is None:
            lines.append("  its steps were not checked for convergence")
        else:
            final = {k: v for k, v in check["doublings"][-1].items() if k != "steps"}
            name = max(final, key=final.get)
            lines.append(f"  steps doubled to {pr['steps']}: against half of them the released state (displacement, "
                         f"stress, stored energy, each loss, the entropies, Phi_c, Phi_k) differs by at most "
                         f"{final[name]:.1e}, in the {name} (tolerance {check['tolerance']:g})"
                         + ("" if check["converged"] else " - WARNING: NOT CONVERGED at the largest number of steps "
                            "allowed; raise preload max_steps or lengthen the ramp"))
        if "heat_stored" in pr:
            lines.append(f"  heat generated {_fmt(pr['heat_generated'], 'J')}, given to the surroundings "
                         f"{_fmt(pr['heat_to_surroundings'], 'J')}, held by the beam at the release "
                         f"{_fmt(pr['heat_stored'], 'J')}")
        lines.append("")
    lines += _mechanism_lines(run) + [""]
    lines += ["Energy balance, spec Eq. (18)",
              f"  kinetic {_fmt(last['kinetic'], 'J')}, stored {_fmt(last['stored'], 'J')}, "
              f"external work {_fmt(last['work'], 'J')}, dissipated {_fmt(last['lost'], 'J')}"]
    for k in ("relaxation", "pinning", "microplastic", "lattice", "eddy", "release"):
        if last[f"loss_{k}"]:
            lines.append(f"    {k}: {_fmt(last[f'loss_{k}'], 'J')}")
    if "stored_in_supports" in last:
        lines.append(f"    of the stored energy, in the attachment layers {_fmt(last['stored_in_supports'], 'J')}: they are "
                     "elastic and lose nothing, so every loss here is the specimen's")
    if "thermoelastic_exchange" in last:
        lines.append(f"    thermoelastic exchange {_fmt(last['thermoelastic_exchange'], 'J')}: work that left the "
                     "mechanics as heat through the thermal strain (negative: heat turned back into work)")
    scale = max(abs(last["work"]), last["stored"] + last["kinetic"], last["lost"], 1e-300)
    worst = max(abs(r["energy_defect"]) for r in h)
    share = f", {worst / last['lost']:.2e} of the energy dissipated" if last["lost"] > 0 else ""
    lines += [f"  largest imbalance over the run {worst:.3e} J ({worst / scale:.2e} of the energy in play{share})"]
    beyond = last["path_work_beyond_steps"]
    lines += [f"  at the end {last['energy_defect']:.3e} J: {beyond:.3e} J of it is work done along the strain path "
              f"inside the steps beyond the steps' endpoint (trapezoid) work, which shrinks with the time step, "
              f"and {last['energy_defect'] - beyond:.3e} J remains (the integrator's own)",
              f"  material work defects, JMPS Eq. (64), summed in absolute value over every substep "
              f"{last['material_work_defect']:.3e} J" + (f" ({last['material_work_defect'] / last['lost']:.2e} of the "
                                                         "energy dissipated; tested in the numerical status)"
                                                         if last["lost"] > 0 else "")]
    refined = [r["substeps_max"] for r in h if "substeps_max" in r]
    if refined:
        tol = run.s.get("substep_tolerance", SUBSTEP_TOLERANCE)
        line = (f"  material substeps: up to {max(refined)} in a step at a point; at every point each mechanism's "
                f"loss, the stored energy, the three entropies and the internal variables agree with twice the "
                f"substeps within {tol:.0e}, and the absolute substep work defects of JMPS Eq. (64) are within "
                f"{tol:.0e} of the update's loss (Section 8.4)")
        if run.unresolved:
            line += (f" - WARNING: except at up to {run.unresolved_points} points, where the limit of "
                     f"{run.s.get('max_substeps', MAX_SUBSTEPS)} substeps was reached with a disagreement of up to "
                     f"{run.unresolved:.2e}; use a smaller time step")
        lines.append(line)
        for what, points in ([(f"traced point {i}", q) for i, q in enumerate(run.probes, 1)]
                             + [(f"the loaded face at x = {pb.mesh.stations[k]:g} m", q) for k, q in run.faces.items()]):
            if points.unresolved:
                lines.append(f"  WARNING: {what} did not meet the same acceptance within "
                             f"{run.s.get('max_substeps', MAX_SUBSTEPS)} substeps (a disagreement of {points.unresolved:.2e} "
                             f"is left): its values are not accepted")
    checks = [r["yield_check"] for r in h if "yield_check" in r]
    if checks:
        lines += [f"  microplastic return: largest end-of-step |X| / (sqrt(2/3) sigma_y) {max(checks):.6f} "
                  "with f at the end of the step (the return holds f at its value at the start of a substep, JMPS "
                  "Section 8.2: above 1 by that lag, which shrinks with the substeps)"]
    checks = [r["pinning_check"] for r in h if "pinning_check" in r]
    if checks:
        lines += [f"  pinning: largest end-of-step |2 G (e - zeta)| / r(gk) of a branch inside its ball "
                  f"{max(checks):.6f} (at most 1: admissible with the end-of-step threshold)"]
    if "chemical_work" in last:
        lines += ["", "Structural reaction, manuscript Eqs. (55)-(57): its heat drives Phi_k and the physical entropy",
                  f"  supplied by the external reservoir {_fmt(last['chemical_work'], 'J')} = stored as chemical energy "
                  f"{_fmt(last['chemical_stored'], 'J')} + dissipated {_fmt(last['reaction_heat'], 'J')} (imbalance "
                  f"{last['chemical_defect']:.1e} J)" + (f"; progress: mean {last['reaction_progress_mean']:.4f}, largest "
                                                         f"{last['reaction_progress_max']:.4f}" if p.reaction.enabled else ""),
                  "  forward and irreversible only, with G, H and L as entered: its heat raises s_k, so Phi_k can only "
                  "grow; recovery of stiffness, healing and reverse transformation are not modelled"]
        if p.reaction_power > 0:
            lines.append(f"  {_fmt(p.reaction_power, 'W/m^3')} of it is PRESCRIBED: the reservoir's power is taken as "
                         "dissipated in full, with no chemical state behind it; it is a supplied source, not a "
                         "computed reaction")
    if "heat_generated" in last:
        generated, worst_heat = last["heat_generated"], max(abs(r["heat_defect"]) for r in h)
        lines += ["", "Heat balance, spec Eq. (27)",
                  f"  heat generated {_fmt(generated, 'J')} (the losses {_fmt(last['lost'], 'J')}, the reaction "
                  f"{_fmt(run.reaction_heat, 'J')} and the thermoelastic source "
                  f"{_fmt(generated - last['lost'] - run.reaction_heat, 'J')}), given to the surroundings "
                  f"{_fmt(last['heat_to_surroundings'], 'J')}, held by the beam {_fmt(last['heat_stored'], 'J')}",
                  f"  largest imbalance over the run {worst_heat:.3e} J",
                  f"  int int k |grad T|^2 / T dV dt {_fmt(last['conduction_loss'], 'J')}: what conduction "
                  "destroys of the heat's ability to do work. It is the cause of the thermoelastic loss above, "
                  "not a further loss, and enters no energy balance"]
        net = cycle_losses(run)
        if len(net):
            text = ", ".join(_fmt(x, "J") for x in net[-3:])
            lines.append(f"  net thermoelastic loss of the last {min(3, len(net))} of {len(net)} loading periods: {text}"
                         + (f"; the last two differ by {abs(net[-1] - net[-2]) / max(abs(net[-1]), 1e-300):.1e}"
                            if len(net) > 1 else ""))
        worst_law = max(abs(r["first_law_defect"]) for r in h)
        lines += ["", "First law of the whole body, mechanical and thermal together",
                  f"  external work {_fmt(last['work'], 'J')}"
                  + (f" + chemical work {_fmt(last['chemical_work'], 'J')} = chemical energy "
                     f"{_fmt(last['chemical_stored'], 'J')} +" if "chemical_work" in last else " =")
                  + f" change of kinetic plus stored energy "
                  f"{_fmt(last['kinetic'] + last['stored'] - run.baseline, 'J')} + thermoelastic coupling energy "
                  f"{_fmt(last['coupling_energy'], 'J')} + heat held by the beam {_fmt(last['heat_stored'], 'J')} + "
                  f"heat to the surroundings {_fmt(last['heat_to_surroundings'], 'J')}",
                  f"  largest imbalance over the run {worst_law:.3e} J",
                  "", "Entropy balance, J/K: the change of the body's entropy is what is produced inside less what "
                  "leaves with the heat",
                  f"  change of state {last['entropy_state']:.6e}, to the surroundings "
                  f"{last['entropy_to_surroundings']:.6e}, produced inside (of which Fourier "
                  f"{last['fourier_entropy']:.6e}) {last['entropy_state'] + last['entropy_to_surroundings'] - last['entropy_defect']:.6e}",
                  f"  imbalance at the end {last['entropy_defect']:.3e}",
                  "", "Fourier entropy and Phi_c, spec Eq. (11): all of it is in the physical entropy",
                  f"  assigned to {'Phi_c as vibration-generated' if run.attribution == 'vibration' else 'neither index: origin UNRESOLVED'}"
                  f" ({run.attribution_why})"]
        if last["fourier_unresolved"] > 0:
            lines.append(f"  {_fmt(last['fourier_unresolved'], 'J/K')} is unresolved: the largest Phi_c lies between "
                         f"{last['phi_c_max']:.4e} (none of it from vibration) and {last['phi_c_upper_max']:.4e} (all "
                         f"of it), the volume mean between {last['phi_c_mean']:.4e} and {last['phi_c_upper_mean']:.4e}")
        if run.attribution == "vibration":
            lines.append("  LIMITATION: Phi_c above includes all the Fourier entropy because the input declares it "
                         "vibration-generated. The program checked only that the run starts at a uniform temperature "
                         "with no other heat source; it cannot identify the origin of a gradient")
        fourier, within = last["fourier_entropy"], last["fourier_entropy_within_steps"]
        if fourier > 0:
            share = within / fourier
            lines += [f"  Fourier entropy {_fmt(fourier, 'J/K')}, two-point Gauss in time over each step; the change "
                      f"of the gradient inside the steps gives {share:.2e} of it"
                      + (" - WARNING: above 1e-2 the time step does not resolve the thermal history; use a "
                         "smaller step" if share > 1e-2 else "")]
    audits = [r for r in h if "impulse_audit_nodes" in r]
    if audits:
        worst = {k: max(r[k] for r in audits) for k in audits[0] if k.startswith("impulse_audit")}
        lines += ["", "Impulse audit, spec Eq. (16), largest over the run",
                  f"  nodes: Delta(M d') against the Newmark quadrature of f_ext - f_int on the free dofs "
                  f"{worst['impulse_audit_nodes']:.2e} of the step's impulse, {worst['impulse_audit_nodes_abs']:.2e} N s "
                  "(support reactions balance the rest)",
                  f"  points: Delta(gc pi0) = mean(gc) Delta(pi0) - mean(pi0) Delta(Phi_c) to "
                  f"{worst['impulse_audit_identity']:.2e}, with pi0 = rho0 N d' / gc at each Gauss point; "
                  f"int gc pi0 dV0 against the nodal momentum {worst['impulse_audit_momentum']:.2e}"]
    applied = getattr(run, "applied_impulse", None)
    if applied:
        gamma = run.s.get("gamma", 0.5)
        lines += ["", "Applied impulse of each load: the exact integral of its time function over the run against "
                  f"what the integrator applied, dt [(1 - gamma) f_n + gamma f_n+1] of its samples (gamma {gamma}), "
                  "over the run and in the worst single step"]
        if run.events:
            lines.append(f"  the loads jump at t = {', '.join(_fmt(e['time'], 's') for e in run.events)}: a step ends there, "
                         "displacement and velocity carry through, and the acceleration is solved again")
        for r in applied:
            force = r["resultant"]
            newtons = (f"; resultant impulse ({', '.join(f'{c:.4e}' for c in r['exact'] * force)}) N s exact, "
                       f"({', '.join(f'{c:.4e}' for c in r['applied'] * force)}) applied") if np.any(force) else ""
            channel = ", a reference channel: it transmits gc times this, below" if r["convention"] == "reference" else ""
            lines.append(f"  load {r['load']} ({r['kind']}, {r['time']}{channel}): int f dt {r['exact']:.6e} s exact, "
                         f"{r['applied']:.6e} s applied, {r['relative']:.2e} apart (worst step {r['interval']:.2e}){newtons}"
                         + (" - WARNING: the time step does not resolve this load (a pulse shorter than a step, "
                            "or a curve too coarsely sampled); use a smaller step" if max(r["relative"], r["interval"]) > 1e-2 else ""))
    if any(r.get(f"J_ref_{c}") for r in h for c in "xyz"):
        lines += ["", "Reference impulse channels, spec Eq. (3), trapezoidal in time",
                  f"  J_ref = ({last['J_ref_x']:.4e}, {last['J_ref_y']:.4e}, {last['J_ref_z']:.4e}) N s, "
                  f"transmitted gc J_ref = ({last['J_tr_x']:.4e}, {last['J_tr_y']:.4e}, {last['J_tr_z']:.4e}) N s"]
    lines += ["", "Not implemented in this beam solver, of the manuscript's mechanisms:"]
    lines += [f"  - {item}" for item in NOT_IMPLEMENTED]
    lines += ["", "Files: history.csv (every step), result.vtk and peak.vtk (ParaView), plots/*.png, "
              "mechanisms.json, inputs.json (rerun with: python umt_beam.py --input inputs.json)"]
    return "\n".join(lines) + "\n"


# ------------------------------------------------------------------ plots

def _style(ax, xlabel, ylabel):
    ax.set_xlabel(xlabel, color=MUTED)
    ax.set_ylabel(ylabel, color=MUTED)
    ax.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color("#bbbbbb")
    ax.tick_params(colors=MUTED)


def _lines(ax, t, series, dashed=()):
    """Draw named series in fixed slot order with a legend; up to four also get a label at their
    line's end, unless two of those labels would sit on top of each other."""
    ends = []
    for i, (name, values) in enumerate(series):
        values = np.asarray(values, float)
        ax.plot(t, values, color=SERIES[i % len(SERIES)], linewidth=2, label=name,
                linestyle="--" if name in dashed else "-")
        ends.append((name, values[-1]))
    if len(series) > 1:
        ax.legend(frameon=False, labelcolor=TEXT)
        lo, hi = ax.get_ylim()
        heights = sorted(v for _, v in ends)
        apart = all(b - a > 0.06 * (hi - lo) for a, b in zip(heights[:-1], heights[1:]))
        if len(series) <= 4 and apart:
            for name, value in ends:
                ax.annotate(name, (t[-1], value), xytext=(4, 0), textcoords="offset points", va="center",
                            color=TEXT, fontsize=8, annotation_clip=False)


class _Figures:
    """The few pyplot calls used here, on bare Figure objects: saving the plots never touches the
    plotting backend of the session that runs the program (Spyder, Jupyter)."""

    def __init__(self):
        import matplotlib
        from matplotlib.figure import Figure
        self._matplotlib, self._Figure = matplotlib, Figure

    def figure(self, figsize=None):
        return self._Figure(figsize=figsize)

    def subplots(self, *args, figsize=None, **kw):
        fig = self._Figure(figsize=figsize)
        return fig, fig.subplots(*args, **kw)

    def close(self, fig):
        pass  # a bare Figure is not registered anywhere

    def get_cmap(self, name):
        registry = getattr(self._matplotlib, "colormaps", None)  # matplotlib 3.5 and later
        return registry[name] if registry is not None else self._matplotlib.cm.get_cmap(name)


def plot_all(folder, problem, run):
    plt = _Figures()

    out = Path(folder) / "plots"
    out.mkdir(exist_ok=True)
    h = run.history
    t = np.array([r["time"] for r in h])
    files = []

    def save(fig, name):
        fig.tight_layout()
        path = out / name
        fig.savefig(path, dpi=150)
        plt.close(fig)
        files.append(path)

    if "uy" in h[0]:
        fig, ax = plt.subplots(figsize=(7, 4))
        _lines(ax, t, [(f"u{c}", 1e3 * np.array([r[f"u{c}"] for r in h])) for c in "xyz"])
        node = np.round(problem.mesh.nodes[run.monitor], 9) + 0.0
        ax.set_title(f"Displacement of the node at x = {node[0]:.3g} m, y = {node[1]:.3g} m, z = {node[2]:.3g} m",
                     color=TEXT, loc="left", fontsize=10)
        _style(ax, "time (s)", "displacement (mm)")
        save(fig, "displacement.png")

    fig, (top, bottom) = plt.subplots(2, 1, figsize=(7, 6), sharex=True, gridspec_kw={"height_ratios": [3, 1]})
    energies = [("kinetic", [r["kinetic"] for r in h]), ("stored", [r["stored"] for r in h]),
                ("external work", [r["work"] for r in h]), ("dissipated", [r["lost"] for r in h]),
                ("to heat by thermal strain", [r.get("thermoelastic_exchange", 0.0) for r in h])]
    # a series that is zero throughout (kinetic energy in a static run) is left out; external work is
    # dashed because, with little loss, it lies on top of the stored energy
    _lines(top, t, [(n, v) for n, v in energies if np.any(np.asarray(v) != 0)], dashed=("external work",))
    top.set_title("Energy (spec Eq. 18)", color=TEXT, loc="left", fontsize=10)
    _style(top, "", "energy (J)")
    bottom.plot(t, [r["energy_defect"] for r in h], color=SERIES[6], linewidth=2)
    bottom.set_title("imbalance: kinetic + stored change - work + dissipated"
                     + (" + to heat" if "thermoelastic_exchange" in h[-1] else ""), color=MUTED, loc="left", fontsize=9)
    _style(bottom, "time (s)", "J")
    save(fig, "energy.png")

    losses = [(k, [r[f"loss_{k}"] for r in h]) for k in ("relaxation", "pinning", "microplastic", "lattice",
                                                         "eddy", "release") if h[-1][f"loss_{k}"] > 0]
    if losses:
        fig, ax = plt.subplots(figsize=(7, 4))
        _lines(ax, t, losses)
        ax.set_title("Energy dissipated, by mechanism (cumulative)", color=TEXT, loc="left", fontsize=10)
        _style(ax, "time (s)", "energy (J)")
        save(fig, "losses.png")

    fig, (left, right) = plt.subplots(1, 2, figsize=(10, 4))
    _lines(left, t, [("largest", [r["phi_c_max"] for r in h]), ("volume mean", [r["phi_c_mean"] for r in h])])
    left.set_title("Impulse index Phi_c", color=TEXT, loc="left", fontsize=10)
    _style(left, "time (s)", "Phi_c")
    _lines(right, t, [("largest", [r["phi_k_max"] for r in h]), ("volume mean", [r["phi_k_mean"] for r in h])])
    right.set_title("Stiffness index Phi_k", color=TEXT, loc="left", fontsize=10)
    _style(right, "time (s)", "Phi_k")
    save(fig, "tsi.png")

    if "T_max" in h[-1]:
        T0 = problem.params.temperature
        fig, ax = plt.subplots(figsize=(7, 4))
        _lines(ax, t, [(name, [r[key] - T0 for r in h]) for name, key in
                       (("highest", "T_max"), ("volume mean", "T_mean"), ("lowest", "T_min"))])
        ax.set_title(f"Temperature change from {T0:.6g} K", color=TEXT, loc="left", fontsize=10)
        _style(ax, "time (s)", "temperature change (K)")
        save(fig, "temperature.png")

    if problem.supports:
        fig, ax = plt.subplots(figsize=(7, 4))
        series = []
        for c in "xyz":
            total = np.array([sum(r[f"support{i + 1}_F{c}"] for i in range(len(problem.supports))) for r in h])
            if np.abs(total).max() > 0:
                series.append((f"F{c}", total / 1e3))
        _lines(ax, t, series or [("Fy", np.zeros_like(t))])
        ax.set_title("Sum of the support reactions", color=TEXT, loc="left", fontsize=10)
        _style(ax, "time (s)", "force (kN)")
        save(fig, "reactions.png")

    files.append(plot_section(out / "section.png", problem.mesh, plt))
    files.append(plot_deformed(out / "deformed.png", problem, run, plt))
    return files


def plot_section(path, mesh, plt):
    from matplotlib.collections import PolyCollection
    s = mesh.section
    fig, ax = plt.subplots(figsize=(5, 5))
    polys = [s.points[q][:, ::-1] for q in s.quads]  # draw z across, y up
    ax.add_collection(PolyCollection(polys, facecolors="#dceafa", edgecolors=SERIES[0], linewidths=0.6))
    ax.plot([0], [0], marker="+", color=TEXT, markersize=12)
    ax.set_aspect("equal")
    ax.autoscale()
    ax.set_title(f"Cross-section: {s.name}, {len(s.quads)} cells", color=TEXT, loc="left", fontsize=10)
    ax.annotate("+ centroid (the beam axis)", (0.0, -0.13), xycoords="axes fraction", color=MUTED, fontsize=8)
    _style(ax, "z (m)", "y (m)")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def plot_deformed(path, problem, run, plt):
    from matplotlib import cm, colors
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection

    mesh = problem.mesh
    d = run.peak["d"] if run.peak is not None else run.d
    fields = run.peak["fields"] if run.peak is not None else run.fields()
    when = run.peak["time"] if run.peak is not None else run.history[-1]["time"]
    u = d.reshape(-1, 3)
    span = np.ptp(mesh.nodes, axis=0).max()
    biggest = np.abs(u).max()
    scale = 0.1 * span / biggest if biggest > 0 else 1.0
    X = mesh.nodes + scale * u
    corners = mesh.elements[:, :8]
    faces = np.array([[0, 1, 2, 3], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]])
    every = corners[:, faces].reshape(-1, 4)
    owner = np.repeat(np.arange(len(corners)), 6)
    _, first, counts = np.unique(np.sort(every, axis=1), axis=0, return_index=True, return_counts=True)
    outside = first[counts == 1]
    vm = fields["von_mises"] / 1e6
    norm = colors.Normalize(vmin=0, vmax=max(vm.max(), 1e-12))
    cmap = plt.get_cmap("Blues")
    fig = plt.figure(figsize=(9, 4.5))
    ax = fig.add_subplot(projection="3d")
    polys = X[every[outside]][..., [0, 2, 1]]  # x along, z across, y up
    ax.add_collection3d(Poly3DCollection(polys, facecolors=cmap(norm(vm[owner[outside]])), edgecolors="#4a4a4a",
                                         linewidths=0.15))
    lo, hi = X.min(axis=0), X.max(axis=0)
    pad = 0.02 * (hi - lo).max()
    ax.set_xlim(lo[0] - pad, hi[0] + pad)
    ax.set_ylim(lo[2] - pad, hi[2] + pad)
    ax.set_zlim(lo[1] - pad, hi[1] + pad)
    extent = hi - lo + 2 * pad
    ax.set_box_aspect((extent[0], max(extent[2], 0.08 * extent[0]), max(extent[1], 0.08 * extent[0])))
    ax.set_xlabel("x (m)")
    ax.set_ylabel("z (m)", labelpad=8)
    ax.set_zlabel("y (m)")
    ax.set_yticks([round(lo[2], 3), round(hi[2], 3)])
    ax.set_zticks([round(lo[1], 3), round(hi[1], 3)])
    ax.view_init(elev=20, azim=-60)
    bar = fig.colorbar(cm.ScalarMappable(norm=norm, cmap=cmap), ax=ax, shrink=0.7)
    bar.set_label("von Mises stress, element mean (MPa)")
    ax.set_title(f"Deformed shape at t = {when:.4g} s, displacements x {scale:.3g}", color=TEXT, fontsize=10)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


# ==================================================================================================
# The terminal interface
# ==================================================================================================
# The terminal interface: it asks for every material parameter, the geometry of the beam,
# its supports, its loads and the analysis, then solves and writes the results.
#
#     python -m umt_beam                      # asks for everything
#     python -m umt_beam --input inputs.json  # reruns a saved set of answers without asking
#     python -m umt_beam --defaults           # takes every default (a quick demonstration)
#
# Units are SI. A value may carry a prefixed unit: 200 GPa, 150 mm, 84.1 kJ/mol, 20 kN.

PREFIXES = {
    "Pa": {"Pa": 1, "kPa": 1e3, "MPa": 1e6, "GPa": 1e9},
    "m": {"m": 1, "cm": 1e-2, "mm": 1e-3},
    "s": {"s": 1, "ms": 1e-3, "us": 1e-6},
    "N": {"N": 1, "kN": 1e3, "MN": 1e6},
    "N/m": {"N/m": 1, "kN/m": 1e3},
    "N m": {"N m": 1, "Nm": 1, "kN m": 1e3, "kNm": 1e3},
    "Pa s": {"Pa s": 1, "MPa s": 1e6, "GPa s": 1e9},
    "J/mol": {"J/mol": 1, "kJ/mol": 1e3},
    "kg/m^3": {"kg/m^3": 1},
    "K": {"K": 1},
    "kg/mol": {"kg/mol": 1, "g/mol": 1e-3},
    "W/m^3": {"W/m^3": 1},
    "Hz": {"Hz": 1},
    "m/s^2": {"m/s^2": 1},
}


class Prompter:
    """Asks one question at a time; Enter takes the default shown in brackets."""

    def __init__(self, ask=input, say=print, defaults=False):
        self.ask, self.say, self.defaults = ask, say, defaults

    def _raw(self, text, default):
        shown = f"{text} [{default}]: "
        if self.defaults:
            self.say(shown + str(default))
            return ""
        return self.ask(shown).strip()

    def line(self, text, default):
        """A raw answer ('' when the user pressed Enter)."""
        return self._raw(text, default)

    def number(self, text, default, unit="", low=None, high=None, integer=False, strict_low=False):
        label = f"{text} ({unit})" if unit else text
        while True:
            raw = self._raw(label, _show(default, unit))
            if raw == "":
                value = default
            else:
                try:
                    value = parse_number(raw, unit)
                except ValueError as exc:
                    self.say(f"  {exc}")
                    continue
            if integer:
                if value != int(value):
                    self.say("  enter a whole number")
                    continue
                value = int(value)
            if low is not None and (value < low or (strict_low and value == low)):
                self.say(f"  must be {'above' if strict_low else 'at least'} {low}")
                if self.defaults:
                    raise ValueError(f"default {default} for {text} is out of range")
                continue
            if high is not None and value > high:
                self.say(f"  must be at most {high}")
                continue
            return value

    def positive(self, text, default, unit=""):
        return self.number(text, default, unit, low=0, strict_low=True)

    def choice(self, text, options, default):
        """options: list of (value, description); returns the chosen value."""
        self.say(text)
        for i, (value, description) in enumerate(options, 1):
            self.say(f"  {i}. {description}")
        number = {v: i for i, (v, _) in enumerate(options, 1)}[default]
        while True:
            raw = self._raw("  choose", number)
            if raw == "":
                return default
            if raw.isdigit() and 1 <= int(raw) <= len(options):
                return options[int(raw) - 1][0]
            for value, description in options:
                if raw.lower() == str(value).lower():
                    return value
            self.say(f"  enter a number from 1 to {len(options)}")

    def yes(self, text, default=True):
        while True:
            raw = self._raw(text + " (y/n)", "y" if default else "n").lower()
            if raw == "":
                return default
            if raw in ("y", "yes"):
                return True
            if raw in ("n", "no"):
                return False
            self.say("  answer y or n")

    def text(self, text, default):
        raw = self._raw(text, default)
        return raw or default

    def pair(self, text, default, unit="m"):
        while True:
            raw = self._raw(f"{text} y, z ({unit})", f"{default[0]}, {default[1]}")
            if raw == "":
                return list(default)
            parts = [p for p in re.split(r"[,\s]+", raw) if p]
            try:
                if len(parts) != 2:
                    raise ValueError("enter two numbers: y, z")
                return [parse_number(parts[0], unit), parse_number(parts[1], unit)]
            except ValueError as exc:
                self.say(f"  {exc}")


def _show(value, unit):
    return f"{value:g}" if isinstance(value, (int, float)) else str(value)


def parse_number(raw, unit=""):
    """A number with an optional unit that has the expected dimension, e.g. '200 GPa'."""
    match = re.fullmatch(r"\s*([-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)\s*(.*?)\s*", raw)
    if not match:
        raise ValueError(f"{raw!r} is not a number")
    value, suffix = float(match.group(1)), match.group(2)
    if not suffix:
        return value
    table = PREFIXES.get(unit, {unit: 1} if unit else {})
    for name, factor in table.items():
        if suffix.replace(" ", "") == name.replace(" ", ""):
            return value * factor
    allowed = ", ".join(table) or "no unit"
    raise ValueError(f"unit {suffix!r} not understood here; use {allowed}")


# ------------------------------------------------------------------ the questions

SECTION_CHOICES = [
    ("rectangle", "solid rectangle"),
    ("box", "hollow rectangle (box)"),
    ("circle", "solid circle"),
    ("tube", "circular hollow section (tube)"),
    ("I", "I-section (doubly symmetric)"),
    ("T", "T-section (flange on top)"),
    ("channel", "channel (C)"),
    ("angle", "angle (L)"),
    ("custom", "any polygon you enter, with holes if you like"),
]

DIMENSIONS = {
    "width": ("width (along z)", 0.1),
    "depth": ("depth (along y)", 0.2),
    "flange_width": ("flange width", 0.15),
    "flange_thickness": ("flange thickness", 0.012),
    "web_thickness": ("web thickness", 0.008),
    "diameter": ("outside diameter", 0.1),
    "thickness": ("wall thickness", 0.01),
}


def ask_geometry(q):
    q.say("\n--- Geometry: x runs along the beam, y is up, z is sideways ---")
    length = q.positive("Beam length", 2.0, "m")
    kind = q.choice("Cross-section:", SECTION_CHOICES, "I")
    spec = {"type": kind}
    if kind == "custom":
        n = q.number("Number of outline vertices", 4, integer=True, low=3)
        defaults = [(0, 0), (0, 0.1), (0.2, 0.1), (0.2, 0.0)]
        q.say("  enter the vertices in order around the outline")
        spec["outline"] = [q.pair(f"  vertex {i + 1}", defaults[i] if i < len(defaults) else (0, 0)) for i in range(n)]
        spec["holes"] = []
        for h in range(q.number("Number of holes", 0, integer=True, low=0)):
            m = q.number(f"  vertices of hole {h + 1}", 4, integer=True, low=3)
            spec["holes"].append([q.pair(f"    vertex {i + 1}", (0, 0)) for i in range(m)])
        thin = 0.25 * min(_extent(spec["outline"]))
    else:
        names = SHAPES[kind][1]
        for name in names:
            label, default = DIMENSIONS[name]
            if kind == "angle" and name == "width":
                label, default = "horizontal leg length (along z)", 0.1
            if kind == "angle" and name == "depth":
                label, default = "vertical leg length (along y)", 0.1
            if kind == "box" and name == "flange_thickness":
                label = "top and bottom wall thickness"
            if kind == "box" and name == "web_thickness":
                label = "side wall thickness"
            if kind in ("I", "T", "channel") and name == "depth":
                default = 0.3
            spec[name] = q.positive(label, default, "m")
        thin = _thinnest(kind, spec)
    suggested = float(f"{thin:.2g}")
    q.say("  (the section mesh uses elements about this size; walls thinner than it get one element across)")
    spec["element_size"] = ask_element_size(q, kind, suggested)
    along = max(4, math.ceil(length / (2.5 * np.min(spec["element_size"]))))
    along = q.number("Elements along the length", min(along, 60), integer=True, low=1)
    shape = build_section(spec)
    props = shape.properties()
    q.say(f"  section: {len(shape.quads)} cells, area {props['area']:.4g} m^2, I_z {props['I_z']:.4g} m^4, "
          f"I_y {props['I_y']:.4g} m^4")
    return {"length": length, "section": spec, "elements_along": along}


def ask_element_size(q, kind, suggested):
    """One size, or for a rectangle two, along the depth and along the width."""
    if kind != "rectangle":
        return q.positive("Element size across the section", suggested, "m")
    while True:
        raw = q.line("Element size across the section (m; or two, along the depth and along the width, as 0.0025, 0.02)",
                     f"{suggested:g}")
        try:
            sizes = [parse_number(part.strip(), "m") for part in raw.split(",")] if raw else [suggested]
        except ValueError as exc:
            q.say(f"  {exc}")
            continue
        if len(sizes) <= 2 and min(sizes) > 0:
            return sizes[0] if len(sizes) == 1 else sizes
        q.say("  enter one or two positive sizes")


def _extent(points):
    import numpy as np
    p = np.asarray(points, float)
    return np.ptp(p, axis=0)


def _thinnest(kind, spec):
    if kind == "rectangle":
        return min(spec["width"], spec["depth"]) / 4
    if kind == "circle":
        return spec["diameter"] / 8
    if kind == "tube":
        return max(spec["thickness"], spec["diameter"] / 16)
    if kind == "angle":
        return max(spec["thickness"], max(spec["depth"], spec["width"]) / 10)
    walls = [spec[k] for k in ("flange_thickness", "web_thickness")]
    return max(min(walls), spec["depth"] / 10)


MATERIAL_FIELDS = [  # (key, question, unit, kind of value)
    ("E0", "Young's modulus E0", "Pa", "positive"),
    ("nu", "Poisson's ratio nu0", "", "poisson"),
    ("rho0", "Density rho0", "kg/m^3", "positive"),
    ("temperature", "Temperature T (uniform; initial if the field is on)", "K", "positive"),
    ("T_ref", "Reference temperature of the relaxation times", "K", "positive"),
    ("molar_mass", "Molar mass M_s", "kg/mol", "positive"),
    ("phi_c0", "Initial impulse index Phi_c", "", "index"),
    ("phi_k0", "Initial stiffness index Phi_k", "", "index"),
]
RELAXATION_FIELDS = [
    ("strength", "strength mu_j", "Pa", "positive"),
    ("tau_ref", "relaxation time at T_ref", "s", "positive"),
    ("enthalpy", "activation enthalpy H_j", "J/mol", "nonnegative"),
]
PINNING_FIELDS = [
    ("strength", "strength G_l", "Pa", "positive"),
    ("threshold", "threshold r_l0", "Pa", "nonnegative"),
    ("saturation", "saturation strain Z_l", "", "positive"),
    ("exponent", "exponent q_l in r = r0 gk^q", "", "nonnegative"),
]
MICRO_FIELDS = [
    ("yield_stress", "microscopic yield stress sigma_y", "Pa", "positive"),
    ("hardening", "hardening H", "Pa", "nonnegative"),
    ("f_max", "largest active fraction f_max", "", "fraction"),
    ("seed", "seed fraction a0", "", "seed"),
]
TAIL_FIELDS = [
    ("eta_lattice", "Lattice viscosity eta_lat (Eq. 47)", "Pa s", "nonnegative"),
    ("eta_eddy", "Eddy-current viscosity eta_eddy (Eq. 40)", "Pa s", "nonnegative"),
    ("reaction_power", "Structural reaction power D_chi, prescribed", "W/m^3", "nonnegative"),
    ("macro_yield", "Macroscopic yield stress of the steel (the law describes the body below it; "
                    "A36: at least 250 MPa)", "Pa", "positive"),
]
ACTIVATION = [("seeded", "seeded: f = f_max [a0 + (1 - a0) Phi_k]"), ("fixed", "fixed: f = f_max a0")]
REACTION_SWITCH = "Structural reaction with its own chemical energy (manuscript Eqs. 55-56)"
REACTION_FIELDS = [
    ("driving_force", "Driving force G", "J/m^3", "nonnegative"),
    ("curvature", "Curvature H of the chemical energy", "J/m^3", "nonnegative"),
    ("mobility", "Kinetic coefficient L", "m^3/(J s)", "nonnegative"),
    ("progress0", "Initial progress chi", "", "index"),
]
THERMAL_SWITCH = "Temperature field, thermoelastic damping (Sec. 10)"
THERMAL_FIELDS = [
    ("specific_heat", "specific heat c at fixed strain", "J/(kg K)", "positive"),
    ("conductivity", "thermal conductivity k", "W/(m K)", "nonnegative"),
    ("expansion", "thermal expansion alpha_T", "1/K", "nonnegative"),
]
SURFACES = [("insulated", "insulated: no heat leaves the beam"),
            ("convection", "convection to the surrounding air, held at the starting temperature")]


def benchmark_material():
    """The manuscript's illustrative benchmark (Table 3) as a material description."""
    return asdict(benchmark_parameters())


def _ask_value(q, question, value, unit, kind):
    if kind == "positive":
        return q.positive(question, value, unit)
    if kind == "nonnegative":
        return q.number(question, value, unit, low=0)
    if kind == "poisson":
        return q.number(question, value, low=-0.99, high=0.499)
    if kind == "index":
        return q.number(question, value, low=0, high=0.999)
    if kind == "fraction":
        return q.number(question, value, low=0, high=0.999, strict_low=True)
    if kind == "seed":
        return q.number(question, value, low=0, high=1, strict_low=True)
    raise ValueError(kind)


def _new_branch(family, number):
    if family == "relaxation":
        return {"name": f"relaxation {number}", "strength": 1e7, "tau_ref": 0.1, "enthalpy": 0.0}
    return {"name": f"pinning {number}", "strength": 1e9, "threshold": 1e3, "saturation": 1e-5, "exponent": 0.0}


def _ask_branches(q, m, family, count, start=0):
    fields = RELAXATION_FIELDS if family == "relaxation" else PINNING_FIELDS
    while len(m[family]) < count:
        m[family].append(_new_branch(family, len(m[family]) + 1))
    del m[family][count:]
    for i in range(start, count):
        b = m[family][i]
        q.say(f"  {family} branch {i + 1} ({b['name']})")
        for key, question, unit, kind in fields:
            b[key] = _ask_value(q, "    " + question, b[key], unit, kind)


def _ask_thermal(q, m):
    for key, question, unit, kind in THERMAL_FIELDS:
        m["thermal"][key] = _ask_value(q, "    " + question, m["thermal"][key], unit, kind)


def _ask_reaction(q, m):
    for key, question, unit, kind in REACTION_FIELDS:
        m["reaction"][key] = _ask_value(q, "    " + question, m["reaction"][key], unit, kind)


def _ask_micro(q, m):
    micro = m["micro"]
    for key, question, unit, kind in MICRO_FIELDS:
        micro[key] = _ask_value(q, "    " + question, micro[key], unit, kind)
    micro["activation"] = q.choice("    activation of new sites:", ACTIVATION, micro["activation"])


def ask_each(q, m):
    """Every material parameter, one question each."""
    for key, question, unit, kind in MATERIAL_FIELDS:
        m[key] = _ask_value(q, question, m[key], unit, kind)
    n = q.number("Number of relaxation branches (Snoek C/N, dislocation drag, ...)", len(m["relaxation"]),
                 integer=True, low=0)
    _ask_branches(q, m, "relaxation", n)
    n = q.number("Number of pinning branches (magnetic walls, dislocation breakaway, ...)", len(m["pinning"]),
                 integer=True, low=0)
    _ask_branches(q, m, "pinning", n)
    m["micro"]["enabled"] = q.yes("Microplasticity (localized slip at active sites)?", m["micro"]["enabled"])
    if m["micro"]["enabled"]:
        _ask_micro(q, m)
    for key, question, unit, kind in TAIL_FIELDS:
        m[key] = _ask_value(q, question, m.get(key, getattr(SteelParameters, key)), unit, kind)
    m["reaction"]["enabled"] = q.yes(REACTION_SWITCH + "?", m["reaction"]["enabled"])
    if m["reaction"]["enabled"]:
        _ask_reaction(q, m)
    m["thermal"]["enabled"] = q.yes(THERMAL_SWITCH + "?", m["thermal"]["enabled"])
    if m["thermal"]["enabled"]:
        _ask_thermal(q, m)
    return m


def _pretty(value, unit):
    if unit in ("Pa", "Pa s", "J/mol") and value:
        scales = {"Pa": [(1e9, "GPa"), (1e6, "MPa"), (1e3, "kPa")], "Pa s": [(1e9, "GPa s"), (1e6, "MPa s")],
                  "J/mol": [(1e3, "kJ/mol")]}[unit]
        for factor, name in scales:
            if abs(value) >= factor:
                return f"{value / factor:g} {name}"
    return f"{value:g} {unit}".strip()


def material_rows(m):
    """The numbered rows of the material table: (label, shown value, how to change it)."""
    rows = [(question, _pretty(m[key], unit), ("value", (key,), question, unit, kind))
            for key, question, unit, kind in MATERIAL_FIELDS]
    for family, fields in (("relaxation", RELAXATION_FIELDS), ("pinning", PINNING_FIELDS)):
        rows.append((f"Number of {family} branches", str(len(m[family])), ("count", family)))
        for i, b in enumerate(m[family]):
            for key, question, unit, kind in fields:
                rows.append((f"  {b['name']}: {question}", _pretty(b[key], unit),
                             ("value", (family, i, key), f"{b['name']}: {question}", unit, kind)))
    rows.append(("Microplasticity", "on" if m["micro"]["enabled"] else "off", ("switch",)))
    if m["micro"]["enabled"]:
        for key, question, unit, kind in MICRO_FIELDS:
            rows.append((f"  {question}", _pretty(m["micro"][key], unit),
                         ("value", ("micro", key), question, unit, kind)))
        rows.append(("  activation of new sites", m["micro"]["activation"], ("activation",)))
    rows += [(question, _pretty(m.get(key, getattr(SteelParameters, key)), unit), ("value", (key,), question, unit, kind))
             for key, question, unit, kind in TAIL_FIELDS]
    rows.append((REACTION_SWITCH, "on" if m["reaction"]["enabled"] else "off", ("reaction",)))
    if m["reaction"]["enabled"]:
        rows += [(f"  {question}", _pretty(m["reaction"][key], unit), ("value", ("reaction", key), question, unit, kind))
                 for key, question, unit, kind in REACTION_FIELDS]
    rows.append((THERMAL_SWITCH, "on" if m["thermal"]["enabled"] else "off", ("thermal",)))
    if m["thermal"]["enabled"]:
        rows += [(f"  {question}", _pretty(m["thermal"][key], unit), ("value", ("thermal", key), question, unit, kind))
                 for key, question, unit, kind in THERMAL_FIELDS]
    return rows


def _change(q, m, how):
    if how[0] == "value":
        _, path, question, unit, kind = how
        holder = m
        for step in path[:-1]:
            holder = holder[step]
        holder[path[-1]] = _ask_value(q, question, holder[path[-1]], unit, kind)
    elif how[0] == "count":
        family = how[1]
        before = len(m[family])
        n = q.number(f"Number of {family} branches", before, integer=True, low=0)
        _ask_branches(q, m, family, n, start=before)
    elif how[0] == "switch":
        m["micro"]["enabled"] = q.yes("Microplasticity?", m["micro"]["enabled"])
        if m["micro"]["enabled"]:
            _ask_micro(q, m)
    elif how[0] == "reaction":
        m["reaction"]["enabled"] = q.yes(REACTION_SWITCH + "?", m["reaction"]["enabled"])
        if m["reaction"]["enabled"]:
            _ask_reaction(q, m)
    elif how[0] == "thermal":
        m["thermal"]["enabled"] = q.yes(THERMAL_SWITCH + "?", m["thermal"]["enabled"])
        if m["thermal"]["enabled"]:
            _ask_thermal(q, m)
    else:
        m["micro"]["activation"] = q.choice("Activation of new sites:", ACTIVATION, m["micro"]["activation"])


def edit_table(q, m):
    """Show every material parameter, numbered; change the ones the user names until Enter."""
    while True:
        rows = material_rows(m)
        q.say("")
        for i, (label, shown, _) in enumerate(rows, 1):
            q.say(f"  {i:>2}  {label:<56} {shown}")
        raw = q.line("Numbers of the values to change (for example 1 12 20), or Enter to keep them all", "keep all")
        if raw == "":
            return m
        try:
            picks = sorted({int(p) for p in re.split(r"[,\s]+", raw) if p})
            if not all(1 <= p <= len(rows) for p in picks):
                raise ValueError
        except ValueError:
            q.say(f"  enter numbers from 1 to {len(rows)}, separated by spaces")
            continue
        # values first: a count or switch changed afterwards cannot leave a picked row pointing nowhere
        for p in sorted(picks, key=lambda p: rows[p - 1][2][0] in ("count", "switch", "reaction", "thermal")):
            _change(q, m, rows[p - 1][2])


def ask_material(q):
    q.say("\n--- Material: the ferritic-steel law of the JMPS manuscript ---")
    q.say("  The starting values are the manuscript's illustrative benchmark (Table 3), not a fitted A36 card.")
    mode = q.choice("Material parameters:", [
        ("table", "see them all in a table and change only the ones you need"),
        ("each", "enter every parameter, one question each")], "table")
    m = benchmark_material()
    while True:
        if mode == "table":
            edit_table(q, m)
        else:
            ask_each(q, m)
        try:
            parameters(m)
            return m
        except ValueError as exc:
            q.say(f"\n  These parameters are not admissible: {exc}\n  Please change them.")
            if q.defaults:
                raise


def _relaxation(b):
    """A relaxation branch from its description. An input written before the revision of Eq. (27)
    may still carry exponent 0, which changes nothing; any other value is refused."""
    b = dict(b)
    q = b.pop("exponent", 0.0)
    if q:
        raise ValueError(f"relaxation '{b.get('name', '')}' has exponent q_j = {q}: the revised Eq. (27) has "
                         "no gk factor in the relaxation time, tau_j(T) = tau_ref exp[(H/R)(1/T - 1/T_ref)]")
    return Relaxation(**b)


def parameters(m):
    micro = m["micro"]
    return SteelParameters(
        E0=m["E0"], nu=m["nu"], rho0=m["rho0"], temperature=m["temperature"], T_ref=m["T_ref"],
        molar_mass=m["molar_mass"], phi_c0=m["phi_c0"], phi_k0=m["phi_k0"],
        relaxation=[_relaxation(b) for b in m["relaxation"]],
        pinning=[Pinning(**b) for b in m["pinning"]],
        micro=Microplastic(**micro) if micro.get("enabled") else Microplastic(enabled=False),
        eta_lattice=m["eta_lattice"], eta_eddy=m["eta_eddy"], reaction_power=m["reaction_power"],
        macro_yield=m.get("macro_yield", SteelParameters.macro_yield), thermal=Thermal(**m.get("thermal", {})), reaction=Reaction(**m.get("reaction", {})),
    ).validate()


SUPPORT_CHOICES = [
    ("cantilever", "cantilever: fixed at x = 0, free at the far end"),
    ("simple", "simply supported: pinned at x = 0, roller at x = L"),
    ("fixed-fixed", "fixed at both ends"),
    ("propped", "propped cantilever: fixed at x = 0, roller at x = L"),
    ("custom", "supports where you choose"),
    ("free", "no supports (free body; dynamic analysis only)"),
    ("attached", "attached: x = 0 bonded to an elastic layer on a rigid base, free at the far end"),
]


def ask_layer(q, x):
    q.say("  the layer's springs per unit area are E/t along the beam and G/t across it; unlike a rigid clamp it")
    q.say("  leaves no singular stress at the edge of the end, so the loss there can converge with the mesh")
    out = {"x": x, "type": "layer", "thickness": q.positive("  Thickness t of the attachment layer", 0.02, "m"),
           "E": q.positive("  Young's modulus of the layer", 200e9, "Pa"),
           "nu": q.number("  Poisson's ratio of the layer", 0.3, low=0.0, high=0.49)}
    how = q.choice("Attachment layer modelled as:", [
        ("springs", "springs per unit area, E/t and G/t (fast)"),
        ("meshed", "elements of its own, linear elastic and lossless, held at the base (slower, to check the springs)")],
        "springs")
    if how == "meshed":
        out["meshed"] = q.number("  Elements through the layer's thickness", 2, integer=True, low=1)
    return out


def ask_supports(q, length):
    q.say("\n--- Supports ---")
    q.say("  fixed: every displacement of the section held; pinned: y and z held over the section and x at its")
    q.say("  centre, so the section turns freely; roller: y and z held, x free")
    kind = q.choice("Supports:", SUPPORT_CHOICES, "cantilever")
    preset = {"cantilever": [(0.0, "fixed")], "simple": [(0.0, "pinned"), (length, "roller")],
              "fixed-fixed": [(0.0, "fixed"), (length, "fixed")], "propped": [(0.0, "fixed"), (length, "roller")],
              "free": []}
    if kind == "attached":
        return kind, [ask_layer(q, 0.0)]
    if kind != "custom":
        return kind, [{"x": x, "type": t} for x, t in preset[kind]]
    out = []
    for i in range(q.number("Number of supports", 2, integer=True, low=1)):
        x = q.number(f"  support {i + 1} at x", 0.0 if i == 0 else length, "m", low=0, high=length)
        kinds = [("fixed", "fixed"), ("pinned", "pinned"), ("roller", "roller")]
        if x in (0.0, length):
            kinds.append(("layer", "layer: bonded to an elastic layer on a rigid base"))
        t = q.choice(f"  support {i + 1} type:", kinds, "pinned" if i == 0 else "roller")
        out.append(ask_layer(q, x) if t == "layer" else {"x": x, "type": t})
    return kind, out


LOAD_CHOICES = [
    ("point", "force at a section (Fx, Fy, Fz), through the centroid"),
    ("line", "force per unit length over a stretch of the beam"),
    ("moment", "moment at a section (Mx twists, My and Mz bend)"),
    ("gravity", "the beam's own weight"),
]

TIME_CHOICES = [
    ("half_sine", "half-sine pulse of duration t_d (an impact)"),
    ("triangle", "triangular pulse of duration t_d"),
    ("rectangle", "rectangular pulse of duration t_d"),
    ("constant", "constant: applied suddenly at t = 0 and held"),
    ("ramp", "ramp: rises linearly to full value at t_ramp, then holds"),
    ("harmonic", "harmonic: sin(2 pi f t)"),
    ("table", "table of (time, factor) pairs"),
]


def ask_surfaces(q, temperature):
    """The thermal boundary, asked only when the temperature field is on."""
    q.say("\n--- Outer surfaces (temperature field) ---")
    kind = q.choice("Surfaces:", SURFACES, "insulated")
    origin = q.choice("Fourier entropy of the temperature gradients, in Phi_c:", [
        ("unresolved", "keep it apart and report Phi_c as an interval (its origin is not established)"),
        ("vibration", "count it as vibration-generated (only honoured in a dynamic run from a uniform temperature)")],
        "unresolved")
    if kind == "insulated":
        return {"surfaces": "insulated", "fourier_to_phi_c": origin}
    h = q.positive(f"Heat transfer coefficient h (still air about 10, moving air 25 to 100; surroundings at "
                   f"{temperature:g} K)", 10.0, "W/(m^2 K)")
    return {"surfaces": "convection", "h": h, "fourier_to_phi_c": origin}


def ask_analysis(q, support_kind):
    q.say("\n--- Analysis ---")
    options = [("static", "static: the loads rise steadily over a duration, without inertia "
                          "(relaxation still runs on the clock)"),
               ("dynamic", "dynamic: implicit Newmark with the consistent mass; each load has a time function")]
    kind = q.choice("Analysis:", options, "dynamic" if support_kind == "free" else "static")
    if kind == "static" and support_kind == "free":
        q.say("  a free body has no static solution; using a dynamic analysis")
        kind = "dynamic"
    a = {"type": kind}
    if kind == "static":
        a["duration"] = q.positive("Duration of the loading", 1.0, "s")
        a["steps"] = q.number("Number of steps", 10, integer=True, low=1)
    else:
        a["initial"] = q.choice("Start:", [
            ("rest", "at rest, then loaded by the time functions"),
            ("release", "held still under the loads, which are removed at t = 0 (free vibration)")], "rest")
        if a["initial"] == "release":
            q.say("  before t = 0 the loads come on slowly and may be held; the material relaxes meanwhile, and "
                  "the beam's own weight stays on after the release")
            a["preload"] = {"ramp": q.positive("Time the loads take to come on", 1.0, "s"),
                            "hold": q.number("Time they are held before the release", 0.0, "s", low=0),
                            "steps": 10,
                            "tolerance": q.positive("Tolerance on the released state (the preparation's steps are "
                                                    "doubled until it settles)", 1e-2)}
        a["dt"] = q.positive("Time step dt", 1e-4, "s")
        a["steps"] = q.number("Number of steps", 200, integer=True, low=1)
    return a


def ask_loads(q, length, support_kind, analysis):
    q.say("\n--- Loads ---")
    loads = []
    tip = length if support_kind in ("cantilever", "free", "attached") else length / 2
    for i in range(q.number("Number of loads", 1, integer=True, low=0)):
        q.say(f"Load {i + 1}")
        kind = q.choice("  kind:", LOAD_CHOICES, "point")
        load = {"kind": kind}
        if kind == "point":
            load["x"] = q.number("    at x", tip, "m", low=0, high=length)
            load["force"] = [q.number(f"    F{c}", -10000.0 if c == "y" else 0.0, "N") for c in "xyz"]
        elif kind == "line":
            load["x1"] = q.number("    from x1", 0.0, "m", low=0, high=length)
            load["x2"] = q.number("    to x2", length, "m", low=load["x1"], high=length, strict_low=True)
            load["force_per_length"] = [q.number(f"    q{c}", -5000.0 if c == "y" else 0.0, "N/m") for c in "xyz"]
        elif kind == "moment":
            load["x"] = q.number("    at x", tip, "m", low=0, high=length)
            load["moment"] = [q.number(f"    M{c}", 0.0 if c != "z" else 1000.0, "N m") for c in "xyz"]
        else:
            load["g"] = q.positive("    gravitational acceleration", 9.81, "m/s^2")
            load["direction"] = [0, -1, 0]
        if analysis["type"] == "static":
            load["time"] = {"type": "ramp", "t_ramp": analysis["duration"]}
        elif analysis.get("initial") == "release":
            load["time"] = {"type": "constant"}  # held before t = 0, removed after
        else:
            load["time"] = ask_time(q)
        load["convention"] = "physical"
        loads.append(load)
    return loads


def ask_time(q):
    kind = q.choice("    time function:", TIME_CHOICES, "half_sine")
    spec = {"type": kind}
    if kind == "ramp":
        spec["t_ramp"] = q.number("      t_ramp", 0.01, "s", low=0)
    elif kind == "harmonic":
        spec["frequency"] = q.positive("      frequency f", 50.0, "Hz")
    elif kind in ("half_sine", "triangle", "rectangle"):
        spec["t_d"] = q.positive("      duration t_d", 1e-3, "s")
    elif kind == "table":
        n = q.number("      number of points", 3, integer=True, low=2)
        spec["times"], spec["values"] = [], []
        for i in range(n):
            spec["times"].append(q.number(f"      time {i + 1}", float(i), "s",
                                          low=spec["times"][-1] if spec["times"] else None,
                                          strict_low=bool(spec["times"])))
            spec["values"].append(q.number(f"      factor {i + 1}", 1.0 if i else 0.0))
    return spec


def ask_advanced(q, config, support_kind, folder=None):
    """Solver and output settings, behind one question; their defaults suit most runs."""
    length = config["geometry"]["length"]
    tip = length if support_kind in ("cantilever", "free", "attached") else length / 2
    a = config["analysis"]
    a.update({"tangent": "modified", "tolerance": 1e-8})
    if a["type"] == "dynamic":
        a.update({"beta": 0.25, "gamma": 0.5})
    output = {"monitor": [tip, 0.0, 0.0],
              "folder": folder or f"umt_beam_results/run-{datetime.datetime.now():%Y%m%d-%H%M%S}"}
    config["output"] = output
    q.say("\n--- Advanced settings ---")
    q.say(f"  monitor point ({tip:g}, 0, 0) m, no interior points traced, results in {output['folder']}, physical loads, "
          + ("Newmark beta 0.25 and gamma 0.5, " if a["type"] == "dynamic" else "")
          + "reused tangent, tolerance 1e-8")
    if not q.yes("Change any of these?", False):
        return
    output["monitor"] = [q.number("Monitor point x (its displacement is plotted over time)", tip, "m",
                                  low=0, high=length),
                         q.number("Monitor point y", 0.0, "m"), q.number("Monitor point z", 0.0, "m")]
    count = int(q.number("Interior points whose stress, Phi_c and Phi_k are traced at every step (0 for none; away "
                         "from the supports they converge with the mesh)", 0, low=0, integer=True))
    if count:
        output["probes"] = [[q.number(f"Point {i + 1} x", 0.5 * length, "m", low=0, high=length),
                             q.number(f"Point {i + 1} y", 0.0, "m"), q.number(f"Point {i + 1} z", 0.0, "m")]
                            for i in range(count)]
    output["folder"] = q.text("Results folder", output["folder"])
    for i, load in enumerate(config["loads"]):
        if load["kind"] != "gravity":
            load["convention"] = q.choice(f"Load {i + 1} impulse convention (spec Section 2):", [
                ("physical", "physical: the transmitted traction itself"),
                ("reference", "reference: transmits gc times this load (spec Eq. 3)")], "physical")
    if a["type"] == "dynamic":
        a["beta"] = q.positive("Newmark beta", 0.25)
        a["gamma"] = q.number("Newmark gamma (0.5 keeps second order)", 0.5, low=0.5)
    a["tangent"] = q.choice("Tangent:", [
        ("modified", "reuse the factorised tangent while it converges (fast)"),
        ("full", "fresh consistent tangent at every iteration")], "modified")
    a["tolerance"] = q.positive("Residual tolerance (relative)", 1e-8)


def ask_everything(q, folder=None):
    q.say("UMT 3-D beam: Galerkin finite elements (20-node hexahedra) for a beam of any cross-section,")
    q.say("with the ferritic-steel material law of the JMPS manuscript. SI units; Enter takes the default.")
    geometry = ask_geometry(q)
    material = ask_material(q)
    support_kind, supports = ask_supports(q, geometry["length"])
    thermal = ask_surfaces(q, material["temperature"]) if material["thermal"]["enabled"] else None
    analysis = ask_analysis(q, support_kind)
    loads = ask_loads(q, geometry["length"], support_kind, analysis)
    config = {"geometry": geometry, "material": material, "supports": supports, "loads": loads,
              "analysis": analysis, **({"thermal": thermal} if thermal else {})}
    ask_advanced(q, config, support_kind, folder)
    config["acceptance"] = ask_acceptance(q)
    return config


def ask_acceptance(q):
    q.say("\n--- Numerical acceptance ---")
    mode = q.choice("This run is:", [
        ("exploratory", "exploratory: one run, its results marked as not assessed for convergence"),
        ("strict", "for quoting: run again with half the time step and finer meshes (some ten times longer), and "
                   "fail unless every check passes")], "exploratory")
    if mode == "exploratory":
        return {"mode": mode}
    return {"mode": mode, "tolerance": q.positive("Largest relative change allowed in any outcome", ACCEPTANCE_TOLERANCE)}


# ------------------------------------------------------------------ building and running

def build(config):
    g = config["geometry"]
    length = float(g["length"])
    positions = [s["x"] for s in config["supports"]]
    for load in config["loads"]:
        positions += [load[k] for k in ("x", "x1", "x2") if k in load]
    monitor = config.get("output", {}).get("monitor")
    if monitor is not None:
        positions.append(monitor[0])
    shape = build_section(g["section"])
    x = stations(length, int(g["elements_along"]), positions)
    for s in config["supports"]:  # a meshed attachment layer: its elements beyond the end of the beam
        if s.get("type") == "layer" and s.get("meshed"):
            n, t = int(s["meshed"]), float(s["thickness"])
            if n < 1 or not t > 0:
                raise ValueError("a meshed attachment layer needs a positive thickness and at least one element")
            if abs(s["x"]) <= 1e-12 * length:
                x = np.concatenate([np.linspace(-t, 0.0, n + 1)[:-1], x])
            elif abs(s["x"] - length) <= 1e-12 * length:
                x = np.concatenate([x, np.linspace(length, length + t, n + 1)[1:]])
            else:
                raise ValueError("an attachment layer sits on an end of the beam")
    mesh = extrude(shape, x)
    return Problem(mesh, parameters(config["material"]), config["supports"], config["loads"], config.get("thermal"))


def run_config(config, say=print, write=True):
    problem = build(config)
    say(f"\nMesh: {len(problem.mesh.elements)} elements, {problem.model.ndof} unknowns, "
        f"{problem.model.gauss_count} Gauss points. Solving...")
    out = config.get("output", {})
    run = solve(problem, config["analysis"], out.get("monitor"), say, out.get("probes"))
    strict = config.get("acceptance", {}).get("mode", "exploratory") == "strict"
    run.acceptance = assess(config, run, convergence_studies(config, run, say) if strict else None)
    text, plots = write_all(config["output"]["folder"], config, problem, run) if write else (None, [])
    if strict and run.acceptance["status"] != "ACCEPTED":
        raise NotAccepted("\n".join(acceptance_lines(run.acceptance)))
    return problem, run, text, plots


def main(argv=None, ask=input, say=print):
    parser = argparse.ArgumentParser(prog="python umt_beam.py", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--input", help="rerun the answers saved in an inputs.json, without asking")
    parser.add_argument("--defaults", action="store_true", help="take every default without asking")
    parser.add_argument("--strict", action="store_true",
                        help="study the convergence in time step and mesh too, and fail unless every check passes")
    parser.add_argument("--output", help="results folder (overrides the saved one)")
    args, unknown = parser.parse_known_args(argv)
    if unknown and "ipykernel" not in sys.modules:  # a Jupyter kernel passes arguments of its own
        parser.error("unrecognized arguments: " + " ".join(unknown))
    if args.input:
        config = json.loads(Path(args.input).read_text())
    else:
        q = Prompter(ask, say, defaults=args.defaults)
        config = ask_everything(q, args.output)
        if not args.defaults and not q.yes("\nRun the analysis now?", True):
            path = Path(config["output"]["folder"])
            path.mkdir(parents=True, exist_ok=True)
            (path / "inputs.json").write_text(json.dumps(config, indent=2))
            say(f"Saved the answers to {path / 'inputs.json'}")
            return 0
    if args.output:
        config["output"]["folder"] = args.output
    if args.strict:
        config["acceptance"] = {"tolerance": ACCEPTANCE_TOLERANCE, **config.get("acceptance", {}), "mode": "strict"}
    try:
        _, _, text, plots = run_config(config, say)
    except (SolverError, ValueError) as exc:
        say(f"\nThe analysis stopped: {exc}")
        return 1
    say("\n" + text)
    say(f"Results are in {Path(config['output']['folder']).resolve()}")
    return 0


if __name__ == "__main__":
    status = main()
    if "ipykernel" not in sys.modules:  # a notebook cell (Colab, Jupyter) shows any exit as an exception
        sys.exit(status)
