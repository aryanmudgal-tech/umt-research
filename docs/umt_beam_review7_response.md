# Response to the review of version 6.0 (15 December 2026)

**Code:** `umt_beam.py` version 6.1, SHA-256 `dd0bcd458a0cdd272db2b9070b5c8812323e57384321902ffccdaae33a9cbe34`, commit `7f1c231` of github.com/aryanmudgal-tech/umt-research. Every result prints the version, this SHA-256 and the SHA-256 of both manuscripts, which are unchanged.
**Tests:** `python -m pytest evals/test_umt_beam_*.py` (107 tests, about a minute).
**Numbers:** `benchmarks/umt_beam/results.txt`, every table computed with this exact file.

I accept the conclusion of the review: version 6.0 is a working research baseline and not a validated predictor of damping in A36. Of the seven requests I agree with six as written. With the first I agree in part: the work defect of Eq. (64) is now an acceptance criterion, tested over the whole run against the mechanical loss, but not on each update, for a reason a test shows.

| Request | Result | Section |
|---|---|---|
| 1. Eq. (64) and acceptance | The summed defect is an acceptance check against the mechanical loss; n against 2n is kept. It is not a gate on each update, and I propose a wording for Section 8.4 | 1 |
| 2. T_mid in Eq. (63) | Done, at the middle of every substep; second order, with a regression test and a table | 2 |
| 3. Mechanical and chemical acceptance apart | Done: a mechanical energy check on the scale of the mechanical loss; every energy check also gives joules | 3 |
| 4. Reaction scope | Done: forward and irreversible only, with G, H and L supplied; recovery and healing listed as not implemented | 4 |
| 5. 900 N space-time study | Done in three levels, step, length and section together | 5 |
| 6. Interior points | Done: points named by position, read the same way in every mesh, traced at every step and tested in the strict mode | 5 |
| 7. Provenance | Kept, and the version is now 6.1 | |

## 1. The work defect of Eq. (64)

**What the program does now.** Every run's numerical status includes the check

> material work defect, JMPS Eq. (64): absolute substep defects summed over the run, over the mechanical loss ≤ tolerance (1e-2 by default).

The agreement of n and 2n substeps at every point in every step is kept as it was. Both are required: a run that fails either is NOT ACCEPTED, exploratory or strict.

**Why not on each update.** I first tested what a gate on each update would do. A pinning branch slides, then the strain reverses inside one step (`test_a_reversal_inside_a_step_is_missed_by_the_trapezoid_work_not_by_the_loss`):

| Substeps | 1 | 2 | 8 | 32 | 128 |
|---|---|---|---|---|---|
| Defect over the step's pinning loss | 1.000 | 0.44 | 0.027 | 1.9e-3 | 4.4e-5 |
| Pinning loss (J/m³) | 0.025427 | 0.025427 | 0.025427 | 0.025427 | 0.025427 |

In one substep the defect is the step's whole loss: the trapezoid of the end stresses, −r and +r, gives the branch no work at all. Substeps take the defect away and leave the loss unchanged to twelve digits. The defect is therefore an error of the work, and the equilibrium itself takes its work from the same end stresses. Removing the defect with substeps only moves it from the material's ledger into the "path work beyond the steps", and the mechanical energy balance of the body stays the same. Only a shorter global time step puts the reversal where the equilibrium can see it. This is the point of the review's Section 2.6, and it makes the defect a test of the time step.

A gate on each update would spend substeps without changing the damping. A check of the sum over the run measures what matters, the error of the work against the loss, and it fails when the time step is too long:

| 100 N ring-down (Table 1), steps in 10 ms | 20 | 40 | 80 | 160 | 320 | 640 |
|---|---|---|---|---|---|---|
| Work defect over the loss | 84 % | 34 % | 13 % | 5.6 % | 2.6 % | 1.3 % |
| Mechanical imbalance over the loss | 44 % | 22 % | 14 % | 9.2 % | 5.8 % | 3.1 % |

Both halve with the time step and not with the substeps, which reach 32 in these runs. The 100 N run at 320 steps is therefore NOT ACCEPTED by both checks, as well as by its time-step study (Table 11). The 900 N run is accepted by both at every level of Section 5 (0.16 % and 0.25 % at the finest), because its loss is mostly microplastic flow, which a reversal inside a step disturbs far less than it disturbs the sliding of a pinning branch.

**The conditions of the review.** Passivity is unchanged, because the check does not alter the update and every loss is still non-negative by construction. The defect is zero to rounding for the branches integrated exactly (elastic, relaxation, viscous), so what remains is integration error of the pinning and microplastic branches, not a constitutive discrepancy. The denominator is the mechanical loss of the run, not the energy in play and not the chemical work.

**Proposed wording for Section 8.4**, for the authors to decide: "A run is accepted only when the absolute substep defects, summed over the run, are within a tolerance scaled by the mechanical loss of the run, and when successive uniform substep refinements agree in entropy, internal variables and loss at every step. The defect is not a gate on each update: at a strain reversal inside a step it equals the step's sliding loss, and a shorter time step removes it, not more substeps."

