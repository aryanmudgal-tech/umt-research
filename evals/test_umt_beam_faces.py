"""The impulse integrity of a loaded face: a reference traction transmits g_c of the face's own material
points, under a field that changes sharply from one Gauss point to the next."""

import functools
import math

import numpy as np
import pytest

import umt_beam as section
from umt_beam import FacePoints, Microplastic, Pinning, Problem, SteelParameters, extrude, run_config, solve, stations

# a pinning branch that slides only in the outer fibres, and an exponent m_s / R large enough to carry
# g_c from 1 to about a tenth there: far from steel's, but admissible, and as sharp a field as the law gives
SHARP = dict(pinning=[Pinning("outer fibres", 20e9, 6e6, 1.0)], micro=Microplastic(enabled=False), molar_mass=1e3)


def polynomial(gc, model, k):
    """g_c on the face of station k as versions before 6.3 had it: the polynomial through the Gauss
    points of the elements on both sides, before it was clipped to [1e-12, 1]."""
    g3 = np.polynomial.legendre.leggauss(3)[0]
    to = {s: np.array([np.prod([(s - b) / (a - b) for b in g3 if b != a]) for a in g3]) for s in (-1, 1)}
    m, g = len(model.mesh.section_cells), gc.reshape(-1, 3, 3, 3)
    sides = [np.einsum("c,mcba->mba", to[1], g[(k - 1) * m:k * m])]
    if k < len(model.mesh.stations) - 1:
        sides.append(np.einsum("c,mcba->mba", to[-1], g[k * m:(k + 1) * m]))
    return np.mean(sides, axis=0).reshape(m, 9)


def bent(x, monkeypatch=None, along=4, **settings):
    """A cantilever bent to and fro by a physical force at its tip (a moment, when the tip is the face
    looked at), with a small reference force along it at x. Returns (run, the face's strains and g_c
    after every step)."""
    mesh = extrude(section.rectangle(0.02, 0.02, 0.01), stations(0.2, along, [x]))
    bend = {"kind": "point", "force": [0, -1500.0, 0]} if x < 0.2 else {"kind": "moment", "moment": [0, 0, -225.0]}
    loads = [{"x": 0.2, "time": {"type": "harmonic", "frequency": 1.0}, **bend},
             {"kind": "point", "x": x, "force": [100.0, 0, 0], "convention": "reference"}]
    pb = Problem(mesh, SteelParameters(**SHARP), [{"x": 0.0, "type": "fixed"}], loads)
    kept = []
    if monkeypatch:
        commit = FacePoints.commit

        def keep(self):
            commit(self)
            kept.append((self.eps.copy(), self.gc()))

        monkeypatch.setattr(FacePoints, "commit", keep)
    return solve(pb, {"type": "static", "duration": 2.0, "steps": 48, **settings}), kept


@pytest.mark.parametrize("x", [0.05, 0.2])
def test_a_sharp_field_on_a_loaded_face_is_transmitted_by_the_faces_own_histories(x, monkeypatch):
    """At an inner station and at the tip. The face's g_c stays in (0, 1] and on its entropy map with no
    clipping, and the transmitted impulse is that of the boundary material histories integrated
    separately, a thousand substeps a step, along the strains of the face."""
    run, kept = bent(x, monkeypatch)
    model, material = run.pb.model, run.pb.material
    k = run.pb.mesh.station_index(x)
    face = run.faces[k]
    alpha = run.pb.params.alpha
    assert np.all((0 < face.state["gc"]) & (face.state["gc"] <= 1)) and not face.unresolved
    assert np.ptp(face.state["gc"]) > 0.7  # sharp indeed
    assert np.allclose(face.state["gc"], np.exp(-alpha * face.state["sc"]), rtol=1e-12)
    traction = run.pb.loads.items[1]["traction"]
    state, before = material.initial_state(face.count), np.zeros_like(kept[0][0])
    through, dt = [model.section_force(k, traction, state["gc"].reshape(-1, 9)).sum()], 2.0 / 48
    for eps, gc in kept:
        path = section.StrainPath(before, eps, dt)
        _, state, _, _ = material.integrate(state, path, dt, np.full(face.count, 1024))
        assert np.abs(state["gc"].reshape(-1, 9) - gc).max() < 2e-2
        through.append(model.section_force(k, traction, state["gc"].reshape(-1, 9)).sum())
        before = eps
    assert math.isclose(run.J_tr[0], np.trapezoid(through, dx=dt), rel_tol=1e-3)
    assert math.isclose(run.J_ref[0], 100.0 * 2.0, rel_tol=1e-12)


