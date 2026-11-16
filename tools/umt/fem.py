"""The finite element equations of unified mechanics theory, for any body.

The Galilean-invariant formulation (agent/reference/fem_formulation.md) gives, for
a small-strain solid on a fixed reference mesh with u = N d and e = B d,

    M d'' + f_elastic(d, Phi_k) + f_diss(d', Phi_c, state) = f_ext      Eq. (14)

    M          = integral of rho0 N^T N dV0                             Eq. (9), no TSI in it
    f_elastic  = integral of B^T g_k s0 dV0 = K_k d,  s0 = C0 B d       Eqs. (10), (11)
    K_k        = integral of B^T g_k C0 B dV0                           Eq. (11)
    f_diss     = integral of B^T g_c s_v0(B d'; state) dV0              Eq. (12)
    C_c        = integral of B^T g_c H0 B dV0, for s_v0 = H0 B d'       Eq. (16)
    f_ext      = integral of N^T b0 dV0 + integral of N^T t dA0         Eq. (13)

with g_k = 1 - Phi_k and g_c = 1 - Phi_c. This module is those lines. Body holds
N and B as sparse matrices over every Gauss point of the mesh, so each integral
above is one matrix product; the TSI is a value at every Gauss point. The element
(tools/umt/elements.py) and the mesh (tools/umt/mesh.py) can be any of the line,
quadrilateral or hexahedral ones: a beam is a body with a shape and supports, and
nothing here knows it is one.

Three ways of solving Eq. (14):

    static      d'' = d' = 0:          K_k d = f_ext
    vibration   f_diss = f_ext = 0:    K_k phi = omega^2 M phi
    transient   all of it in time, by the average-acceleration rule. K_k and C_c may
                change from step to step; as Section 7 says, that adds no K_k' d or
                C_c' d' to the balance at an instant.

Fully reversed fatigue, where Phi_k is driven by the load over many cycles, is in
tools/umt/fatigue.py.

Dissipation is off unless asked for: dissipation=None means sigma_v0 = 0. Given
as an array it is H0 of Eq. (15), of the size of the strain vector; given as a
function, it is any response s_v0(rate), and Eq. (12) is kept as it stands.

The strain vector is [e11], [e11, e22, g12] or [e11, e22, e33, g23, g13, g12],
with engineering shear strains g, so that s . e is the tensor power (Section 6).

Units are the caller's; SI throughout this repository. Supports are fixed in time.
Deterministic and offline.
"""

from dataclasses import dataclass

import numpy as np
from scipy import sparse
from scipy import linalg
from scipy.sparse import linalg as sparse_linalg

from tools.umt.elements import ELEMENTS

_COMPONENTS = {1: 1, 2: 3, 3: 6}
# (place in the strain vector, displacement direction, gradient direction)
_STRAIN = {
    1: ((0, 0, 0),),
    2: ((0, 0, 0), (1, 1, 1), (2, 0, 1), (2, 1, 0)),
    3: ((0, 0, 0), (1, 1, 1), (2, 2, 2), (3, 1, 2), (3, 2, 1), (4, 0, 2), (4, 2, 0), (5, 0, 1), (5, 1, 0)),
}
BETA, GAMMA = 0.25, 0.5  # the average-acceleration rule
TOLERANCE = 1e-10  # of the balance, relative to the largest force in it
MAX_ITERATIONS = 25


