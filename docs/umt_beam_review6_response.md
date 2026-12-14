# Response to the review of the fifth revision (packet of 14 December 2026)

**Code:** `umt_beam.py` version 6.0, SHA-256 `bd09d0564bfa62e39499d4d7bf0700ab1660711ca58971db207e03794a2e933d`, commit `ba51c52` of github.com/aryanmudgal-tech/umt-research. The program prints its version, its SHA-256 and the SHA-256 of both manuscripts at the top of every result.
**Tests:** `python -m pytest evals/test_umt_beam_*.py` (101 tests, about a minute).
**Numbers:** `benchmarks/umt_beam/results.txt`, all computed with this exact file.

I accept the conclusion of the review: this is a research prototype, not a validated predictor of damping in A36. I agree with its points, and the changes below follow them.

| Requested | Result | Where |
|---|---|---|
| (i) Traceability matrix for both manuscripts | Done: all 66 and 27 numbered equations | `docs/umt_beam_traceability.md` |
| (ii) Reaction energy ledger | Closed for the structural reaction, and tested. Vacancy mechanisms: declared not implemented | Section 1 |
| (iii) Time and space convergence | Studied, with one case refined in both together. The 100 N loss is known to a few per cent. The 900 N loss is **not** converged in the mesh | Section 2 |
| (iv) Acceptance flags and strict mode | Done. At 1 %, the strict mode rejects our own benchmark | Section 3 |
| (v) Code, tests, inputs, outputs, identifiers | In this package | |

## 1. Reactions

**What was wrong.** The prescribed power Dχ added Dχ Δt / T to s_k and to the physical entropy, and no energy anywhere. For a body of volume V over a time t, heat Dχ V t was missing from the first law, and so was the work of whatever drove the reaction.

**What the program does now.** It solves the structural reaction of Section 6.8, Eqs. (55)-(56), at every Gauss point:

- The state is χ, from 0 to 1, with the stored chemical energy ψ = H χ² / 2.
- The external reservoir holds the driving force G constant and supplies the work G Δχ.
- Of that work, H Δ(χ²) / 2 is stored. The rest, Q = G Δχ − H Δ(χ²) / 2 ≥ 0, is dissipated.
- Q drives s_k, enters the physical entropy once as Q / T, and heats the steel. It does not enter s_c (Eq. 57).

The first law of the whole body is now

mechanical work + chemical work = Δ(kinetic + stored) + Δ(coupling energy) + Δ(chemical energy) + heat held + heat to the surroundings.

**What is assumed.** The reservoir supplies work and no entropy. ψ does not depend on temperature, so the reaction has no latent heat and adds no state entropy of its own. The reaction runs forward only. G, H and L are constants the user enters, and the model is the manuscript's simplified one, not the kinetics of a particular phase change.

**Tests.** (a) The closed form against the kinetics integrated in small steps, with H = 0 and the stop at χ = 1. (b) An insulated beam with no load: its temperature rise is Q / (ρ0 c) to 1e-9, and its entropy change is ρ0 c ln(T1/T0). (c) A loaded beam with reaction, microplastic flow, relaxation, thermal expansion and convection together.

**Closed ledger with everything active** (Table 10, one load cycle):

| Energies at the end of the cycle, 80 steps | J |
|---|---|
| Chemical work of the reservoir, G Δχ | 210.99517 |
| Chemical energy stored | 34.78044 |
| Heat of the reaction, Q | 176.21473 |
| Mechanical work | 0.02221 |
| Mechanical losses | 0.01924 |
| Coupling energy | 2.94790 |
| Heat held by the steel | 170.54784 |
| Heat to the surroundings | 2.74059 |

| Steps in the cycle | 10 | 20 | 40 | 80 |
|---|---|---|---|---|
| Chemical balance: work − stored − Q (J) | 0 | 6e-14 | 3e-14 | 1e-13 |
| First law, largest imbalance (J) | 1.4e-3 | 2.8e-4 | 1.2e-4 | 3.6e-5 |
| Entropy imbalance over entropy produced | 4.7e-5 | 3.7e-5 | 2.2e-5 | 1.2e-5 |

The chemical part balances to rounding. The first-law imbalance comes from the mechanical side: at 80 steps it is 2e-7 of the energy in play and 0.19 % of the small mechanical loss, and it falls as the step is refined.

**The prescribed power** remains as an input. Its energy is now counted too: the reservoir's work is taken as dissipated in full, so the heat reaches the steel. Every result that uses it says "PRESCRIBED ... not a computed reaction".

