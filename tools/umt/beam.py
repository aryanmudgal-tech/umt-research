"""Three-dimensional Timoshenko beam elements on the UMT finite element equations, with fibre sections.

The professor asked for a 3d Timoshenko beam element (2026-11-11). It is Eq. (14)
of the formulation with Timoshenko kinematics put into the weak form: every cross
section stays plane but may turn apart from the centre line, so the beam deforms
in shear. Each node has three displacements and three rotations,

    d = [u, v, w, theta_x, theta_y, theta_z] per node,

and a point of the section at (y, z) moves by

    u - y theta_z + z theta_y,    v - z theta_x,    w + y theta_x.

That one displacement field gives N, and its derivative B, so that M, K_k, f_elastic
and f_ext are the integrals of Eqs. (9)-(13) as tools/umt/fem.py writes them, with
the same g_k = 1 - Phi_k inside the stiffness and none in the mass.

The section is cut into fibres, and the integrals run over every fibre at every
Gauss point along the elements, so the TSI is a value at every fibre: in bending
the outer fibres degrade first, which is where fatigue starts. The strain at a
fibre is

    [e_xx, g_xy, g_xz, g_xy of twist, g_xz of twist]
    = [u' - y theta_z' + z theta_y',  v' - theta_z,  w' + theta_y,  -z theta_x',  y theta_x'],

with C0 = diag(E, k G, k G, j G, j G). The shear of bending is the same over the
section, as Timoshenko assumes, so k is the shear coefficient of the section; the
twist is that of a circle, so j = J / I_p carries the torsion constant of a
rectangle (j = 1 for a circle). Both are properties of linear elasticity, not
beam formulas. The von Mises stress of a fibre adds the two shears in each plane.

Elements are lines of two or three nodes with reduced integration, one and two
Gauss points, which keeps a slender beam from locking in shear. BeamBody answers
everything fem.static, fem.vibration, fem.transient and fatigue.fatigue ask of a
body, so the beam is solved, checked and taken through fatigue as the continuum is.
"""

import math
from dataclasses import dataclass, field

import numpy as np
from scipy import sparse

from tools.umt import fem
from tools.umt.elements import ELEMENTS
from tools.umt.fatigue_beam import RoundSection

PER_NODE = 6
COMPONENTS = 5
# (strain component, nodal unknown, which of N and dN/dx, the fibre's lever: 1, y, z, -y or -z)
_STRAIN = (
    (0, 0, "dN", "1"), (0, 5, "dN", "-y"), (0, 4, "dN", "z"),
    (1, 1, "dN", "1"), (1, 5, "N", "-1"),
    (2, 2, "dN", "1"), (2, 4, "N", "1"),
    (3, 3, "dN", "-z"),
    (4, 3, "dN", "y"),
)
# (displacement component, nodal unknown, lever)
_DISPLACEMENT = ((0, 0, "1"), (0, 5, "-y"), (0, 4, "z"), (1, 1, "1"), (1, 3, "-z"), (2, 2, "1"), (2, 3, "y"))


@dataclass(frozen=True)
class Section:
    """A cross-section cut into fibres, with the elastic factors of its shear and twist."""

    y: np.ndarray
    z: np.ndarray
    area: np.ndarray
    shear: float  # k
    twist: float  # j = J / I_p

    @property
    def fibres(self):
        return len(self.area)


def round_section(diameter, poisson, rings=12, sectors=32):
    """A solid circle, its rings thinner toward the surface (fatigue_beam.RoundSection)."""
    y, z, area = RoundSection(diameter, rings, sectors).fibres()
    return Section(y, z, area, shear=6 * (1 + poisson) / (7 + 6 * poisson), twist=1.0)


def _graded(size, count):
    """Edges across a size, closer together toward both faces: count layers, an even number."""
    half = count // 2
    edges = 0.5 * size * np.sin(0.5 * np.pi * np.arange(half + 1) / half)
    return np.concatenate([-edges[::-1], edges[1:]])