@dataclass(frozen=True)
class Elastic:
    """The pristine linear-elastic response, C0 of Eq. (11), and the reference density."""

    modulus: float
    poisson: float
    density: float
    plane: str = "stress"  # for a two-dimensional body: "stress" or "strain"

    def matrix(self, dim):
        """C0 for the strain vector of a body of this many dimensions."""
        E, nu = self.modulus, self.poisson
        mu = E / (2 * (1 + nu))
        if dim == 1:
            return np.array([[float(E)]])
        if dim == 2:
            if self.plane == "stress":
                a, b = E / (1 - nu**2), E * nu / (1 - nu**2)
            elif self.plane == "strain":
                c = E / ((1 + nu) * (1 - 2 * nu))
                a, b = c * (1 - nu), c * nu
            else:
                raise ValueError(f'plane must be "stress" or "strain", got {self.plane!r}')
            return np.array([[a, b, 0.0], [b, a, 0.0], [0.0, 0.0, mu]])
        lam = 2 * mu * nu / (1 - 2 * nu)
        C = np.zeros((6, 6))
        C[:3, :3] = lam
        C[np.arange(3), np.arange(3)] = lam + 2 * mu
        C[np.arange(3, 6), np.arange(3, 6)] = mu
        return C


class Body:
    """A solid on its reference mesh: the integrals of Eqs. (9)-(13) and (16).

    section: the thickness of a two-dimensional body or the area of a
    one-dimensional one, a number or a function of positions (points, dim).
    A three-dimensional body has no use for it.
    """

    def __init__(self, mesh, material, section=1.0):
        self.mesh, self.material = mesh, material
        self.dim = mesh.dim
        self.ncomp = _COMPONENTS[self.dim]
        self.ndof = self.dim * len(mesh.nodes)
        self.section = section if self.dim < 3 else 1.0
        self.C0 = material.matrix(self.dim)
        X, gradients, measure = mesh.gauss_geometry()
        if (measure <= 0).any():
            raise ValueError("an element of the mesh is inverted or flat: its nodes are out of order")
        self.points = X.reshape(-1, self.dim)
        self.volume = measure.ravel() * self._section_at(self.points)
        self.N, self.B = self._interpolation(gradients)
        self._CB = self._blocks(self.C0) @ self.B

    def _section_at(self, positions):
        if callable(self.section):
            return np.asarray(self.section(positions), dtype=float)
        return np.full(len(positions), float(self.section))

    def _interpolation(self, gradients):
        """The sparse N (dim per point, ndof) and B (ncomp per point, ndof) of Section 6."""
        kind, elements, dim = self.mesh.kind, self.mesh.elements, self.dim
        N_values, _ = kind.shape(kind.gauss()[0])
        count, per_element, nodes = gradients.shape[:3]
        where = np.arange(count * per_element).reshape(count, per_element, 1)
        shape = (count, per_element, nodes)
        node = np.broadcast_to(elements[:, None, :], shape)
        rows, columns, values = [], [], []
        for direction in range(dim):
            rows.append(np.broadcast_to(where * dim + direction, shape).ravel())
            columns.append((node * dim + direction).ravel())
            values.append(np.broadcast_to(N_values[None], shape).ravel())
        size = count * per_element
        N = sparse.csr_matrix(
            (np.concatenate(values), (np.concatenate(rows), np.concatenate(columns))), shape=(size * dim, self.ndof)
        )
        rows, columns, values = [], [], []
        for component, direction, gradient in _STRAIN[dim]:
            rows.append(np.broadcast_to(where * self.ncomp + component, shape).ravel())
            columns.append((node * dim + direction).ravel())
            values.append(gradients[..., gradient].ravel())
        B = sparse.csr_matrix(
            (np.concatenate(values), (np.concatenate(rows), np.concatenate(columns))),
            shape=(size * self.ncomp, self.ndof),
        )
        return N, B

    def _blocks(self, matrix):
        """The same small matrix at every Gauss point."""
        return sparse.kron(sparse.identity(len(self.volume), format="csr"), sparse.csr_matrix(matrix), format="csr")

    def _weights(self, weight):
        return sparse.diags(np.repeat(weight, self.ncomp), format="csr")

    def tsi(self, value, t=0.0):
        """A TSI at every Gauss point, from a number, an array of them or a function of (positions, t)."""
        phi = value(self.points, t) if callable(value) else value
        phi = np.broadcast_to(np.asarray(phi, dtype=float), self.volume.shape)
        if phi.min() < 0 or phi.max() >= 1:
            raise ValueError(f"a TSI must lie in 0 <= Phi < 1, got values from {phi.min()} to {phi.max()}")
        return phi

    def translation(self, direction):
        """r_V of Section 8 for a unit velocity along one axis."""
        r = np.zeros(self.ndof)
        r[direction :: self.dim] = 1.0
        return r

    def rigid_modes(self):
        """The motions that strain nothing, as columns: translations, then rotations."""
        modes = [self.translation(direction) for direction in range(self.dim)]
        X = self.mesh.nodes
        centred = (X - X.mean(axis=0)) / max(np.ptp(X, axis=0).max(), 1e-300)
        for a in range(self.dim):
            for b in range(a + 1, self.dim):
                mode = np.zeros(self.ndof)
                mode[a :: self.dim] = -centred[:, b]
                mode[b :: self.dim] = centred[:, a]
                modes.append(mode)
        return np.column_stack(modes)

    def mass(self):
        """M, Eq. (9). It takes no TSI: the formulation removes the degradation of inertia."""
        density = np.repeat(self.material.density * self.volume, self.dim)
        return (self.N.T @ sparse.diags(density, format="csr") @ self.N).tocsr()

    def stiffness(self, phi_k=0.0):
        """K_k, Eq. (11)."""
        return (self.B.T @ self._weights((1 - self.tsi(phi_k)) * self.volume) @ self._CB).tocsr()

    def damping(self, H0, phi_c=0.0):
        """C_c, Eq. (16)."""
        weights = self._weights((1 - self.tsi(phi_c)) * self.volume)
        return (self.B.T @ weights @ self._blocks(H0) @ self.B).tocsr()

    def strain(self, d):
        """The strain vector at every Gauss point (points, ncomp); of d', the strain rate."""
        return (self.B @ d).reshape(-1, self.ncomp)

    def pristine_stress(self, d):
        """s0 = C0 B d at every Gauss point: the stress before the structural TSI multiplier."""
        return self.strain(d) @ self.C0.T

    def carried_stress(self, d, phi_k=0.0):
        """(1 - Phi_k) s0: the elastic part of the total stress of Section 5."""
        return (1 - self.tsi(phi_k))[:, None] * self.pristine_stress(d)

    def elastic_force(self, d, phi_k=0.0):
        """f_elastic, Eq. (10)."""
        weight = (1 - self.tsi(phi_k)) * self.volume
        return self.B.T @ (weight[:, None] * self.pristine_stress(d)).ravel()

    def dissipative_force(self, velocity, response, phi_c=0.0):
        """f_diss, Eq. (12), for a response s_v0(strain rate) of any form."""
        weight = (1 - self.tsi(phi_c)) * self.volume
        return self.B.T @ (weight[:, None] * response(self.strain(velocity))).ravel()

    def body_force(self, b0):
        """The first integral of Eq. (13); b0 is a vector or a function of positions (points, dim)."""
        force = b0(self.points) if callable(b0) else np.asarray(b0, dtype=float)
        force = np.broadcast_to(force, (len(self.volume), self.dim))
        return self.N.T @ (force * self.volume[:, None]).ravel()

    def traction(self, nodes, t):
        """The second integral of Eq. (13) over the boundary faces wholly within `nodes`.

        t is a vector or a function of positions (points, dim).
        """
        faces = self.mesh.faces(nodes)
        if not len(faces):
            raise ValueError("no boundary face lies wholly within these nodes, so a traction has nothing to act on")
        X = self.mesh.nodes[faces]
        force = np.zeros(self.ndof)
        if self.dim == 1:
            where = X[:, :1]
            shape = np.ones((1, 1))
            measure = self._section_at(where)[:, None]
        else:
            facet = ELEMENTS[self.mesh.kind.facet]
            xi, weights = facet.gauss()
            shape, slopes = facet.shape(xi)
            tangents = np.einsum("qnd,fni->fqid", slopes, X)
            normal = np.cross(tangents[..., 0], tangents[..., 1]) if self.dim == 3 else tangents[..., 0]
            size = np.linalg.norm(normal, axis=-1) * weights
            where = np.einsum("qn,fni->fqi", shape, X).reshape(-1, self.dim)
            measure = size * self._section_at(where).reshape(size.shape)
        pull = t(where) if callable(t) else np.asarray(t, dtype=float)
        pull = np.broadcast_to(pull, (len(where), self.dim)).reshape(*measure.shape, self.dim)
        nodal = np.einsum("qn,fq,fqi->fni", shape, measure, pull)
        for direction in range(self.dim):
            np.add.at(force, faces * self.dim + direction, nodal[..., direction])
        return force

    def equivalent_stress(self, s):
        """The von Mises equivalent of a stress vector at every point."""
        s = np.asarray(s, dtype=float)
        if self.dim == 1:
            return np.abs(s[:, 0])
        if self.dim == 2:
            sx, sy, shear = s.T
            sz = self.material.poisson * (sx + sy) if self.material.plane == "strain" else 0 * sx
            return np.sqrt(0.5 * ((sx - sy) ** 2 + (sy - sz) ** 2 + (sz - sx) ** 2) + 3 * shear**2)
        sx, sy, sz, s23, s13, s12 = s.T
        return np.sqrt(0.5 * ((sx - sy) ** 2 + (sy - sz) ** 2 + (sz - sx) ** 2) + 3 * (s23**2 + s13**2 + s12**2))