## 2. T_mid in Eq. (63)

The review is right. The update was given the temperature at the end of each substep. It now takes the temperature at the middle of each substep, T_mid, for the entropies of Eq. (57), for the frozen-source substep of Eq. (63), and for the relaxation times. The tangent uses the same temperature.

Same case as the review: a fixed power with the temperature rising linearly from 298 K to 398 K over 1 s (Table 13, `test_the_entropy_of_a_heating_step_uses_the_temperature_of_each_substeps_middle`):

| Substeps | 1 | 4 | 16 | 64 |
|---|---|---|---|---|
| Substep end (version 6.0) | −13.17 % | −3.55 % | −0.905 % | −0.227 % |
| Substep middle (version 6.1) | −0.69 % | −0.044 % | −0.0028 % | −0.00017 % |

The end-temperature column reproduces the review's numbers. At the middle the error is second order, falling 16-fold for each fourfold refinement, and one substep is already better than 64 were. The test checks the program's entropy against the midpoint sum to 1e-12 and the 16-fold fall.

Under nonisothermal loading in a whole body, the reacting benchmark (Table 10) now gives:

| Steps in the cycle | 10 | 20 | 40 | 80 |
|---|---|---|---|---|
| Entropy imbalance, version 6.0 (J/K) | 2.8e-5 | 2.2e-5 | 1.3e-5 | 7.2e-6 |
| Entropy imbalance, version 6.1 (J/K) | −7.3e-7 | −1.3e-7 | −2.3e-8 | −4.9e-9 |

The imbalance now falls about fivefold per halving instead of twofold, and at 80 steps it is 1,500 times smaller, 8e-9 of the 0.59 J/K produced.

## 3. Mechanical and chemical acceptance apart

**What the program does now.** A new check compares the largest imbalance of the mechanical energy (work, kinetic and stored energy and the losses, spec Eq. 18) with the mechanical loss of the run. The first law of the whole body, mechanical, thermal and chemical, is kept as its own check against the energy in play. Every energy check now gives its imbalance in joules beside the ratio, in the summary and in `acceptance.json`.

The test `test_a_large_chemical_ledger_cannot_hide_a_mechanical_error` uses the review's numbers: 211 J of chemical work and 0.019 J of mechanical loss. An imbalance of 1 mJ passes the whole-body first law at 4.7e-6 and fails the mechanical check at 5.3 %.

The real benchmark with the reaction (Table 10):

| Steps in the cycle | 10 | 20 | 40 | 80 |
|---|---|---|---|---|
| Mechanical imbalance (J) | 1.4e-3 | 2.8e-4 | 1.2e-4 | 3.6e-5 |
| Mechanical imbalance over the mechanical loss | 10.5 % | 1.5 % | 0.62 % | 0.19 % |
| Work defect over the mechanical loss | 1.5 % | 1.2 % | 0.84 % | 0.47 % |

Against the energy in play, about 211 J, all four would pass. On the mechanical scale, the 10-step and 20-step runs fail both checks, and the 40-step and 80-step runs pass both.

## 4. The reaction is forward only

I agree. Every summary now lists, under what is not implemented: "recovery, healing and reverse transformation: the structural reaction runs forward only, irreversibly, with G, H and L entered by the user, and its heat raises s_k, so g_k never rises and Phi_k never falls; a reverse process would need its own law, external work, state entropy and energy ledger, which are not derived here". A run with a reaction says the same beside its ledger, and the vacancy reaction and transport stay listed as not implemented. The traceability matrix says it at Eq. (55).

## 5. The 900 N case: step, length and section together, and interior points

**Interior points.** An input can now name points inside the body (`output.probes`, or the question among the advanced settings). Each point is read from the triquadratic polynomial through the 27 Gauss points of the element that holds it. That polynomial is exact for any field quadratic in the element, and it gives the same material point in every mesh. The stress, the axial stress, Φc, Φk, s_c and s_k at each point are written at every step to `history.csv` and given in the summary. The strict mode tests the largest von Mises stress, Φc and Φk at each point with the whole-body outcomes. The largest value at one Gauss point stays reported and untested.

The 900 N input now traces two points:

- **Point 1** at (0.03, 0.007, 0.003) m: 3 cm from the clamp, at 70 % of the half depth, inside the microplastic zone.
- **Point 2** at (0.21, 0.004, 0.003) m: past mid-span, where the steel stays elastic.

Neither lies on an element boundary in any of the meshes.

**Step, length and section refined together** (Table 12, 10 ms after the release):