def rectangle_section(height, width, poisson, across=16):
    """A solid rectangle, height along y and width along z, its fibres thinner toward the faces."""
    ey, ez = _graded(height, across), _graded(width, across)
    cy, cz = 0.5 * (ey[:-1] + ey[1:]), 0.5 * (ez[:-1] + ez[1:])
    dy, dz = np.diff(ey), np.diff(ez)
    y, z = (a.ravel() for a in np.meshgrid(cy, cz, indexing="ij"))
    area = np.outer(dy, dz).ravel()
    long, short = max(height, width), min(height, width)
    odd = np.arange(1, 40, 2)
    torsion = long * short**3 * (1 / 3 - 64 / np.pi**5 * short / long * (np.tanh(odd * np.pi * long / (2 * short)) / odd**5).sum())
    polar = height * width * (height**2 + width**2) / 12
    return Section(y, z, area, shear=10 * (1 + poisson) / (12 + 11 * poisson), twist=torsion / polar)


@dataclass
class BeamMesh:
    """Nodes along x, in three coordinates so that they stand among the fibres; the end node sets."""

    nodes: np.ndarray
    elements: np.ndarray
    sets: dict = field(default_factory=dict)


def _lever(name, y, z):
    return {"1": np.ones_like(y), "-1": -np.ones_like(y), "y": y, "-y": -y, "z": z, "-z": -z}[name]


