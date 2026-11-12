"""The fixed reference mesh of the UMT finite element code.

Any mesh can be given as nodes and elements. The functions here also cut the
usual bodies: bar, rectangle, box, round_bar and pipe. Their x axis runs along the
body from 0 to its length; y is up, z sideways, both measured from the centre line.
Layers across a body are thinner toward its surface, where a crack starts. A mesh
carries named sets of nodes for supports and loads: "left end", "right end",
"left centre", "right centre" (not for a pipe, which has no centre), and "top",
"bottom", "front", "back", "surface", "inner surface" or "outer surface" as the
shape has them.
"""

import math
from dataclasses import dataclass, field

import numpy as np

from tools.umt.elements import ELEMENTS, ElementKind


@dataclass(eq=False)
class Mesh:
    nodes: np.ndarray  # (nodes, dim) material coordinates
    elements: np.ndarray  # (elements, nodes per element)
    kind: ElementKind
    sets: dict = field(default_factory=dict)  # name -> node numbers

    def __post_init__(self):
        self.nodes = np.asarray(self.nodes, dtype=float)
        self.elements = np.asarray(self.elements, dtype=int)
        if self.nodes.ndim != 2 or self.nodes.shape[1] != self.kind.dim:
            raise ValueError(f"{self.kind.name} needs {self.kind.dim} coordinates per node")
        if self.elements.ndim != 2 or self.elements.shape[1] != self.kind.nodes:
            raise ValueError(f"{self.kind.name} needs {self.kind.nodes} nodes per element")
        if self.elements.min() < 0 or self.elements.max() >= len(self.nodes):
            raise ValueError("an element refers to a node that does not exist")

    @property
    def dim(self):
        return self.kind.dim

    def gauss_geometry(self):
        """At every Gauss point of every element: position X (e, q, dim), the shape
        function gradients dN/dX (e, q, nodes, dim), and the measure w |J| (e, q)."""
        xi, weights = self.kind.gauss()
        N, dN = self.kind.shape(xi)
        corners = self.nodes[self.elements]
        jacobian = np.einsum("qnd,eni->eqid", dN, corners)
        determinant = np.linalg.det(jacobian)
        gradients = np.einsum("qnd,eqdi->eqni", dN, np.linalg.inv(jacobian))
        return np.einsum("qn,eni->eqi", N, corners), gradients, determinant * weights

    def faces(self, nodes=None):
        """The nodes of each boundary face (faces, nodes per face), or of those wholly within `nodes`."""
        local = np.array(self.kind.faces)
        every = self.elements[:, local].reshape(-1, local.shape[1])
        _, first, counts = np.unique(np.sort(every, axis=1), axis=0, return_index=True, return_counts=True)
        boundary = every[np.sort(first[counts == 1])]
        if nodes is None:
            return boundary
        return boundary[np.isin(boundary, nodes).all(axis=1)]


def quadratic(mesh, onto=None):
    """The same mesh with a node at the middle of every edge.

    onto: given (positions of the new nodes, the two end nodes of each edge), moves
    the new nodes onto a curved surface.
    """
    kind = mesh.kind
    if kind.quadratic is None:
        raise ValueError(f"{kind.name} is already quadratic")
    edges = np.array(kind.edges)
    every = np.sort(mesh.elements[:, edges].reshape(-1, 2), axis=1)
    pairs, inverse = np.unique(every, axis=0, return_inverse=True)
    middle = 0.5 * (mesh.nodes[pairs[:, 0]] + mesh.nodes[pairs[:, 1]])
    if onto is not None:
        middle = onto(middle, pairs)
    count = len(mesh.nodes)
    numbers = count + np.ravel(inverse).reshape(len(mesh.elements), len(edges))
    sets = {}
    for name, members in mesh.sets.items():
        both = np.isin(pairs, members).all(axis=1)
        sets[name] = np.concatenate([members, count + np.flatnonzero(both)])
    return Mesh(np.vstack([mesh.nodes, middle]), np.hstack([mesh.elements, numbers]), ELEMENTS[kind.quadratic], sets)


def _across(extent, count):
    """Layer edges across a body, centred on zero, thinner toward both surfaces."""
    return 0.5 * extent * np.sin(np.pi * (np.arange(count + 1) / count - 0.5))


