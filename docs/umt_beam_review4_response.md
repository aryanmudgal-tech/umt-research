# Response to the review of 11 December 2026 ("Third Review of the UMT Finite-Element Implementation")

**Code reviewed:** `umt_beam.py` on `main`, github.com/aryanmudgal-tech/umt-research. The solver has not changed since that review. This document gives my position on each finding and the correction I will make; none of the corrections below is in the code yet.
**Checks:** every number below comes from `evals/umt_beam_review4_checks.py`, which runs against the reviewed code in about 30 s.

I checked the three new findings on the code, and all three are confirmed. I withdraw the companion-field proposal. On the microplastic return I accept the correction, and I add one result from refining the review's own test.

## Summary

| Review point | Response | Status |
|---|---|---|
| 1. Substepping is mandatory, with convergence of every loss, both entropies, both indices and the stored energy | Agree | On a branch, not merged |
| 2. The microplastic return is not Eqs. (35)-(36) | Confirmed, 55.5 % reproduced | To be corrected with the substeps |
| 3. The companion-field difference can be negative | Confirmed, proposal withdrawn | New rule in Section 3, to be coded |
| 3. Not all post-release Fourier entropy belongs to s_c | Confirmed by the zero-vibration test | Same rule |
| 4. The rectangular pulse puts 25 % of its impulse in the wrong step | Confirmed | Event-aware steps, to be coded |
| 5. Fourier quadrature and Snoek relaxation | Accepted by the review | Retained |
| 6. Independence of the preparation is not convergence | Agree | Study done, Section 5 |
| 7. Combined balance, thermoelastic loss per cycle, benchmark package | Agree | Open |

## 1. Material-point substepping

Agreed, and it is the next main piece of work. One step that ends at the strain it started from gives zero pinning loss, and resolving the turning point gives 0.0785714 J/m³. I had reproduced the same values.

A step will be accepted only when n and 2n substeps agree in each mechanism's dissipated energy, the internal strains, s_c and s_k, Φc and Φk, and the stored energy. The 221 to 312 µJ ring-down will be a required regression test, with its loss and both index histories converging under time-step refinement. The branch is not merged until these pass.

## 2. The microplastic return

**The finding is correct.** The manuscript holds f_n fixed during the return. The code repeats the return with f(Φk,n+1). I introduced that after the first review so that the end state would lie on the end-of-step yield surface, and I did not flag it as a departure from Eqs. (35)-(36). It should have been flagged.

I rebuilt the diagnostic with f_n = 0.0200 and f_n+1 = 0.03077. One step gives 1.3158e-4 with f_n held and 2.0468e-4 with the code, a difference of 55.5 %, as the review reports.

**What refinement shows.** I then divided the same straight strain path into equal substeps:

| Substeps | Slip, f_n held | Slip, code (f_n+1) | Heat, f_n held (J/m³) | Heat, code (J/m³) |
|---|---|---|---|---|
| 1 | 1.3158e-4 | 2.0468e-4 | 1.5504e4 | 2.4117e4 |
| 4 | 1.8723e-4 | 2.0468e-4 | 2.1643e4 | 2.3676e4 |
| 16 | 2.0036e-4 | 2.0468e-4 | 2.3146e4 | 2.3647e4 |
| 64 | 2.0360e-4 | 2.0468e-4 | 2.3521e4 | 2.3646e4 |
| 1024 | 2.0461e-4 | 2.0468e-4 | 2.3638e4 | 2.3646e4 |

Both algorithms converge to the same answer, a slip of 2.047e-4 and a heat of 2.365e4 J/m³. In this test the 55.5 % is therefore almost entirely the one-step error of the lagged update: its slip is 36 % low and its heat 34 % low, while the code's slip is converged and its heat is 2 % high. This is one proportional path from a virgin state, so it does not show that the end-of-step return is better in general.

**The correction.** I will follow the manuscript: f_n held inside each substep, with f updated by the entropy feedback between substeps. The table also shows why this has to be merged together with the substepping. Changing the return on `main` now, without substeps, would make a large step less accurate. The end-of-step version will stay only in the tests, as an independent check that both reach the same limit.

## 3. Fourier entropy and s_c

**The companion-field proposal is withdrawn.** The review's counterexample is right. With a companion gradient g and a vibration part −g/2, the difference is −3/4 of the companion's entropy production, so it cannot be a source for an irreversible history.

**Assigning all of it to s_c is also wrong.** I ran the zero-vibration test the review asks for: a bar at rest, no load, no thermal expansion, and an initial temperature variation of 5 K cos(πx/L). In 60 s the kinetic energy is exactly zero, yet the code raises Φc from 0 to 3.59e-4. That is spurious impulse dissipation.

**The rule I will implement:**

1. All Fourier entropy always enters the physical entropy, in every analysis.
2. It also enters s_c only in a dynamic run that starts from a uniform temperature, to a stated tolerance, with no independent heat source. This is the review's restricted assumption.
3. In every other case none of it enters s_c: a run that starts with temperature gradients, the preparation itself, and a static analysis. It is recorded in its own column, and the summary says that Φc leaves it out.

The zero-vibration test becomes a regression test, with Φc required to stay exactly constant while the physical entropy grows.