**Vacancies.** The beam solver has no vacancy concentration, no vacancy chemical potential and no vacancy transport, so Eqs. (48)-(54) are not implemented. I chose to narrow the scope and not to add them: they need a site density, a formation energy, mobilities and a reservoir potential that nobody has measured for this steel. The program states this with every result.

## 2. Convergence in time and space

**100 N ring-down, 10 ms after release.** The time step, the length and the section were each refined separately. The table gives the change at the last refinement:

| Outcome | Time step, 320 → 640 | Length, 16 → 32 | Section, 2×2 → 4×4 |
|---|---|---|---|
| Vibration frequency (99.7 Hz) | 0.05 % | 0.23 % | 0.07 % |
| Largest displacement | 0 (set by the release) | 0.31 % | 0.10 % |
| Largest kinetic energy | 0.08 % | 0.29 % | 0.09 % |
| Largest stored energy | 0 (set by the release) | 0.31 % | 0.10 % |
| Relaxation loss | 0.007 % | 1.2 % | 0.30 % |
| Pinning loss | 1.9 % | 0.32 % | 0.08 % |
| Total loss | 1.8 % | 0.23 % | 0.06 % |
| Mean Φc | 1.5 % | 0.14 % | 0.002 % |
| Largest Φc, one Gauss point | 3.4 % | 0.79 % | 4.9 % |
| Largest von Mises stress, one Gauss point | 1.7 % | 5.0 % | 4.6 % |

Φk stays zero in this case. The 900 N case below covers it.

**The 23 % change of the kinetic energy.** That was the value at the last instant. The beam is then close to a turning point, where the kinetic energy is about 4 % of its peak, so a small shift of phase changes it a lot. The peak kinetic energy changes by 0.29 % or less in all three refinements. The studies now compare the peak.

**The values at one Gauss point do not converge at the clamped end.** The elastic stress there grows without limit as the mesh is refined, and a largest value of Φc follows the local stress. I report these values and do not accept them. The means and the totals are the quantities to quote.

**Time step, length and section refined together** (Table 9):

| Level | 4×1×1, 80 steps | 8×2×2, 160 steps | 16×4×4, 320 steps | Last change |
|---|---|---|---|---|
| Vibration frequency (Hz) | 103.646 | 100.298 | 99.629 | 0.7 % |
| Largest displacement (mm) | 0.7679 | 0.7950 | 0.8022 | 0.9 % |
| Largest kinetic energy (mJ) | 38.02 | 39.13 | 39.53 | 1.0 % |
| Largest stored energy (mJ) | 38.20 | 39.58 | 39.94 | 0.9 % |
| Total loss (µJ) | 136.8 | 157.6 | 162.5 | 3.0 % |
| Mean Φc (1e-9) | 2.972 | 3.441 | 3.534 | 2.6 % |

**How accurate the loss is.** The changes fall by about 4 per level, which would put the remaining error of the total loss near 1 %. I do not trust that figure, because refining the time step raises the loss while refining the length lowers it, and the two partly cancel. The time-step series alone (143.8, 156.9, 162.6, 165.6 µJ at 80 to 640 steps, with changes falling by 1.9) points to about 169 µJ. On that estimate the loss at 320 steps is 4 % low and at 640 steps 2 % low. Over 20 ms, in the previous response, the same halving changed the loss by only 0.26 %, so the error also depends on where the record ends.

**900 N ring-down with microplastic flow** (Table 3, one refinement further than last time):

| Steps in 10 ms | 640 | 1280 | 2560 | 5120 | Last change |
|---|---|---|---|---|---|
| Total loss (mJ) | 110.60 | 111.32 | 110.78 | 110.83 | 0.05 % |
| Microplastic loss (mJ) | 108.79 | 109.48 | 108.93 | 108.99 | 0.06 % |
| Pinning loss (mJ) | 0.998 | 1.039 | 1.043 | 1.034 | 0.9 % |
| Mean Φc (1e-6) | 2.2867 | 2.2998 | 2.2899 | 2.2909 | 0.04 % |
| Mean Φk (1e-6) | 2.2383 | 2.2507 | 2.2407 | 2.2419 | 0.05 % |
| Largest Φc (1e-5) | 4.109 | 4.134 | 4.140 | 4.112 | 0.7 % |
| Largest Φk (1e-5) | 4.088 | 4.113 | 4.119 | 4.091 | 0.7 % |

**Error estimate.** The sequence still goes up and down, so an extrapolated limit would mean nothing. I use the largest change over the last two halvings instead: the total loss is 110.8 ± 0.5 mJ (0.5 %), the pinning loss is good to 1 %, the means of Φc and Φk to 0.5 %, and their largest values to 0.7 %. These figures are for the time step only.

