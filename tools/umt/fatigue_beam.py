"""High-cycle fatigue of a beam by unified mechanics theory: the TSI of every fibre.

The professor's equation of motion (his FEA note, and Chapter 4, Section 4.7),
with Phi_c = 0 as he set it:

    rho0 u_tt = div[(1 - Phi_k) sigma0] + div sigma_v0 + b0,     sigma0 = C0 : eps

and Phi_k = 1 - exp(-ds m_s / R), with ds the entropy that Lee & Basaran (2022)
generate by micro-plasticity (tools/umt/entropy.py, one material point).

What this module adds is the beam. A bar loaded at 30 Hz is far below its first
natural frequency (kilohertz for the 25 mm DP600 specimen), so the inertia term
drops out and each load peak is a static equilibrium of the degraded stiffness
E (1 - Phi_k). sigma_v0 stands for the dissipation itself (the note's matching
condition sigma_v0 : eps_dot = T s_dot), which the entropy model already counts,
so it is not added a second time. The cross-section is cut into fibres; plane
sections stay plane, eps = a + b y + c z; every fibre has its own TSI, and the
section's equilibrium is solved again as the TSI field changes, so load moves
from degraded fibres to sound ones.

Which stress drives a fibre's micro-plasticity is the open question put to the
professor, and both answers are here:

    reading "A"   the stress the fibre carries, (1 - Phi_k) sigma0  (his answer of 2026-10-23)
    reading "B"   the pristine stress at the fibre's strain, sigma0 = E eps

Under axial load every fibre degrades alike and carries N/A whatever its TSI,
so reading A is exactly the material-point model of the paper. Under B the
pristine stress N / (A (1 - Phi)) grows as the bar softens, so B needs its own
starting TSI to give the paper's 1.4e5 cycles at 300 MPa (SEED_B, fitted the
same way as entropy.PAPER_SEED). In bending the two part ways: under A a
degraded outer fibre sheds load and its carried stress falls toward the 260 MPa
micro yield stress, where it stops degrading; under B it keeps degrading.

Cycles are taken in blocks sized so that no fibre's TSI rises by more than
max_step in one; within a block every fibre's TSI odds grow exactly as in
entropy.advance, with the stresses taken at the block's middle. The bar's
temperature is one value (the bar is 6.4 mm thick; Eq. 33 with the section's
mean heating). Failure is the first fibre to reach the critical TSI, 0.995, and
is reported as crack initiation.

A beam whose section forces follow from statics (axial bar, pure bending,
cantilever, simply supported beam) is a set of independent sections; one whose
forces depend on its stiffness (built-in ends, continuous spans) needs the
sections coupled through a global stiffness solve, which this version does not do.

Units: SI. Deterministic and offline.
"""

import math
from dataclasses import dataclass

import numpy as np

from tools.umt import entropy

READINGS = ("A", "B")
MACRO_YIELD_DP600 = 440e6  # Pa, Table 2 of the paper: the model assumes every fibre stays below it
SEED_B = 9.155e-8  # starting TSI for reading B; fitted, see calibrated_seed


@dataclass(frozen=True)
class RoundSection:
    """A solid circular cross-section cut into fibres.

    Rings are thinner toward the surface (edges at R sin(pi j / 2n)), so the
    outermost fibre sits within 0.2 % of the surface where a fatigue crack
    starts; one fibre of every ring lies on each axis.
    """

    diameter: float
    rings: int = 24
    sectors: int = 96

    def fibres(self):
        """(y, z, area) of every fibre, as numpy arrays."""
        radius = self.diameter / 2
        edges = radius * np.sin(np.pi * np.arange(self.rings + 1) / (2 * self.rings))
        inner, outer = edges[:-1], edges[1:]
        half = math.pi / self.sectors
        centroid = (2 / 3) * (outer**3 - inner**3) / (outer**2 - inner**2) * math.sin(half) / half
        r = np.repeat(centroid, self.sectors)
        angle = np.tile(2 * half * np.arange(self.sectors), self.rings)
        area = np.repeat((outer**2 - inner**2) * half, self.sectors)
        return r * np.cos(angle), r * np.sin(angle), area

    @property
    def area(self):
        return math.pi * self.diameter**2 / 4

    @property
    def section_modulus(self):
        """pi d^3 / 32: the bending moment per unit of nominal surface stress."""
        return math.pi * self.diameter**3 / 32