class BeamBody(fem.Body):
    """A beam of Timoshenko elements with fibre sections, standing in for fem.Body everywhere it is used."""

    per_node = PER_NODE

    def __init__(self, length, elements, section, material, order=2):
        if order not in (1, 2):
            raise ValueError(f"order must be 1 or 2, got {order}")
        if elements < 1:
            raise ValueError("a beam needs at least one element")
        kind = ELEMENTS["line2" if order == 1 else "line3"]
        count = order * elements + 1
        x = np.linspace(0.0, length, count)
        # the corners of element e are nodes order*e and order*(e+1), its middle node order*e + 1
        first = order * np.arange(elements)
        connect = np.column_stack([first, first + order] + ([first + 1] if order == 2 else []))
        self.line_kind, self.section = kind, section
        self.mesh = BeamMesh(np.column_stack([x, np.zeros(count), np.zeros(count)]), connect,
                             {"left end": np.array([0]), "right end": np.array([count - 1])})
        self.material = material
        self.dim, self.ncomp = 3, COMPONENTS
        self.ndof = PER_NODE * count
        modulus, shear_modulus = material.modulus, material.modulus / (2 * (1 + material.poisson))
        self.C0 = np.diag([modulus, section.shear * shear_modulus, section.shear * shear_modulus,
                           section.twist * shear_modulus, section.twist * shear_modulus])

        xi, weight = np.polynomial.legendre.leggauss(order)  # reduced integration: no shear locking
        values, slopes = kind.shape(xi[:, None])  # (gauss, nodes), (gauss, nodes, 1)
        coords = x[connect]  # (elements, nodes)
        jacobian = np.einsum("gn,en->eg", slopes[..., 0], coords)
        gradient = slopes[None, :, :, 0] / jacobian[..., None]  # dN/dx: (elements, gauss, nodes)
        along = np.einsum("gn,en->eg", values, coords)
        ne, ng, nn, nf = elements, len(xi), connect.shape[1], section.fibres
        self.points = np.column_stack([np.repeat(along.ravel(), nf), np.tile(section.y, ne * ng),
                                       np.tile(section.z, ne * ng)])
        self.volume = (np.outer((jacobian * weight).ravel(), section.area)).ravel()

        point = np.arange(ne * ng * nf).reshape(ne, ng, nf, 1)
        y = np.broadcast_to(section.y[None, None, :, None], (ne, ng, nf, nn))
        z = np.broadcast_to(section.z[None, None, :, None], (ne, ng, nf, nn))
        node = np.broadcast_to(connect[:, None, None, :], (ne, ng, nf, nn))
        shapes = {"N": np.broadcast_to(values[None, :, None, :], (ne, ng, nf, nn)),
                  "dN": np.broadcast_to(gradient[:, :, None, :], (ne, ng, nf, nn))}

        def assemble(table, size, use):
            rows, columns, data = [], [], []
            for entry in table:
                component, unknown = entry[0], entry[1]
                which, lever = (entry[2], entry[3]) if use else ("N", entry[2])
                rows.append(np.broadcast_to(point * size + component, node.shape).ravel())
                columns.append((node * PER_NODE + unknown).ravel())
                data.append((shapes[which] * _lever(lever, y, z)).ravel())
            total = ne * ng * nf
            return sparse.csr_matrix((np.concatenate(data), (np.concatenate(rows), np.concatenate(columns))),
                                     shape=(total * size, self.ndof))

        self.B = assemble(_STRAIN, COMPONENTS, True)
        self.N = assemble(_DISPLACEMENT, 3, False)
        self._CB = self._blocks(self.C0) @ self.B

    def translation(self, direction):
        r = np.zeros(self.ndof)
        r[direction::PER_NODE] = 1.0
        return r

    def rigid_modes(self):
        """Three translations and three turns of the whole beam, each straining nothing."""
        x = self.mesh.nodes[:, 0]
        scale = max(np.ptp(x), 1e-300)  # turns of size 1 / length move the ends by about 1, as a translation does
        centred = (x - x.mean()) / scale
        modes = [self.translation(direction) for direction in range(3)]
        for unknown, moved, sign in ((3, None, 0.0), (4, 2, -1.0), (5, 1, 1.0)):
            mode = np.zeros(self.ndof)
            mode[unknown::PER_NODE] = 1.0 / scale  # the section turns with the slope of the line it moves
            if moved is not None:
                mode[moved::PER_NODE] = sign * centred
            modes.append(mode)
        return np.column_stack(modes)

    def traction(self, nodes, t):
        """A traction t on the end sections at these nodes: the forces and moments it puts on them.

        t is a vector or a function of the positions (points, 3) of the fibres of the section.
        """
        ends = {int(n) for name in ("left end", "right end") for n in self.mesh.sets[name]}
        nodes = np.atleast_1d(np.asarray(nodes, dtype=int))
        if not len(nodes) or not set(nodes.tolist()) <= ends:
            raise ValueError("a beam takes a traction on its end sections only: give a load along it instead")
        s = self.section
        force = np.zeros(self.ndof)
        for node in nodes:
            X = np.column_stack([np.full(s.fibres, self.mesh.nodes[node, 0]), s.y, s.z])
            pull = t(X) if callable(t) else np.asarray(t, dtype=float)
            pull = np.broadcast_to(pull, (s.fibres, 3)) * s.area[:, None]
            tx, ty, tz = pull.T
            force[PER_NODE * node: PER_NODE * node + PER_NODE] += [
                tx.sum(), ty.sum(), tz.sum(), (s.y * tz - s.z * ty).sum(), (s.z * tx).sum(), (-s.y * tx).sum()]
        return force

    def equivalent_stress(self, s):
        """The von Mises stress of each fibre, its bending and twisting shears added in each plane."""
        s = np.asarray(s, dtype=float)
        normal, shear_y, shear_z = s[:, 0], s[:, 1] + s[:, 3], s[:, 2] + s[:, 4]
        return np.sqrt(normal**2 + 3 * (shear_y**2 + shear_z**2))

    def describe_section(self):
        return f"{self.section.fibres} fibres in each section"


def simply_supported(body):
    """A pin at the left end, holding it in place and against twisting, and a roller at the right end."""
    supports = fem.Supports(body)
    for unknown in (0, 1, 2, 3):
        supports.fix(body.mesh.sets["left end"], unknown)
    for unknown in (1, 2):
        supports.fix(body.mesh.sets["right end"], unknown)
    return supports


def cantilever(body):
    supports = fem.Supports(body)
    for unknown in range(PER_NODE):
        supports.fix(body.mesh.sets["left end"], unknown)
    return supports