class Supports:
    """Displacements held at given values, the essential boundary conditions of Eq. (6)."""

    def __init__(self, body):
        self.body = body
        self.dofs = np.empty(0, dtype=int)
        self.values = np.empty(0)

    def fix(self, nodes, direction, value=0.0):
        """Hold these nodes at `value` along one axis (0, 1 or 2). Returns self."""
        added = np.asarray(nodes, dtype=int) * self.body.dim + direction
        dofs = np.concatenate([self.dofs, added])
        values = np.concatenate([self.values, np.full(len(added), float(value))])
        self.dofs, first = np.unique(dofs, return_index=True)
        self.values = values[first]
        return self

    @property
    def free(self):
        return np.setdiff1d(np.arange(self.body.ndof), self.dofs)

    def restrains_the_body(self):
        """Whether every motion that strains nothing is stopped by a support."""
        modes = self.body.rigid_modes()
        if not len(self.dofs):
            return False
        return bool(np.linalg.matrix_rank(modes[self.dofs]) == modes.shape[1])


def simply_supported(body):
    """Supports of a body spanning along x, free to rotate at both ends: a pin at each end.

    A support at one node would be a point reaction, whose stress peak is an
    artefact of the mesh, and it would crack first. Holding the whole end section
    would stop the Poisson contraction of the outer fibres, where the bending
    stress is. So each pin acts on the middle half of the depth of its end section,
    transverse to the span. The left centre is held along the span, and in three
    dimensions both centres are held sideways.

    A pipe has no centre. Its left end is held along the span where its wall
    crosses the neutral plane (y = 0), which resists no bending, and both ends
    are held sideways where the wall crosses the vertical plane (z = 0).
    """
    if body.dim == 1:
        raise ValueError("a line of elements has no transverse displacement, so it cannot be simply supported")
    mesh, supports = body.mesh, Supports(body)
    for end in ("left end", "right end"):
        nodes = mesh.sets[end]
        depth = np.abs(mesh.nodes[nodes, 1])
        supports.fix(nodes[depth <= 0.5 * depth.max() * (1 + 1e-9)], 1)
    if "left centre" in mesh.sets:
        supports.fix(mesh.sets["left centre"], 0)
        if body.dim == 3:
            for centre in ("left centre", "right centre"):
                supports.fix(mesh.sets[centre], 2)
        return supports
    ends = {end: mesh.sets[end] for end in ("left end", "right end")}
    size = np.abs(mesh.nodes[:, 1:]).max()
    on_plane = lambda nodes, axis: nodes[np.abs(mesh.nodes[nodes, axis]) <= 1e-9 * size]
    supports.fix(on_plane(ends["left end"], 1), 0)
    for nodes in ends.values():
        supports.fix(on_plane(nodes, 2), 2)
    return supports


