"""High-cycle fatigue on the UMT finite element equations, for any body.

Eq. (14) of the formulation with sigma_v0 = 0, under a load F sin(omega t) fully
reversed, is

    M d'' + K_k d = F sin(omega t).

Phi_k changes only over thousands of cycles, so within a cycle K_k stands still
and the steady response is d = D sin(omega t) with

    (K_k - omega^2 M) D = F.

That keeps the inertia of Eq. (14) exactly, at no cost: stepping through every
cycle of a life would take millions of steps and tell nothing more. Far below the
first natural frequency the omega^2 M term hardly matters, but it is not dropped.

The formulation leaves the source of Phi_k open: "Initial history and the
structural source driving Phi_k must be supplied consistently" (its Section 9).
MicroPlasticSource supplies it from Lee & Basaran (2022), as tools/umt/entropy.py
does at a material point. Every Gauss point has its own TSI, whose odds grow by

    d/dN [Phi / (1 - Phi)] = k f_v W / T * Phi / (1 - Phi)

with W the micro-plastic work per cycle at that point's driving stress. Cycles go
in blocks sized so that no point's TSI rises by more than max_step in one, and D
is solved again for each block, so load moves from degraded points to sound ones.
K_k changes little from one block to the next, so the factorization of an earlier
block is reused to correct the last answer until it is the direct one to a part
in 10^10 (Nearby); a new factorization is made only when the corrections
stop shrinking quickly. A correction needs K_k only as a product with D, which is
f_elastic of Eq. (10), so K_k itself is assembled only to be factored. Factoring,
then assembling, were most of the time of a run, above all in 3d.

The driving stress is the von Mises equivalent of the amplitude, and which stress
is still the open question put to the professor (see tools/umt/fatigue_beam.py,
which this module is checked against): reading "A" is the stress the point
carries, (1 - Phi_k) sigma0; reading "B" the pristine stress sigma0. Each has its
own fitted starting TSI, giving the paper's 1.4e5 cycles at 300 MPa in axial load.

The body has one temperature, from Eq. 33 of the paper with its mean heating.
Failure is the first Gauss point to reach the critical TSI, 0.995, reported as
crack initiation. A body with supports held at rest; constant amplitude; fully
reversed. Deterministic and offline, unless max_seconds cuts a run short.
"""

import math
import time
from dataclasses import dataclass

import numpy as np

from tools.umt import entropy
from tools.umt.fatigue_beam import MACRO_YIELD_DP600, READINGS, SEED_B, plastic_work
from tools.umt.fem import _factor, _part, _require_restraint

SEEDS = {"A": entropy.PAPER_SEED, "B": SEED_B}


@dataclass(frozen=True)
class MicroPlasticSource:
    """What drives Phi_k: the micro-plasticity of Lee & Basaran (2022) at each point."""

    material: entropy.FatigueMaterial
    reading: str = "A"
    seed: float | None = None  # the starting TSI; the fitted value of the reading unless given
    critical: float = entropy.PAPER_CRITICAL
    ambient: float = entropy.PAPER_AMBIENT
    macro_yield: float = MACRO_YIELD_DP600

    def starting_tsi(self):
        if self.reading not in READINGS:
            raise ValueError(f"reading must be one of {READINGS}, got {self.reading!r}")
        start = SEEDS[self.reading] if self.seed is None else self.seed
        if not 0 < start < self.critical < 1:
            raise ValueError(f"need 0 < starting TSI < critical TSI < 1, got {start} and {self.critical}")
        return start


class Nearby:
    """Solves A x = b for matrices that change a little from one call to the next, as K_k does between blocks.

    The last factorization is kept. Each correction x += LU^-1 (b - A x) cuts the error by about
    the share by which A has moved away from the factored matrix, so a few corrections give the
    direct answer to PRECISION; when a correction shrinks by less than half, A has moved too far
    and is factored afresh. A is given as its product with a vector, `times(x)`, and as the
    matrix itself, `assemble()`, which is called only to factor it. `factored` counts the
    factorizations made.
    """

    PRECISION = 1e-10  # of the size of x: rounding leaves corrections near 1e-12 in 3d, so a goal there is missed by chance
    MOST = 30

    def __init__(self):
        self.lu, self.x, self.factored = None, None, 0

    def solve(self, times, assemble, b):
        if self.lu is not None:
            x = self.lu.solve(b) if self.x is None else self.x.copy()
            last = math.inf
            for _ in range(self.MOST):
                dx = self.lu.solve(b - times(x))
                x += dx
                size = np.linalg.norm(dx) / max(np.linalg.norm(x), np.finfo(float).tiny)
                if size <= self.PRECISION:
                    self.x = x
                    return x
                if size > 0.5 * last:
                    break
                last = size
        self.lu = _factor(assemble())
        self.factored += 1
        self.x = self.lu.solve(b)
        return self.x.copy()


def _odds(index):
    return index / (1 - index)


def _from_odds(odds):
    return odds / (1 + odds)