One consequence should be known. A preload usually leaves some temperature gradient, so many released runs will fall under rule 3. A specimen can be brought under rule 2 by holding it until the temperature evens out. The slowest decay time through a section of depth h is h²/(π²a), with a = k/(ρ0 c). For a 50 mm insulated steel section that is about 19 s, so the hold has to be several times that. The summary will print the temperature spread at release.

**A correction to my last response.** I wrote that a gradient reverses within a Crank-Nicolson step only when λΔt > 2. That holds for free decay only. In a vibrating beam the gradient reverses every half cycle, so some steps contain a reversal however small they are. The two-point Gauss rule handles those steps, and the resolution warning uses the total over the run, so neither changes.

## 4. Discontinuous loads

Confirmed. For a pulse one step long the code applies 0.75 and 0.25 of FΔt in the two steps, where the exact values are 1 and 0. My statement that the pulse was "applied exactly" was true only of the total.

The correction has three parts:

1. **Steps land on events.** A step that would cross a switching time or a corner of any load's time function is split there.
2. **One-sided values and a restart.** The step that ends at t_e uses f(t_e⁻). Displacement, velocity and material state are continuous across the event. The acceleration is then recomputed from equilibrium, a⁺ = M⁻¹ [f(t_e⁺) − f_int], and the next step starts from a⁺ and f(t_e⁺). For the pulse above this gives exactly 1 and 0.
3. **The impulse is checked in every interval.** Each step's applied impulse is compared with the exact integral over that step, and the summary reports the worst interval as well as the total.

The half-value at t_d will be removed. The tests will check the interval impulses and the velocity just after the switch-off.

## 5. Convergence of the preparation

I agree that independence is not convergence. I ran 10, 500, 1,000 and 2,000 steps per phase, for a 0.05 s ramp and a 0.02 s hold.

**Viscous cube (the review's case), 0.2 MPa:**

| Quantity | 10 | 500 | 1,000 | 2,000 | Ratio of changes |
|---|---|---|---|---|---|
| Release displacement (mm) | 0.557277 | 0.550020 | 0.549944 | 0.549906 | 2.00 |
| Largest von Mises stress (kPa) | 102.174 | 100.903 | 100.890 | 100.883 | 2.00 |
| Stored energy (J) | 38.6984 | 38.1277 | 38.1218 | 38.1189 | 2.00 |
| Lattice loss (J) | 38.1386 | 37.7179 | 37.7144 | 37.7127 | 2.01 |
| Φc | 1.73900e-7 | 1.76992e-7 | 1.77032e-7 | 1.77052e-7 | 1.99 |

Φk is zero in this case. The last column is the change from 500 to 1,000 steps over the change from 1,000 to 2,000. A value of 2 is first-order convergence, as expected from the backward rate. Against the extrapolated limits, the error is 1.1 to 1.8 % at 10 steps, at most 0.05 % at 500 and about 0.01 % at 2,000.

**Manuscript Table 3 steel, 200 MPa (above the microscopic yield stress, no viscosity):**

| Quantity | 10 | 500 | 1,000 | 2,000 |
|---|---|---|---|---|
| Release displacement (mm) | 0.961731 | 0.961731 | 0.961731 | 0.961731 |
| Largest von Mises stress (MPa) | 210.697 | 210.697 | 210.697 | 210.697 |
| Stored energy (kJ) | 95.2282 | 95.2282 | 95.2282 | 95.2282 |
| Relaxation loss (J) | 44.7822 | 44.7793 | 44.7793 | 44.7793 |
| Pinning loss (J) | 0.220002 | 0.220032 | 0.220032 | 0.220032 |
| Microplastic loss (J) | 852.631 | 852.631 | 852.631 | 852.631 |
| Stiffness-release energy (J) | 0.193714 | 0.195225 | 0.195226 | 0.195226 |
| Φc | 4.50940e-6 | 4.50938e-6 | 4.50938e-6 | 4.50938e-6 |
| Φk | 4.33434e-6 | 4.33434e-6 | 4.33434e-6 | 4.33434e-6 |

From 1,000 to 2,000 steps every quantity changes by less than 1e-6 of itself. At 10 steps the largest error is 0.8 %, in the release energy.

The default of 10 steps is therefore too coarse for a viscous specimen. I will have the program repeat the preparation with twice the steps and report the change, so that its convergence is shown in every run. The steel study uses the present microplastic return, so I will repeat it after the merge.

## 6. Manuscript version

The code already follows the revised Eq. (27). Every copy of the manuscript I have been given still prints g_k^{q_j}, including "JMPS_TFE_Final_Manuscript (2).pdf". I need the revised PDF, so that the code and the next review refer to the same one. Until then I can only confirm Eq. (27) as the review quotes it, not any other change in that revision.

## 7. Order of work

1. Event-aware loads with the impulse checked in every interval.
2. The Fourier rule of Section 3 and the zero-vibration test.
3. The preparation's own step-doubling check.
4. The substeps together with the manuscript's fixed-f_n return, and the ring-down benchmark.
5. One combined mechanical and thermal energy balance, and the net thermoelastic loss over stabilized cycles.
6. The final package: merged source, all tests, input files and benchmark results.

The test files were missing from the last upload and will be included with the next one (`evals/test_umt_beam_*.py`), so that the test count can be verified independently.

I agree with the final assessment. This is a research prototype, and it should not support quantitative claims in the manuscript until items 1 to 6 are complete and independently reviewed. The momentum formulation and the finite-element solver stay as they are.