**The mesh of this case is too coarse, and the mesh error is the larger one.** The table above uses 8×2×2 elements, as before. I refined that mesh for the first time (Tables 3b and 3c, 320 steps):

| Change when the mesh is refined | Length, 8 → 16 | Section, 2×2 → 4×4 |
|---|---|---|
| Vibration frequency | 0.7 % | 0.14 % |
| Largest displacement | 0.8 % | 0.16 % |
| Largest kinetic energy | 0.7 % | 0.12 % |
| Total loss | 5.3 % | 5.8 % |
| Mean Φc | 5.6 % | 4.5 % |
| Mean Φk | 5.6 % | 4.6 % |
| Largest Φc and Φk, one Gauss point | 22 % | 17 % |

Both refinements raise the loss, because the plastic flow is concentrated at the clamped end. The 110.8 mJ above is therefore too low, by an amount I estimate at 10 % or more. I have not run both refinements together, so I give no converged value for this case. Its motion is converged to about 1 %; its damping is not.

## 3. Numerical acceptance

Each run now ends with one of three statuses, printed first in the summary and saved in `acceptance.json` with every quantity, its tolerance, and pass or fail:

- **ACCEPTED**: every check passed, the convergence studies included.
- **NOT ACCEPTED**: at least one check failed.
- **NOT ASSESSED**: nothing failed, but convergence was not studied. An ordinary run gets this status and is marked as not to be quoted.

`--strict`, or the matching question in the interface, runs the problem again with half the time step, with twice the elements along the length and with half the element size across the section. It exits with an error unless the status is ACCEPTED.

| Check | Limit |
|---|---|
| Equilibrium residual over the force scale | 1e-8 |
| Material substeps unresolved at their limit | none allowed |
| Change of the released state when the preparation steps are doubled | 1e-2, set by the user |
| Error of the applied impulse, worst step or whole run | 1e-2 |
| Chemical energy balance | 1e-9 |
| First-law imbalance over the energy in play (with the temperature field) | 1e-3 |
| Entropy imbalance over the entropy produced (with the temperature field) | 1e-2 |
| Change of every outcome under each of the three refinements | 1e-2, set by the user |

**Strict mode on our own benchmark** (Table 11): the 100 N ring-down at 320 steps is **NOT ACCEPTED** at 1 %. Halving the time step changes the pinning loss by 1.9 %, and doubling the elements along the length changes the relaxation loss by 1.2 %. The same run would pass at 2 %.

Two limits of this check: it measures the change of one refinement, which is an estimate of the error and not a bound, and it says nothing about the material parameters.

**Fourier entropy and Φc.** Beside Φc, the summary now says whether the Fourier entropy is left out as unresolved, with the largest value Φc could then take, or was declared vibration-generated by the input. In the second case it adds that the program cannot identify the origin of a gradient.

## 4. The two manuscripts

The packet settles the question of the version. `JMPS_TFE_Eq27_Revision` prints Eq. (27) without g_k^q, and the code agrees with it. An input that asks for that exponent is refused.

Preparing the matrix added tests of numbers the specification prints: the impulses 30, 71/3 and 21 N s of Eq. (22), and the unsymmetric tangent 4.52e-5 with ΔΦk = 1.20924e-5 under Eq. (26). The code reproduces them. The change of observer, Eq. (19), is also tested.

**Where the code differs from the text:**

1. **JMPS Section 8.4** accepts a substep when the work defect is small and successive refinements agree. The code uses only the second condition. It reports the defect.
2. **JMPS Eq. (43)** lets the Snoek-Köster time depend on Φk. The code has τ(T) only.
3. **Specification Section 10** allows the thermoelastic source to be linearised about T0. The code uses the step's T, because the linearised source loses the thermoelastic damping from the first law (shown in the previous response).
4. **Specification Eq. (27)** includes a supplied heat ρ0 r. The program has no input for it.

**Editorial proposals, separate from the code.** I agree with the four in the review: the new title and the local time of Section 8.2, "simplified thermodynamically admissible constitutive model" in Section 6.8, a clearer Q_o in Section 6.9, and the scalar M_v of Section 6.7. They are for the authors to decide. I have not edited either manuscript.

As asked, the code has no g_k in the Snoek times, no added −π0 Φ̇c nodal force, and no g_c on the recoverable stress.

## 5. What is still open

1. A mesh-converged loss for the 900 N case (Section 2).
2. Physical validation with independently measured parameters. The values used are the manuscript's illustrative ones.
3. Vacancy kinetics and transport, if the authors want them in the beam solver.
4. Automatic control of the dynamic time step. The strict mode detects a step that is too large; it does not choose a better one.
