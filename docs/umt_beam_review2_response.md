# Response to the second review of `umt_beam.py`

**Review:** "Review of the revised UMT beam solver", 10 December 2026.
**Code now:** `umt_beam.py` on `main` at commit `5869560`, github.com/aryanmudgal-tech/umt-research.
**Tests:** they live in the same repository, in `evals/test_umt_beam_*.py`. Only `umt_beam.py` was uploaded last time, which is why the reviewer could not check the test counts. Next time I will upload the test files too.

I reproduced each finding on the code before answering. The review is right on every point it raises. Two fixes are done and pushed. The material-point integration is written but not yet merged, and the remaining items are planned. Section 5 lists what is still open.

## Summary

| Review point | Response | Status |
|---|---|---|
| 1. A small correction can mask a large force residual | Agree, reproduced (8.215 %) | Fixed, `d71fdd9` |
| 2. The release preparation suppresses viscosity | Agree, reproduced the table exactly | Fixed, `5869560` |
| Reversal within a step misses relaxation, pinning and microplastic heat | Agree, reproduced | Written, not merged |
| gk changing within a step (microplastic, pinning threshold, viscosity) | Agree | Written, not merged |
| The microplastic fixed point has no rejection | Agree | Written, not merged |
| Viscous work for general Newmark parameters | Agree | Written, not merged |
| Ring-down loss depends on the time step (221 to 312 µJ) | Agree; most of it is the pinning item above | Re-run after the merge |
| Thermoelastic loss missing from `lost` | Agree | Open |
| All Fourier entropy goes to Φc | Agree | Open |
| Conduction entropy uses endpoint averaging | Agree | Open (one-line fix) |
| The impulse audit cannot detect a missed pulse | Agree | Open |
| Reference-load tangent incomplete | Agree to label it approximate | Open |
| Confirmed items (elements, mass, momentum, reference transmission, Kelvin reversal, release clock, gravity, volume mean, adiabatic cooling, convection) | No change | - |

## 1. Equilibrium: the stopping rule (fixed)

I reproduced the review's case exactly. A one-element Kelvin cube released and run for 200 steps of 1e-8 s left a residual of 11,291 N on a 137,443 N scale (8.215 %), and the step was accepted because the correction was below 1e-12 of the displacement. That rule was mine, added for a slender beam, and it was wrong.

The cause was deeper than the rule. A dynamic step solved for the total displacement, so the inertia term a0 (d − d_pred) was a difference of nearly equal numbers. At tiny steps it lost its digits, and the residual could not reach the tolerance at all. The changes:

- Each step now solves for its own increment: the Newmark corrector d − d_pred in a dynamic step. Strains are built from the increment, eps_n + B·Δd, never from the total displacement.
- The correction-size rule is gone. A step is accepted only when the force residual meets the tolerance, or when it passes a backward-error test: the residual is within 16 eps of the size of the terms it is summed from (|B|ᵀ|D||B||Δd| through the unrelaxed stiffness, |M||a|, the viscous terms and the load). That is machine precision, not an unconverged step. On the slender 1 mm beam with elements 78 times longer than their section cells, the residual sits at 0.1 to 0.2 of that bound. The old 8 % case is about 10¹⁴ times above it.
- Every step records its iterations, its residual as a share of the force scale and which test stopped it. The summary prints the largest residual and how many steps stopped at rounding.

Result: the review's cube now converges to 1.3e-15 of the force scale at every step. A new test solves the same linear Newmark equations directly for the acceleration, and the solver's velocity and acceleration match it to 1e-9.

## 2. The release preparation (fixed)

The review is right that the timed ramp and hold passed zero strain rates. I reproduced its table exactly on its one-element cube:

| Preparation | End ux (mm) | Stored (J) | Viscous heat (J) |
|---|---|---|---|
| Old route, 10 steps a phase | 1.0000 | 100.00 | 0.00 |
| With rates, 10 steps a phase | 0.5573 | 38.70 | 38.14 |
| With rates, 500 steps a phase | 0.5500 | 38.13 | 37.72 |

The changes:

- The preparation now uses the regular quasi-static rates, so viscous stress and heat develop while the specimen is loaded. The rows "with rates" above are what the code now gives.
- The release velocity is set from the experiment. The default is a specimen held still: its velocity is zero and its stress is recomputed without the viscous part. A second option lets the specimen go with the speed of the last preparation step, for a specimen released while it still creeps.
- The zero-rate preparation stays as an explicit limiting option (`"rates": False`).
- The preparation's totals (work, each loss, stored energy, heat, release speed and kinetic energy) are printed in their own section of the summary. Its history goes to `preparation.csv`. The run's own totals start at the release, and the release state is recorded.