def test_the_polynomial_through_the_gauss_points_leaves_the_bounds_and_the_faces_points_do_not():
    """The same field by the construction of versions before 6.3: g_c rises above 1 on the face, a negative
    Phi_c that only the clipping hid. On so coarse a mesh the two transmit the same force to a few
    parts in a hundred; the benchmark follows both as the mesh is refined."""
    run, _ = bent(0.05)
    model, traction, k = run.pb.model, run.pb.loads.items[1]["traction"], run.pb.mesh.station_index(0.05)
    g, own = polynomial(run.state["gc"], model, k), run.faces[k].gc()
    assert g.max() > 1.01 and own.max() <= 1
    old, new = (model.section_force(k, traction, v).sum() for v in (np.clip(g, 1e-12, 1.0), own))
    assert 1e-3 < abs(old - new) / new < 5e-2


def test_the_points_of_a_loaded_face_are_under_the_same_acceptance():
    """With one substep at the most the sharp front is not resolved there, and the run says so."""
    run, _ = bent(0.05, max_substeps=1)
    assert run.faces[run.pb.mesh.station_index(0.05)].unresolved > 1e-2
    checks = section.assess({}, run)["checks"]
    assert not next(c for c in checks if c["check"].startswith("material substeps at the traced points"))["passed"]


@functools.lru_cache(maxsize=1)
def front():
    """Phi_k, which only the microplastic heat drives, localized by the clamp in the outer fibres, with an
    exponent m_s / R of 240 to sharpen it: its front lies inside the element before the loaded face at
    x = 0.05. Traced points on that face, at the surface and on the axis."""
    x = 0.05
    mesh = extrude(section.rectangle(0.02, 0.02, 0.01), stations(0.2, 4, [x]))
    loads = [{"kind": "point", "x": 0.2, "force": [0, -1500.0, 0], "time": {"type": "harmonic", "frequency": 1.0}},
             {"kind": "point", "x": x, "force": [100.0, 0, 0], "convention": "reference"}]
    params = SteelParameters(pinning=[], micro=Microplastic(yield_stress=165e6), molar_mass=2e3)
    pb = Problem(mesh, params, [{"x": 0.0, "type": "fixed"}], loads)
    run = solve(pb, {"type": "static", "duration": 1.0, "steps": 24}, probes=[[x, 0.0099, 0.0], [x, 0.0, 0.0]])
    return run, run.faces[mesh.station_index(x)]


def test_a_sharp_phi_k_by_a_loaded_face_is_bounded_on_its_map_and_its_heat_is_admitted():
    """At the face's own points and at the traced points: g_k in (0, 1] and on its entropy map
    g_k = exp(-alpha s_k), no source admitting a negative heat in any accepted update, and the absolute
    work defects of Eq. (64) a small fraction of each point's heat."""
    run, face = front()
    alpha = run.pb.params.alpha
    assert 1 - run.state["gk"].min() > 0.03  # localized: the largest Phi_k at a Gauss point, by the clamp
    surface, axis = (p.read() for p in run.probes)
    assert surface["phi_k"] > 0.1 and axis["phi_k"] == 0 == axis["heat"]  # sharp through the depth at x = 0.05
    for points in (face, *run.probes):
        gk = points.state["gk"]
        assert np.all((0 < gk) & (gk <= 1)) and np.allclose(gk, np.exp(-alpha * points.state["sk"]), rtol=1e-12)
        assert points.negative_heat == 0 and not points.unresolved
        assert np.all(points.defect_abs <= 1e-2 * points.lost + 1e-9)  # and rounding, 1e-9 J/m^3 of some 1e4 stored
    assert np.all(face.state["gk"] == 1)  # the face's own points stay below the microscopic yield
    assert run.negative_heat == 0
    admitted = next(c for c in section.assess({}, run)["checks"] if c["check"].startswith("admitted dissipation"))
    assert admitted["passed"]


@pytest.mark.xfail(strict=True, reason="the polynomial through the Gauss points gives g_k = 1.0024 on the face, a "
                                       "negative Phi_k, where the face's own points give Phi_k = 0")
def test_the_polynomial_through_the_gauss_points_keeps_phi_k_on_a_loaded_face_non_negative():
    run, face = front()
    g = polynomial(run.state["gk"], run.pb.model, run.pb.mesh.station_index(0.05))
    assert g.max() <= 1