def plastic_work(material, stress_amplitude):
    """entropy.plastic_work_per_cycle for an array of stress amplitudes."""
    over = np.abs(stress_amplitude) - material.micro_yield
    return np.where(over > 0, 4 * material.micro_yield * over / material.plastic_modulus, 0.0)


def _odds(index):
    return index / (1 - index)


def _from_odds(odds):
    return odds / (1 + odds)


class _Section:
    """The fibres of one section under fully reversed section forces (N, M_y, M_z) of given amplitude.

    M_y bends about the y axis (stress varies with z): M_y = sum(sigma z A).
    """

    def __init__(self, material, section, forces, reading):
        if reading not in READINGS:
            raise ValueError(f"reading must be one of {READINGS}, got {reading!r}")
        self.material, self.reading = material, reading
        self.y, self.z, self.area = section.fibres()
        self.shape = np.stack([np.ones_like(self.y), self.z, self.y])  # eps = a + b z + c y
        self.forces = np.asarray(forces, dtype=float)

    def stresses(self, index):
        """(pristine sigma0, carried (1 - Phi) sigma0) of every fibre at the load peak."""
        stiffness = self.material.elastic_modulus * (1 - index) * self.area
        matrix = (self.shape * stiffness) @ self.shape.T
        strain = np.linalg.solve(matrix, self.forces) @ self.shape
        pristine = self.material.elastic_modulus * strain
        return pristine, (1 - index) * pristine

    def work(self, index):
        """Micro-plastic work per cycle of every fibre, from its driving stress."""
        pristine, carried = self.stresses(index)
        return plastic_work(self.material, pristine if self.reading == "B" else carried)