def held_along(body):
    """Supports for a specimen pulled along its axis, free to contract as it is pulled.

    The left end is held along the span only, so its section narrows and widens
    with the load as the rest does; holding the whole end, as a cantilever does,
    stops that and puts a false hot spot at the corner (seen live: 358 MPa under a
    nominal 300 MPa, and a finer mesh moved it by 10 %). One point near the centre
    of that end is held sideways, and one more point on the vertical centre line
    against twisting, which stops every rigid motion and carries no load.
    """
    mesh, supports = body.mesh, Supports(body)
    left = mesh.sets["left end"]
    supports.fix(left, 0)
    if body.dim == 1:
        return supports
    X = mesh.nodes[left]
    anchor = left[[int(np.argmin(np.abs(X[:, 1:]).sum(axis=1)))]]
    for direction in range(1, body.dim):
        supports.fix(anchor, direction)
    if body.dim == 3:
        size = np.abs(mesh.nodes[:, 1:]).max()
        upright = left[np.abs(X[:, 2]) <= 1e-9 * size]  # on the vertical centre line, z = 0
        far = upright[[int(np.argmax(np.abs(mesh.nodes[upright, 1] - mesh.nodes[anchor[0], 1])))]]
        supports.fix(far, 2)
    return supports


def _factor(matrix):
    return sparse_linalg.splu(matrix.tocsc(), permc_spec="MMD_AT_PLUS_A", diag_pivot_thresh=0.0)


