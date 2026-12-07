"""Galerkin assembly on the fixed reference mesh (spec Eqs. 13-15).

With u = N d and virtual displacement eta = N delta_d, the element contributions are
f_int,e = int B^T s_tot dV0, M_e = int rho0 N^T N dV0 (the ordinary consistent mass), and
f_ext,e = int N^T b0 dV0 + int N^T t_phys dA0. B pairs engineering shear strains with
physical shear stresses. Integrals use 3 x 3 x 3 Gauss points per hexahedron.
"""

import numpy as np
import scipy.sparse as sp

from umt_beam.elements import gauss_hex, gauss_quad, hex20, quad8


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

    def body_force(self, density, elements=None):
        """int N^T b0 dV0 for a force per reference volume density (3,), over some elements."""
        elements = np.arange(len(self.w)) if elements is None else np.asarray(elements)
        f = np.einsum("eq,qn,j->enj", self.w[elements], self.N, np.asarray(density, float)).reshape(-1, 60)
        return np.bincount(self.edofs[elements].ravel(), weights=f.ravel(), minlength=self.ndof)

    def section_force(self, k, traction):
        """int N^T t dA over the section at station k; traction maps (y, z) points (p, 2) to (p, 3)."""
        mesh = self.mesh
        xi, w = gauss_quad(3)
        N, dN = quad8(xi)
        coords = mesh.section_nodes[mesh.section_cells]  # (m, 8, 2)
        J = np.einsum("qnd,mnk->mqkd", dN, coords)
        dA = np.abs(np.linalg.det(J)) * w
        yz = np.einsum("qn,mnk->mqk", N, coords)
        t = traction(yz.reshape(-1, 2)).reshape(yz.shape[:2] + (3,))
        f = np.einsum("mq,qn,mqj->mnj", dA, N, t)
        nodes = mesh.station_nodes(k)[mesh.section_cells]
        dofs = (3 * nodes[..., None] + np.arange(3)).reshape(-1)
        return np.bincount(dofs, weights=f.reshape(-1), minlength=self.ndof)

    def element_average(self, values):
        """Volume average over each element of a Gauss-point quantity (e*q,) -> (e,)."""
        v = values.reshape(self.w.shape)
        return (v * self.w).sum(axis=1) / self.w.sum(axis=1)

    def volume_integral(self, values):
        return float((values.reshape(self.w.shape) * self.w).sum())