def simulate_section(
    material,
    section,
    forces,
    reading="A",
    seed=None,
    frequency=entropy.PAPER_FREQUENCY,
    critical=entropy.PAPER_CRITICAL,
    ambient=entropy.PAPER_AMBIENT,
    max_cycles=1e9,
    max_step=0.01,
    macro_yield=MACRO_YIELD_DP600,
):
    """Fatigue of one cross-section under fully reversed section forces.

    forces: amplitudes (N, M_y, M_z) in N and N m.
    seed: starting TSI of every fibre; entropy.PAPER_SEED for reading A and
        SEED_B for reading B unless given.

    Returns a dict:
        cycles_to_failure   cycles until the first fibre reaches `critical`
                            (crack initiation), or None for a run-out
        failed_at           (y, z) of that fibre, None for a run-out
        run_out_reason      why no fibre failed, None if one did
        beyond_yield        True if any fibre's driving stress passed `macro_yield`
                            at any point: the paper's model assumes the bar
                            stays elastic, so the result is then outside it
        final               {"index", "carried", "pristine"} arrays at the end, with "y", "z"
        history             [{"cycles", "max_index", "max_carried", "max_pristine", "temperature"}, ...]
    """
    if seed is None:
        seed = entropy.PAPER_SEED if reading == "A" else SEED_B
    if not 0 < seed < critical < 1:
        raise ValueError(f"need 0 < starting TSI < critical TSI < 1, got {seed} and {critical}")
    state = _Section(material, section, forces, reading)
    k, fv = material.entropy_scale, material.defect_fraction
    total_area = state.area.sum()
    capacity = material.density * material.specific_heat
    index = np.full(state.y.shape, float(seed))
    temperature, cycles = ambient, 0.0
    history = []

    def steady(mid_index, work):
        heating = float((mid_index * fv * work * state.area).sum() / total_area) * frequency  # W/m^3
        return ambient + heating * material.thermal_time / capacity

    def advance(index, temperature, work, block):
        """Every fibre's TSI and the bar's temperature through `block` cycles (as entropy.advance)."""
        decay = math.exp(-block / (frequency * material.thermal_time))
        new_index, new_temperature = index, temperature
        for _ in range(3):
            mid_index = 0.5 * (index + new_index)
            mid_temperature = 0.5 * (temperature + new_temperature)
            target = steady(mid_index, work)
            new_temperature = target + (temperature - target) * decay
            new_index = _from_odds(_odds(index) * np.exp(k * fv * work * block / mid_temperature))
        return np.minimum(new_index, critical), new_temperature

    def block_for(index, temperature, work):
        """Cycles for the fastest fibre to rise by max_step (or reach critical)."""
        active = work > 0
        target = np.minimum(index[active] + max_step, critical)
        rate = k * fv * work[active] / temperature
        return float((np.log(_odds(target) / _odds(index[active])) / rate).min())

    def record(index):
        pristine, carried = state.stresses(index)
        history.append(
            {
                "cycles": cycles,
                "max_index": float(index.max()),
                "max_carried": float(np.abs(carried).max()),
                "max_pristine": float(np.abs(pristine).max()),
                "temperature": temperature,
            }
        )
        return pristine, carried

    reason, beyond_yield = None, False
    driving = (lambda pristine, carried: pristine) if reading == "B" else (lambda pristine, carried: carried)
    while True:
        pristine, carried = record(index)
        beyond_yield |= bool(np.abs(driving(pristine, carried)).max() > macro_yield)
        if index.max() >= critical:
            break
        work = state.work(index)
        if not (work > 0).any():
            reason = "no fibre is stressed above the micro yield stress, so the TSI stops growing"
            break
        if cycles >= max_cycles:
            reason = f"still short of the critical TSI after {max_cycles:.3g} cycles"
            break
        # size the block at the start, then again with the work and temperature at its middle
        block = block_for(index, temperature, work)
        mid_index, mid_temperature = advance(index, temperature, work, 0.5 * block)
        work = state.work(mid_index)
        if not (work > 0).any():
            work = state.work(index)
        block = min(block_for(index, mid_temperature, work), max_cycles - cycles)
        index, temperature = advance(index, temperature, work, block)
        cycles += block
        # the fibre that was aimed at the critical TSI lands on it, not a rounding error short
        index[index > critical - 1e-9] = critical

    failed = index.max() >= critical
    where = int(index.argmax())
    return {
        "cycles_to_failure": cycles if failed else None,
        "failed_at": (float(state.y[where]), float(state.z[where])) if failed else None,
        "run_out_reason": None if failed else reason,
        "beyond_yield": beyond_yield,
        "final": {"index": index, "carried": carried, "pristine": pristine, "y": state.y, "z": state.z},
        "history": history,
    }


def axial(section, stress_amplitude):
    """Section forces for a fully reversed axial stress amplitude (nominal, N/A)."""
    return (stress_amplitude * section.area, 0.0, 0.0)


def bending(section, stress_amplitude):
    """Section forces for a fully reversed bending moment with this nominal surface stress (M/S)."""
    return (0.0, stress_amplitude * section.section_modulus, 0.0)


def calibrated_seed(material, reading, stress_amplitude=300e6, target_cycles=1.4e5, **options):
    """The starting TSI that gives `target_cycles` under axial load, by bisection on its logarithm.

    The paper's one fatigue life to match: 1.4e5 cycles at 300 MPa. Under
    reading A this reproduces entropy.PAPER_SEED; under B it gives SEED_B.
    """
    section = RoundSection(0.0064, rings=2, sectors=4)  # axial load: every fibre alike
    low, high = math.log(1e-14), math.log(0.5)
    for _ in range(60):
        middle = 0.5 * (low + high)
        life = simulate_section(material, section, axial(section, stress_amplitude), reading, math.exp(middle), **options)
        cycles = life["cycles_to_failure"]
        if cycles is not None and cycles < target_cycles:
            high = middle  # failed too soon: start less degraded
        else:
            low = middle
    return math.exp(0.5 * (low + high))