def fatigue(
    body,
    force,
    supports,
    source,
    frequency=entropy.PAPER_FREQUENCY,
    max_cycles=1e9,
    max_step=0.01,
    max_seconds=None,
):
    """Fatigue of a body under the fully reversed load force * sin(2 pi frequency t).

    force: the amplitude F of f_ext, a vector.

    Returns a dict:
        cycles_to_failure   cycles until the first Gauss point reaches the critical
                            TSI (crack initiation), or None for a run-out
        failed_at           where that point is, None for a run-out
        run_out_reason      why nothing failed, None if something did
        beyond_yield        True if any point's driving stress passed the macroscopic
                            yield stress, where the paper's elastic assumption ends
        final               {"phi_k", "carried", "pristine", "D"} at the end, the
                            stresses as amplitudes at every Gauss point
        history             [{"cycles", "max_index", "max_carried", "max_pristine",
                            "peak_displacement", "temperature"}, ...]
        factorizations      how many times the stiffness was factored (Nearby)
    """
    material = source.material
    start = source.starting_tsi()
    _require_restraint(supports)
    if len(supports.values) and np.abs(supports.values).max() > 0:
        raise ValueError("fatigue needs the supports at rest: a held displacement has no steady cycle here")
    free = supports.free
    omega = 2 * math.pi * frequency
    M_free = _part(body.mass(), free, free)
    began = time.monotonic()

    k, fv = material.entropy_scale, material.defect_fraction
    volume = body.volume
    total = volume.sum()
    capacity = material.density * material.specific_heat
    solver = Nearby()

    def respond(index):
        """The amplitude D at this TSI, with the stresses and the work per cycle it gives."""

        def times(x):  # (K_k - omega^2 M) x on the free displacements; the supports are at rest
            whole = np.zeros(body.ndof)
            whole[free] = x
            return body.elastic_force(whole, index)[free] - omega**2 * (M_free @ x)

        D = np.zeros(body.ndof)
        D[free] = solver.solve(times, lambda: _part(body.stiffness(index), free, free) - omega**2 * M_free, force[free])
        pristine = body.pristine_stress(D)
        carried = (1 - index)[:, None] * pristine
        driving = body.equivalent_stress(carried if source.reading == "A" else pristine)
        return D, pristine, carried, driving, plastic_work(material, driving)

    def steady(mid_index, work):
        heating = float((mid_index * fv * work * volume).sum() / total) * frequency  # W/m^3
        return source.ambient + heating * material.thermal_time / capacity

    def advance(index, temperature, work, block):
        """Every point's TSI and the body's temperature through `block` cycles (as entropy.advance)."""
        decay = math.exp(-block / (frequency * material.thermal_time))
        new_index, new_temperature = index, temperature
        for _ in range(3):
            mid_index = 0.5 * (index + new_index)
            mid_temperature = 0.5 * (temperature + new_temperature)
            target = steady(mid_index, work)
            new_temperature = target + (temperature - target) * decay
            new_index = _from_odds(_odds(index) * np.exp(k * fv * work * block / mid_temperature))
        return np.minimum(new_index, source.critical), new_temperature

    def block_for(index, temperature, work):
        """Cycles for the fastest point to rise by max_step (or reach the critical TSI)."""
        active = work > 0
        target = np.minimum(index[active] + max_step, source.critical)
        rate = k * fv * work[active] / temperature
        return float((np.log(_odds(target) / _odds(index[active])) / rate).min())

    index = np.full(volume.shape, float(start))
    temperature, cycles = source.ambient, 0.0
    history = []
    reason, beyond_yield = None, False
    while True:
        D, pristine, carried, driving, work = respond(index)
        history.append(
            {
                "cycles": cycles,
                "max_index": float(index.max()),
                "max_carried": float(body.equivalent_stress(carried).max()),
                "max_pristine": float(body.equivalent_stress(pristine).max()),
                "peak_displacement": float(np.abs(D).max()),
                "temperature": temperature,
            }
        )
        beyond_yield |= bool(driving.max() > source.macro_yield)
        if index.max() >= source.critical:
            break
        if not (work > 0).any():
            reason = "no point is stressed above the micro yield stress, so the TSI stops growing"
            break
        if cycles >= max_cycles:
            reason = f"still short of the critical TSI after {max_cycles:.3g} cycles"
            break
        if max_seconds is not None and time.monotonic() - began >= max_seconds:
            reason = f"stopped at the time limit of {max_seconds:g} s, still short of the critical TSI"
            break
        # size the block at the start, then again with the work and temperature at its middle
        block = block_for(index, temperature, work)
        mid_index, mid_temperature = advance(index, temperature, work, 0.5 * block)
        middle_work = respond(mid_index)[-1]
        if (middle_work > 0).any():
            work = middle_work
        block = min(block_for(index, mid_temperature, work), max_cycles - cycles)
        index, temperature = advance(index, temperature, work, block)
        cycles += block
        # the point that was aimed at the critical TSI lands on it, not a rounding error short
        index[index > source.critical - 1e-9] = source.critical

    failed = index.max() >= source.critical
    return {
        "cycles_to_failure": cycles if failed else None,
        "failed_at": tuple(float(c) for c in body.points[int(index.argmax())]) if failed else None,
        "run_out_reason": None if failed else reason,
        "beyond_yield": beyond_yield,
        "final": {"phi_k": index, "carried": carried, "pristine": pristine, "D": D},
        "history": history,
        "factorizations": solver.factored,
    }