def _require_restraint(supports):
    if not supports.restrains_the_body():
        raise ValueError(
            "the supports leave the body free to move or rotate as a whole, so it has no equilibrium position"
        )


def _part(matrix, rows, columns):
    return matrix[rows][:, columns]


@dataclass
class Equilibrium:
    d: np.ndarray
    reactions: np.ndarray  # K_k d - f_ext: the support forces, zero elsewhere
    phi_k: np.ndarray  # at the Gauss points


def static(body, force, supports, phi_k=0.0):
    """K_k d = f_ext, Eq. (14) with no motion."""
    _require_restraint(supports)
    field = body.tsi(phi_k)
    K = body.stiffness(field)
    free, fixed = supports.free, supports.dofs
    d = np.zeros(body.ndof)
    d[fixed] = supports.values
    d[free] = _factor(_part(K, free, free)).solve(force[free] - _part(K, free, fixed) @ supports.values)
    return Equilibrium(d, K @ d - force, field)


@dataclass
class Vibration:
    frequencies: np.ndarray  # Hz, lowest first
    shapes: np.ndarray  # (ndof, modes)


def vibration(body, supports, phi_k=0.0, modes=3):
    """The natural frequencies of K_k phi = omega^2 M phi, about the undeformed body."""
    _require_restraint(supports)
    free = supports.free
    K, M = _part(body.stiffness(phi_k), free, free), _part(body.mass(), free, free)
    if len(free) < max(32, 4 * modes):
        values, vectors = linalg.eigh(K.toarray(), M.toarray())
        values, vectors = values[:modes], vectors[:, :modes]
    else:
        values, vectors = sparse_linalg.eigsh(K.tocsc(), k=modes, M=M.tocsc(), sigma=0.0, which="LM")
    order = np.argsort(values)
    shapes = np.zeros((body.ndof, len(order)))
    shapes[free] = vectors[:, order]
    return Vibration(np.sqrt(np.maximum(values[order], 0.0)) / (2 * np.pi), shapes)


