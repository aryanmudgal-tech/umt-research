"""The configurational and vibrational entropy of vacancies against temperature: Lee & Basaran (2022), Sections 3.1-3.2.

Eq. (13) gives the equilibrium vacancy concentration,

    C_v = exp((T ds_v - dh_f) / (k_B T)),

Eq. (9) the change of configurational entropy from temperature 1 to temperature 2,

    dS_c = k_B N [C_v2 ln((1 - C_v2) / C_v2) - C_v1 ln((1 - C_v1) / C_v1)],

and Eq. (11) the change of vibrational entropy, dS_vib = (n_2 - n_1) ds_v with n = N C_v.
N, the lattice sites in a cubic metre, is N_A rho / A_w. Every value is Table 1's as the
paper prints it, and Eq. (13) gives back the concentrations it prints in Eq. (14):
6.1e-18 at 298 K and 2.35e-13 at 398 K. Its Figs. 2 and 3 draw the two entropies as
the metal warms from 298 K to 398 K.

The sizes do not follow from the equations: evaluated from them, the changes from 298 K
to 398 K are 8.0e-6 and 6.6e-7 J K^-1 m^-3, where Table 3 gives about 1e-7 and 1e-8. The
paper does not say what N or units its figures use, so the values here follow the
printed equations, and the report says so.
"""

import math

import numpy as np

SOURCE = "Lee & Basaran (2022), Table 1"
AVOGADRO = 6.023e23  # atoms/mol
ATOMIC_WEIGHT = 55.85  # g/mol, iron
DENSITY = 7.894  # g/cm^3, steel
FORMATION_ENERGY = 1.08  # eV, a vacancy in iron
BOLTZMANN_EV = 8.62e-5  # eV/K
BOLTZMANN = 1.38e-23  # J/K
VIBRATION = 2.4  # k_B per vacancy, bcc crystals
ROOM = 298.0  # K, where Figs. 2 and 3 start
PRINTED_CONCENTRATIONS = {298.0: 6.1e-18, 398.0: 2.35e-13}  # Eq. (14)
TABLE_3 = {"configurational": 1e-7, "vibrational": 1e-8}  # J K^-1 m^-3, orders of magnitude


def sites():
    """N, the lattice sites in a cubic metre of steel."""
    return AVOGADRO * DENSITY / ATOMIC_WEIGHT * 1e6


def concentration(temperature):
    """C_v of Eq. (13) at each temperature in K."""
    T = np.asarray(temperature, dtype=float)
    return np.exp((T * VIBRATION * BOLTZMANN_EV - FORMATION_ENERGY) / (BOLTZMANN_EV * T))


def _disorder(c):
    return c * np.log((1 - c) / c)


def configurational(temperature, start=ROOM):
    """dS_c of Eq. (9) from `start` to each temperature, in J K^-1 m^-3."""
    return BOLTZMANN * sites() * (_disorder(concentration(temperature)) - _disorder(concentration(start)))


def vibrational(temperature, start=ROOM):
    """dS_vib of Eq. (11) from `start` to each temperature, in J K^-1 m^-3."""
    return (concentration(temperature) - concentration(start)) * sites() * VIBRATION * BOLTZMANN


MECHANISMS = {"configurational": configurational, "vibrational": vibrational}
ROWS = (  # the values of Table 1, as the report lists them
    ("Avogadro's number", f"{AVOGADRO:.4g} atoms/mol"),
    ("Atomic weight of iron", f"{ATOMIC_WEIGHT:g} g/mol"),
    ("Density of steel", f"{DENSITY:g} g/cm³"),
    ("Vacancy formation energy for iron", f"{FORMATION_ENERGY:g} eV"),
    ("Boltzmann constant", f"{BOLTZMANN_EV:.3g} eV/K, {BOLTZMANN:.3g} J/K"),
    ("Vibrational entropy of a vacancy, bcc", f"{VIBRATION:g} k_B per atom"),
)
assert math.isclose(sites(), 8.513e28, rel_tol=1e-3)