| Level | 4×1×1, 160 steps | 8×2×2, 320 steps | 16×4×4, 640 steps | Last change | Ratio of changes |
|---|---|---|---|---|---|
| Vibration frequency (Hz) | 104.41 | 100.40 | 99.62 | 0.78 % | 5.2 |
| Largest displacement (mm) | 6.876 | 7.129 | 7.195 | 0.92 % | 3.9 |
| Largest kinetic energy (J) | 3.046 | 3.114 | 3.138 | 0.76 % | 2.9 |
| Total loss (mJ) | 76.18 | 109.78 | 124.03 | 11.5 % | 2.4 |
| Microplastic loss (mJ) | 74.71 | 108.14 | 122.18 | 11.5 % | 2.4 |
| Relaxation loss (mJ) | 0.703 | 0.783 | 0.807 | 3.1 % | 3.2 |
| Pinning loss (mJ) | 0.752 | 0.835 | 1.016 | 18 % | 0.5 |
| Release energy (mJ) | 0.0156 | 0.0234 | 0.0257 | 9.0 % | 3.4 |
| Mean Φc (1e-6) | 1.500 | 2.272 | 2.539 | 10.5 % | 2.9 |
| Mean Φk (1e-6) | 1.459 | 2.226 | 2.489 | 10.6 % | 2.9 |
| **Point 1**: largest von Mises stress (MPa) | 168.7 | 221.2 | 212.4 | 4.2 % | |
| **Point 1**: Φc (1e-5) | 0.832 | 1.678 | 1.825 | 8.1 % | 5.7 |
| **Point 1**: Φk (1e-5) | 0.823 | 1.665 | 1.812 | 8.1 % | 5.7 |
| **Point 1**: s_c (1e-3 J/(kg K)) | 1.239 | 2.497 | 2.717 | 8.1 % | 5.7 |
| **Point 1**: s_k (1e-3 J/(kg K)) | 1.226 | 2.478 | 2.698 | 8.1 % | 5.7 |
| **Point 2**: largest von Mises stress (MPa) | 47.23 | 52.94 | 54.51 | 2.9 % | 3.6 |
| **Point 2**: Φc (1e-8) | 1.887 | 1.917 | 1.884 | 1.7 % | |
| **Point 2**: Φk | 0 | 0 | 0 | | |
| Largest von Mises stress, one Gauss point (MPa) | 196.3 | 273.2 | 326.8 | 16 % | 1.4 |
| Largest Φc, one Gauss point (1e-5) | 1.352 | 4.074 | 5.899 | 31 % | 1.5 |
| Work defect over the loss | 0.74 % | 0.31 % | 0.16 % | | |
| Mechanical imbalance over the loss | 0.40 % | 0.30 % | 0.25 % | | |

Each level halves the time step and the element size in all three directions. The "ratio of changes" is the first change over the last; 2 means first order and 4 second order.

**What converges.** The motion is converged to about 1 %. At point 1, inside the microplastic zone and 3 cm from the clamp, Φc and Φk change 8 % at the last refinement, and their changes fall by 5.7 per level. Extrapolating with that ratio puts their limit near 1.84e-5, 2 % above the finest level. The largest stress at point 1 went up and then down, so I give its last change, 4 %, and no extrapolation. Point 2 stays elastic: Φk is zero there at every level, and its Φc of 1.9e-8 moves by under 2 % without a trend.

**What converges slowly.** The total loss changes 11.5 % at the last refinement, and its changes fall by 2.4 per level, about first order. Extrapolating with that ratio gives a limit near 134 mJ, so the finest level is about 8 % low and the input file's mesh (8×2×2) about 18 % low. The means of Φc and Φk behave the same way, with the finest level about 5 % low. This estimate rests on three levels, the coarsest of which has one element across the section, so I quote the total loss as 134 mJ to within about 10 %. That is not converged. The pinning loss, under 1 % of the total, does not converge at these levels.

**What does not converge.** The largest stress and the largest Φc at one Gauss point change 16 % and 31 % at the last refinement, and their changes hardly fall (ratio 1.4 to 1.5). They sit at the clamped edge, where the elastic stress is singular. As the review asked, I report them and do not use them.

**Why the loss converges slowly.** The microplastic loss is concentrated next to the clamp, where the stress grows as the mesh resolves the singular edge, and the loss there is integrable but slow to resolve with a uniform mesh. A mesh graded toward the clamp would be the efficient remedy, and the program does not have one. A fourth uniform level, 32×8×8 elements and 1280 steps with 30,051 unknowns, takes about 6 s a step on one core, about two hours, and I did not run it.

**Conclusion for the 900 N case.** The motion and the state at an interior point converge with the mesh. The total damping does not yet: on these three levels it is 134 mJ to within about 10 %. As the review says, no definitive A36 damping number should be drawn from this calculation.

## 6. What is still open

1. A converged total loss for the 900 N case, which needs a mesh graded toward the clamp or a fourth level (about two hours). The interior-point values converge already
2. Physical validation with independently measured parameters. The values are still the manuscript's illustrative ones.
3. Automatic control of the dynamic time step. The work-defect and mechanical checks now detect a step that is too long, but the program does not choose a shorter one.
4. Recovery, healing and the vacancy mechanisms, if the authors want them in the beam solver.
