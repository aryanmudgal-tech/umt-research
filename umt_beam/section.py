"""Cross-sections of the beam, meshed into quadrilaterals in the (y, z) plane.

y is vertical (up) and z is sideways. Every section is moved so that its centroid sits
at y = z = 0, which is the beam axis. Three meshers cover any section:

- a conforming grid for rectilinear outlines (rectangle, box, I, T, channel, angle, and
  any custom polygon whose edges all run along y or z);
- a structured polar mesh for the solid circle and the tube, with the midside nodes of
  a quadratic mesh placed on the circles;
- a Delaunay mesh split into quadrilaterals for every other polygon, with holes.
"""

import math
from dataclasses import dataclass, field

import numpy as np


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
        from umt_beam.elements import gauss_quad, quad8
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
    """A conforming quadrilateral grid over a rectilinear outline with rectilinear holes."""
    outer = _check_polygon(outer, "the outline")
    holes = [_check_polygon(h, "a hole") for h in holes]
    if not _rectilinear([outer, *holes]):
        raise ValueError("grid_mesh needs edges that run along y or z")
    every = np.vstack([outer, *holes])

    def ticks(values):
        cuts = np.unique(np.round(values, 12))
        out = [cuts[0]]
        for a, b in zip(cuts[:-1], cuts[1:]):
            n = max(1, math.ceil((b - a) / size - 1e-9))
            out.extend(np.linspace(a, b, n + 1)[1:])
        return np.array(out)

    ys, zs = ticks(every[:, 0]), ticks(every[:, 1])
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
    _positive(width=width, depth=depth, size=size)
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


def build(spec):
    """A section from its description: {"type": ..., the dimensions..., "element_size": ...}."""
    kind = spec["type"]
    size = float(spec["element_size"])
    if kind == "custom":
        return custom(spec["outline"], spec.get("holes", []), size)
    if kind not in SHAPES:
        raise ValueError(f"unknown section type {kind!r}")
    make, names = SHAPES[kind]
    return make(*[float(spec[n]) for n in names], size)
