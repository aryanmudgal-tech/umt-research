"""The elements of the UMT finite element code: shape functions on natural coordinates.

Section 6 of the formulation (agent/reference/fem_formulation.md) interpolates the
displacement on a fixed reference mesh, u = N d. These are the N: a line, a
quadrilateral and a hexahedron, each with linear or quadratic (serendipity) shape
functions, for a body meshed in one, two or three dimensions. They are plain
continuum elements, so no kinematic assumption enters: a beam is a body of a
certain shape, not a kind of element.

One formula gives all six. With natural coordinates xi in [-1, 1] and a node at a
in {-1, 0, 1} per direction, the factor for one direction is (1 + a xi) / 2, or
(1 - xi^2) where a = 0, and a corner of a quadratic element is multiplied by
(a . xi - (dim - 1)).

Nodes are numbered corners first, then one midside node per edge in the order of
`edges`, so a linear mesh turns quadratic by adding those nodes (tools/umt/mesh.py).
"""

from dataclasses import dataclass
from itertools import product

import numpy as np

_CORNERS = {
    1: [(-1,), (1,)],
    2: [(-1, -1), (1, -1), (1, 1), (-1, 1)],
    3: [(-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)],
}
_EDGES = {
    1: ((0, 1),),
    2: ((0, 1), (1, 2), (2, 3), (3, 0)),
    3: ((0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6), (6, 7), (7, 4), (0, 4), (1, 5), (2, 6), (3, 7)),
}
_FACES = {
    1: ((0,), (1,)),
    2: ((0, 1), (1, 2), (2, 3), (3, 0)),
    3: ((0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)),
}
_NAMES = {1: ("line2", "line3"), 2: ("quad4", "quad8"), 3: ("hex8", "hex20")}


@dataclass(frozen=True, eq=False)
class ElementKind:
    name: str
    dim: int
    natural: np.ndarray  # (nodes, dim), the nodes in natural coordinates
    edges: tuple  # pairs of corners, in the order of the midside nodes
    faces: tuple  # the nodes of each boundary face, numbered as its facet element
    facet: str | None  # the element a face is, None for the end of a line
    quadratic: str | None  # the element this one becomes with midside nodes, None if it is quadratic
    points: int  # Gauss points per direction

    @property
    def nodes(self):
        return len(self.natural)

    def shape(self, xi):
        """N (points, nodes) and dN/dxi (points, nodes, dim) at natural coordinates xi (points, dim)."""
        x = np.asarray(xi, dtype=float).reshape(-1, self.dim)[:, None, :]
        a = self.natural[None]
        middle = a == 0
        factor = np.where(middle, 1 - x**2, 1 + a * x)
        slope = np.where(middle, -2 * x, a.astype(float))
        scale = 0.5 ** (~middle).sum(axis=2)
        others = np.stack([np.delete(factor, d, axis=2).prod(axis=2) for d in range(self.dim)], axis=2)
        N = scale * factor.prod(axis=2)
        dN = scale[..., None] * slope * others
        if self.quadratic is None:
            corner = ~middle.any(axis=2)
            extra = (a * x).sum(axis=2) - (self.dim - 1)
            dN = np.where(corner[..., None], dN * extra[..., None] + N[..., None] * a, dN)
            N = np.where(corner, N * extra, N)
        return N, dN

    def gauss(self):
        """Gauss points (points, dim) and weights over the natural element."""
        x, w = np.polynomial.legendre.leggauss(self.points)
        where = np.array(list(product(x, repeat=self.dim)))
        return where, np.array([np.prod(c) for c in product(w, repeat=self.dim)])


def _kinds(dim):
    corners = np.array(_CORNERS[dim], dtype=int)
    edges = _EDGES[dim]
    linear, quadratic = _NAMES[dim]
    facets = _NAMES.get(dim - 1, (None, None))
    midside = {frozenset(edge): len(corners) + k for k, edge in enumerate(edges)}
    if dim == 1:
        quadratic_faces = _FACES[dim]
    else:
        quadratic_faces = tuple(
            tuple(face) + tuple(midside[frozenset((face[k], face[(k + 1) % len(face)]))] for k in range(len(face)))
            if len(face) > 2
            else tuple(face) + (midside[frozenset(face)],)
            for face in _FACES[dim]
        )
    middles = np.array([(corners[a] + corners[b]) // 2 for a, b in edges], dtype=int)
    return (
        ElementKind(linear, dim, corners, edges, _FACES[dim], facets[0], quadratic, 2),
        ElementKind(quadratic, dim, np.vstack([corners, middles]), edges, quadratic_faces, facets[1], None, 3),
    )


ELEMENTS = {kind.name: kind for dim in (1, 2, 3) for kind in _kinds(dim)}