@dataclass(frozen=True)
class KineticSource:
    """Lets Phi_c evolve by Eq. (21), with Sigma_ref from the matching condition s_v0 . e' = T Sigma_ref."""

    alpha: float  # m_s / R
    temperature: float


@dataclass
class Motion:
    times: np.ndarray
    probes: np.ndarray  # (steps + 1, probes) displacements
    d: np.ndarray  # the last state
    v: np.ndarray
    a: np.ndarray
    phi_k: np.ndarray
    phi_c: np.ndarray
    energy: dict  # arrays over time: "mechanical", "external_work", "dissipated", "released"
    residual: float  # the largest imbalance of Eq. (14) at any step


def _rate_tangent(response, rate):
    """d s_v0 / d(strain rate) at every Gauss point, by differences: (points, ncomp, ncomp)."""
    base = response(rate)
    tangent = np.empty((*rate.shape, rate.shape[1]))
    for j in range(rate.shape[1]):
        step = 1e-6 * max(np.abs(rate).max(), 1e-3)
        shifted = rate.copy()
        shifted[:, j] += step
        tangent[:, :, j] = (response(shifted) - base) / step
    return tangent


def _varying_damping(body, tangent, phi_c):
    """Eq. (16) with a tangent that differs from point to point."""
    ncomp = body.ncomp
    weight = ((1 - phi_c) * body.volume)[:, None, None] * tangent
    base = np.arange(len(body.volume))[:, None, None] * ncomp
    rows = np.broadcast_to(base + np.arange(ncomp)[:, None], weight.shape)
    columns = np.broadcast_to(base + np.arange(ncomp)[None, :], weight.shape)
    size = len(body.volume) * ncomp
    blocks = sparse.csr_matrix((weight.ravel(), (rows.ravel(), columns.ravel())), shape=(size, size))
    return (body.B.T @ blocks @ body.B).tocsr()