The review's point about spatial convergence of the released state stands. The preload schedule is now fixed across meshes, but a mesh study of the released state is still needed. That is part of the qualification in Section 5.

## 3. The material point (agreed; written, not yet merged)

I reproduced the reversal finding. Over one step that starts and ends at the same strain, relaxation, pinning and microplastic friction all return zero heat, while subdividing along the true path gives the correct heat. The pinning branch "magnetic walls" gives the review's 0.07857 J/m³ at 16 and 256 intervals. The review also identifies something I got wrong in the first round. Iterating the microplastic return on the end-of-step active fraction made the end state admissible, but it did not control the path error. The manuscript's Section 8 controls it by adaptive substepping, and my code had no substeps.

I have written the manuscript's Section 8.4 scheme. It sits on the branch `material-substeps`:

- **Strain path through each step.** The strain follows a cubic Hermite curve through the end strains, with the end rates taken from the Newmark velocities. It is a straight line in a static step and a quadratic for average-acceleration Newmark. A rate that reverses inside a step therefore walks to its turning point and back, which a straight line between equal strains cannot do.
- **Substeps.** Each step is split into substeps along that path. Each substep uses the frozen-coefficient updates of Section 8.2 (gk, the relaxation times and the pinning thresholds of its start).
- **Work defect.** Each substep returns the Eq. (64) defect. It uses exact work for the elastic, relaxation and viscous parts and the trapezoid for pinning and microplasticity, so the defect is zero to rounding wherever a branch is integrated exactly. I checked this for elastic, fast and very slow relaxation, and viscous cases.
- **Acceptance.** After equilibrium converges, every point is integrated again with twice the substeps. Points whose loss, gk or internal variables disagree beyond the tolerance get more substeps, and the step is solved again.
- **The review's other material items:**
  - An unconverged microplastic fixed point forces refinement, and it is rejected with an error if it fails at the finest substep.
  - Pinning admissibility is checked with the end-of-step threshold r(gk).
  - The viscous heat follows gk through the substep.
  - The structural energy balance compares each step's endpoint work with the work along the resolved path. This is the review's request to form viscous work from the actual endpoint stresses and strain increment, and it holds for any β and γ.

It is not merged because the first full test run was far slower than before, so the refinement needs tuning first. Once it is merged I will rerun the review's reversal and gk tables and the free-vibration refinement study. The study matters most: its loss rose from 221 to 312 µJ as the step shrank, mostly from pinning at the turning points, which is exactly what the substeps are meant to capture.

## 4. Coupled field, impulse and tangent (agreed; open)

- **Thermoelastic loss and `lost`.** Correct: `lost` sums the six local mechanisms only. I will report the net mechanical loss over a stabilized cycle (cycle work, or the change of thermoelastic exchange plus conduction) without counting the same transfer twice.
- **Source attribution.** Correct: all Fourier entropy goes to Φc. Eq. (11) needs the vibration share. I will keep all of it in the physical entropy and separate the gradients left by the preparation from those of the vibration.
- **Conduction integration.** Correct: endpoint averaging of |∇T|² does not match Crank–Nicolson, and it breaks down at large λΔt. The fix is to evaluate the entropy with the midpoint field, which is what Crank–Nicolson integrates. I will also warn when the time step does not resolve the thermal time scale.
- **Combined balance.** The review confirms that the reported viscous excess accounts for the combined gap. I will print the combined energy and heat balance in the summary.
- **Impulse audit and missed pulses.** Correct: the audit checks that the integrator is consistent with its own sampled loads, not that the load history is resolved. I will record the exact impulse of each load's time function next to the impulse the integrator delivered and warn when they differ. A jump that falls on a step boundary will be sampled at the mean of its two sides. The Newmark impulse and the trapezoidal impulse will be labelled separately when γ ≠ 1/2, and residuals will be reported in absolute as well as relative terms.
- **Reference-load tangent.** The summary will state that the tangent leaves out ∂f_ref/∂d and is approximate whenever reference loads act on an evolving state. Convergence is still judged on the full residual. I agree that convergence is not guaranteed without the term, and I will add it if a case fails.

## 5. Still open, in order

1. Merge the material substeps after tuning, then rerun the review's material tables and the free-vibration refinement study.
2. The thermal items: midpoint conduction entropy, vibration share of the Fourier entropy, net thermoelastic loss and a combined balance line.
3. The applied-impulse check and the jump sampling.
4. The tangent label.
5. Qualification, unchanged from the first round: the parameters are illustrative, not fitted to an A36 specimen. Decay predictions need a mesh and time-step study and a comparison with a characterized specimen under the intended loading and supports.
