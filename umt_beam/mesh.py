"""The beam as a body: a cross-section carried along x into 20-node hexahedra.

x runs along the beam from 0 to its length; y and z are the section's axes, measured
from its centroid. Corner stations are the planes x = x_k where the section's corner and
midside nodes sit; supports and section loads are placed on stations, so the stations
include every position the user names.
"""

from dataclasses import dataclass

import numpy as np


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