def transient(
    body,
    force,
    supports,
    dt,
    steps,
    phi_k=0.0,
    phi_c=0.0,
    dissipation=None,
    kinetic_source=None,
    d0=None,
    v0=None,
    probes=None,
):
    """Eq. (14) through time by the average-acceleration rule.

    force: f_ext, a vector or a function of t.
    phi_k, phi_c: as Body.tsi; a function of (positions, t) makes the matrix change with time.
    dissipation: None, H0 of Eq. (15) or a function s_v0(strain rate), as the module docstring says.
    kinetic_source: lets Phi_c evolve by Eq. (21) instead.
    probes: which degrees of freedom to record at every step; all of them unless given.

    A body with no supports moves freely, as the boost of Section 8 needs.

    The energy arrays add up to Eq. (18) integrated in time, exactly and not just
    to the order of the rule: E(t) - E(0) = external work - dissipated - released.
    """
    load = force if callable(force) else (lambda t: force)
    if dissipation is None or callable(dissipation):
        response, H = dissipation, None
    else:
        H = np.asarray(dissipation, dtype=float)
        response = lambda rate: rate @ H.T
    if kinetic_source is not None and response is None:
        raise ValueError("Eq. (21) needs a dissipative response to drive Phi_c")
    nonlinear = response is not None and H is None
    moving_k, moving_c = callable(phi_k), callable(phi_c) or kinetic_source is not None

    free, fixed = supports.free, supports.dofs
    M = body.mass()
    M_free = _part(M, free, free)
    field_k, field_c = body.tsi(phi_k), body.tsi(phi_c)
    K = body.stiffness(field_k)

    def f_diss(velocity, field):
        if response is None:
            return np.zeros(body.ndof)
        return body.dissipative_force(velocity, response, field)

    d = np.zeros(body.ndof) if d0 is None else np.array(d0, dtype=float)
    v = np.zeros(body.ndof) if v0 is None else np.array(v0, dtype=float)
    d[fixed] = supports.values
    v[fixed] = 0.0
    F = np.asarray(load(0.0), dtype=float)
    diss = f_diss(v, field_c)
    a = np.zeros(body.ndof)
    a[free] = _factor(M_free).solve((F - K @ d - diss)[free])

    recorded = np.arange(body.ndof) if probes is None else np.asarray(probes, dtype=int)
    trace = [d[recorded].copy()]
    energy = {name: [0.0] for name in ("external_work", "dissipated", "released")}
    energy["mechanical"] = [0.5 * v @ (M @ v) + 0.5 * d @ (K @ d)]
    worst = 0.0
    tangent_lu = None

    def tangent_matrix(K_now, field, velocity):
        matrix = M / (BETA * dt**2) + K_now
        if H is not None:
            matrix = matrix + GAMMA / (BETA * dt) * body.damping(H, field)
        elif nonlinear:
            shape = _rate_tangent(response, body.strain(velocity))
            matrix = matrix + GAMMA / (BETA * dt) * _varying_damping(body, shape, field)
        return _factor(_part(matrix.tocsr(), free, free))

    for step in range(1, steps + 1):
        t = step * dt
        new_field_k = body.tsi(phi_k, t) if moving_k else field_k
        new_K = body.stiffness(new_field_k) if moving_k else K
        new_field_c = body.tsi(phi_c, t) if callable(phi_c) else field_c
        new_F = np.asarray(load(t), dtype=float)
        d_ahead = d + dt * v + dt**2 * (0.5 - BETA) * a
        v_ahead = v + dt * (1 - GAMMA) * a

        new_d = d.copy()
        scale = TOLERANCE * max(np.abs(new_F).max(), np.abs(K @ d).max(), np.abs(diss).max())
        # the inertia term subtracts nearly equal numbers, so it cannot be known better than this
        floor = 8 * np.finfo(float).eps * np.abs(M @ d_ahead).max() / (BETA * dt**2)
        for _ in range(MAX_ITERATIONS):
            new_a = (new_d - d_ahead) / (BETA * dt**2)
            new_a[fixed] = 0.0
            new_v = v_ahead + GAMMA * dt * new_a
            new_v[fixed] = 0.0
            new_diss = f_diss(new_v, new_field_c)
            residual = (M @ new_a + new_diss + new_K @ new_d - new_F)[free]
            size = np.abs(residual).max() if len(free) else 0.0
            if size <= max(scale, floor):
                break
            if tangent_lu is None or moving_k or moving_c or nonlinear:
                tangent_lu = tangent_matrix(new_K, new_field_c, new_v)
            new_d[free] -= tangent_lu.solve(residual)
        else:
            raise ValueError(f"the balance did not converge at t = {t}: the dissipative response is too abrupt")
        worst = max(worst, size)

        move = new_d - d
        energy["external_work"].append(energy["external_work"][-1] + 0.5 * move @ (F + new_F))
        energy["dissipated"].append(energy["dissipated"][-1] + 0.5 * move @ (diss + new_diss))
        energy["released"].append(energy["released"][-1] - 0.5 * d @ ((new_K - K) @ new_d))
        energy["mechanical"].append(0.5 * new_v @ (M @ new_v) + 0.5 * new_d @ (new_K @ new_d))

        if kinetic_source is not None:
            rate = body.strain(new_v)
            reference = (response(rate) * rate).sum(axis=1) / kinetic_source.temperature
            growth = kinetic_source.alpha / body.material.density * reference * dt
            new_field_c = 1 - 1 / (1 / (1 - new_field_c) + growth)  # Eq. (21), closed over the step

        d, v, a, K, F, diss, field_k, field_c = new_d, new_v, new_a, new_K, new_F, new_diss, new_field_k, new_field_c
        trace.append(d[recorded].copy())

    return Motion(
        dt * np.arange(steps + 1), np.array(trace), d, v, a, field_k, field_c,
        {name: np.array(values) for name, values in energy.items()}, worst,
    )