def _sets(nodes, names):
    """Named sets from conditions on the coordinates; a tolerance keeps rounding out of it."""
    return {name: np.flatnonzero(np.abs(nodes[:, axis] - value) < tolerance) for name, axis, value, tolerance in names}


def _order(mesh, order, **options):
    if order not in (1, 2):
        raise ValueError(f"order must be 1 or 2, got {order}")
    return mesh if order == 1 else quadratic(mesh, **options)


def bar(length, divisions, order=2):
    """A line of two- or three-node elements."""
    nodes = np.linspace(0.0, length, divisions + 1)[:, None]
    elements = np.column_stack([np.arange(divisions), np.arange(divisions) + 1])
    sets = {"left end": np.array([0]), "right end": np.array([divisions])}
    return _order(Mesh(nodes, elements, ELEMENTS["line2"], sets), order)


def rectangle(length, height, nx, ny, order=2):
    """Quadrilaterals over [0, length] x [-height/2, height/2]; ny even puts nodes at mid-height."""
    if ny % 2:
        raise ValueError("the layers across the depth must be even in number, for a node at mid-height")
    y, x = np.meshgrid(_across(height, ny), np.linspace(0.0, length, nx + 1), indexing="ij")
    nodes = np.column_stack([x.ravel(), y.ravel()])
    number = lambda i, j: (nx + 1) * j + i
    i, j = np.meshgrid(np.arange(nx), np.arange(ny), indexing="ij")
    elements = np.column_stack([e.ravel() for e in (number(i, j), number(i + 1, j), number(i + 1, j + 1), number(i, j + 1))])
    tolerance = 1e-9 * max(length, height)
    sets = _sets(nodes, [("left end", 0, 0.0, tolerance), ("right end", 0, length, tolerance),
                         ("top", 1, 0.5 * height, tolerance), ("bottom", 1, -0.5 * height, tolerance)])
    sets["left centre"] = np.array([number(0, ny // 2)])
    sets["right centre"] = np.array([number(nx, ny // 2)])
    return _order(Mesh(nodes, elements, ELEMENTS["quad4"], sets), order)


def _extruded(section, cells, length, nx, sets_of_section):
    """Hexahedra from the quadrilaterals of a cross-section in (y, z), carried along x."""
    count = len(section)
    x = np.linspace(0.0, length, nx + 1)
    nodes = np.column_stack([np.repeat(x, count), np.tile(section, (nx + 1, 1))])
    layers = np.arange(nx)[:, None, None]
    elements = np.concatenate([cells + layers * count, cells + (layers + 1) * count], axis=2).reshape(-1, 8)
    sets = {"left end": np.arange(count), "right end": nx * count + np.arange(count)}
    for name, members in sets_of_section.items():
        sets[name] = (np.arange(nx + 1)[:, None] * count + members).ravel()
    centre = int(np.argmin(np.abs(section).sum(axis=1)))
    sets["left centre"] = np.array([centre])
    sets["right centre"] = np.array([nx * count + centre])
    return Mesh(nodes, elements, ELEMENTS["hex8"], sets)


def box(length, height, width, nx, ny, nz, order=2):
    """Hexahedra over a rectangular bar; ny and nz even put a node on the centre line."""
    if ny % 2 or nz % 2:
        raise ValueError("the layers across the section must be even in number, for a node on the centre line")
    z, y = np.meshgrid(_across(width, nz), _across(height, ny), indexing="ij")
    section = np.column_stack([y.ravel(), z.ravel()])
    number = lambda i, j: (ny + 1) * j + i
    i, j = np.meshgrid(np.arange(ny), np.arange(nz), indexing="ij")
    cells = np.column_stack([e.ravel() for e in (number(i, j), number(i + 1, j), number(i + 1, j + 1), number(i, j + 1))])
    tolerance = 1e-9 * max(height, width)
    faces = _sets(section, [("top", 0, 0.5 * height, tolerance), ("bottom", 0, -0.5 * height, tolerance),
                            ("front", 1, 0.5 * width, tolerance), ("back", 1, -0.5 * width, tolerance)])
    return _order(_extruded(section, cells, length, nx, faces), order)


def _disk(radius, core, rings):
    """Quadrilaterals filling a circle: a square core and four curved blocks around it.

    A centre without a singular point: every cell is a proper quadrilateral.
    Returns (points (n, 2), cells (m, 4), the numbers of the points on the rim).
    """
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
        angle = ticks * math.pi / 4 + turn
        outer = radius * np.column_stack([np.cos(angle), np.sin(angle)])
        block = (inner[None] + across[:, None, None] * (outer - inner)[None]).reshape(-1, 2)
        points.append(block)
        number = lambda i, j: start + (core + 1) * j + i
        cells += [(number(i, j), number(i, j + 1), number(i + 1, j + 1), number(i + 1, j))
                  for j in range(rings) for i in range(core)]
        start += len(block)
    points = np.vstack(points)
    # the blocks repeat the nodes they share: keep one of each
    _, first, inverse = np.unique(np.round(points / radius, 9), axis=0, return_index=True, return_inverse=True)
    inverse = np.ravel(inverse)
    return points[first], inverse[np.array(cells)], np.flatnonzero(np.hypot(*points[first].T) > radius * (1 - 1e-9))


def round_bar(length, diameter, nx, core, rings, order=2):
    """Hexahedra over a solid round bar; core is the cells across the square centre, and must be even."""
    if core % 2:
        raise ValueError("the core must be an even number of cells across, for a node on the centre line")
    radius = 0.5 * diameter
    section, cells, rim = _disk(radius, core, rings)
    mesh = _extruded(section, cells, length, nx, {"surface": rim})

    def onto_the_rim(middle, pairs):
        on_rim = np.isin(pairs, mesh.sets["surface"]).all(axis=1)
        reach = np.hypot(middle[on_rim, 1], middle[on_rim, 2])[:, None]
        middle[on_rim, 1:] *= radius / reach
        return middle

    return _order(mesh, order, onto=onto_the_rim)


def _annulus(inner, outer, layers, sectors):
    """Quadrilaterals filling a ring between two radii, numbered counterclockwise as the other sections are.

    The layers through the wall are thinner toward both surfaces. Returns (points (n, 2), cells (m, 4),
    the numbers of the points on the inner rim, and on the outer rim).
    """
    radii = inner + (outer - inner) * (0.5 + _across(1.0, layers))
    angles = 2 * math.pi * np.arange(sectors) / sectors
    points = np.column_stack([np.outer(radii, np.cos(angles)).ravel(), np.outer(radii, np.sin(angles)).ravel()])
    number = lambda i, j: i * sectors + j % sectors
    cells = np.array([(number(i, j), number(i + 1, j), number(i + 1, j + 1), number(i, j + 1))
                      for i in range(layers) for j in range(sectors)])
    return points, cells, np.arange(sectors), layers * sectors + np.arange(sectors)


def pipe(length, outer_diameter, thickness, nx, layers, sectors, order=2):
    """Hexahedra over a circular hollow section: layers through the wall, sectors around it.

    The sectors are a multiple of four, so that nodes lie at the top, bottom and sides of
    every section, where the supports hold a pipe. A quadratic mesh has its midside nodes
    on the circles of their wall, so the bore and the outside are round, not faceted.
    """
    outer = 0.5 * outer_diameter
    inner = outer - thickness
    if not 0 < inner < outer:
        raise ValueError("the wall must be thinner than the radius and thicker than nothing")
    if sectors < 4 or sectors % 4:
        raise ValueError("the sectors around a pipe must be a multiple of four, for nodes at its top, bottom and sides")
    if layers < 1:
        raise ValueError("a pipe needs at least one layer through its wall")
    section, cells, inner_rim, outer_rim = _annulus(inner, outer, layers, sectors)
    mesh = _extruded(section, cells, length, nx, {"inner surface": inner_rim, "outer surface": outer_rim})
    del mesh.sets["left centre"], mesh.sets["right centre"]  # nothing stands at the centre of a pipe

    def onto_the_circles(middle, pairs):
        ends = np.hypot(mesh.nodes[pairs, 1], mesh.nodes[pairs, 2])  # (edges, 2): the radius of each end
        around = np.abs(ends[:, 0] - ends[:, 1]) < 1e-9 * outer  # both ends on one circle: an edge around the wall
        reach = np.hypot(middle[around, 1], middle[around, 2])[:, None]
        middle[around, 1:] *= ends[around, :1] / reach
        return middle

    return _order(mesh, order, onto=onto_the_circles)

