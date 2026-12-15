# Response to the review of version 6.1 (15 December 2026)

**Code:** `umt_beam.py` version 6.2, SHA-256 `5bd57f550d7b718dea95dc9cb8acc9ea3d43063f69dd35eaa7792e6d10cc5b11`, commit `92de7bc` of github.com/aryanmudgal-tech/umt-research. Every result prints the version, this SHA-256 and the SHA-256 of both manuscripts, which are unchanged.
**Tests:** `python -m pytest evals/test_umt_beam_*.py`: 111 tests, all passing, in about three minutes. The 108 of version 6.1 are all kept, and three are new. My last response said 107, which was wrong: there were 108.
**Numbers:** `benchmarks/umt_beam/results.txt`, every table computed with this exact file.

I accept the disposition: version 6.1 is a working research code and not a verified predictor of A36 damping. I agree with all five requests, and four are done as asked. For the second, the 900 N damping, the new results locate the non-convergence. The loss beyond one section size of the clamp converges, and the loss within it does not, because it follows the clamp's singular edge. The 900 N case also passes A36's yield stress there. I did not refine it further. Instead I give a case below yield that converges to 1 % in space and time (100 N) and a case below yield with microplastic flow (600 N), whose loss does not yet converge.

| Request | Result | Section |
|---|---|---|
| 1. Interior points bounded and on their entropy map | Done: each point is a material point of its own, integrated along the strain at that point, never interpolated | 1 |
| 2. 900 N space-time convergence | Reported with every mechanism, split at one section size from the clamp. The loss beyond it changes 3.3 % at the last refinement; the loss within it carries all the change of the total. Not refined further: the case passes yield at the clamp | 2 |
| 3. Macroscopic yield, clamp, lower amplitude | Done: a macroscopic yield stress (250 MPa by default) with a warning where it is passed, and the loss by the clamp. Below yield, a 100 N case converged to 1 % and a 600 N case with microplastic flow, not converged | 3 |
| 4. Section 8.4 and Eq. (64) | Done: the local test is now enforced as Section 8.4 states it, at every point and every update | 4 |
| 5. Tests, source, inputs and outputs together | Done: 111 tests, the source, the inputs and `results.txt` in the package | |

## 1. Interior points

The review is right on both counts. The 27-point polynomial has negative weights near the faces: at ξ = 0.98 the weight of the far Gauss point in each direction is negative, so a field that jumps between Gauss points overshoots, as the review's g_k = 1.0043 shows. Interpolating s and Φ separately also breaks Φ = 1 − exp(−α s).

**What the program does now.** A point named by position is a material point of its own (`Probe`). At every step it takes the strain the displacement field gives at that point, through the element's shape functions, and the temperature there when it is solved. It then integrates the same material law as the Gauss points, with the same check of n against 2n substeps, and adds the Fourier entropy at the point. Its state is therefore its own: 0 ≤ Φc, Φk < 1, and Φ = 1 − exp(−α s) holds to rounding. Nothing is interpolated and nothing is clipped. The point feeds nothing back to the equilibrium.

**Tests.** `test_a_point_is_a_material_point_of_its_own` places a point on a Gauss point and gets that Gauss point's Φc, Φk and stress back to within the substep tolerance. `test_a_localized_field_keeps_every_point_bounded_and_on_its_entropy_map` loads a cantilever to 3200 N, so microplastic flow is concentrated at the clamp's edge. It then puts five points by the faces and edges, where the polynomial's weights are negative. At every step and every point, Φ lies in [0, 1) and matches 1 − exp(−α s).

## 2. The 900 N case

Table 12, the time step, the length and the section refined together:

| Level | 4×1×1, 160 steps | 8×2×2, 320 steps | 16×4×4, 640 steps | Last change | Ratio of changes |
|---|---|---|---|---|---|
| Vibration frequency (Hz) | 104.41 | 100.40 | 99.62 | 0.78 % | 5.2 |
| Largest displacement (mm) | 6.876 | 7.129 | 7.195 | 0.91 % | 3.9 |
| Total loss (mJ) | 76.18 | 109.78 | 124.03 | 11.5 % | 2.4 |
| of it within 2 cm of the clamp (mJ) | 11.68 | 12.58 | 29.96 | 58 % | |
| of it beyond 2 cm, "bulk loss" (mJ) | 64.50 | 97.20 | 94.07 | 3.3 % | 10.5 |
| Microplastic loss (mJ) | 74.71 | 108.14 | 122.18 | 11.5 % | 2.4 |
| Relaxation loss (mJ) | 0.703 | 0.783 | 0.807 | 3.1 % | 3.2 |
| Pinning loss (mJ) | 0.754 | 0.836 | 1.016 | 18 % | 0.45 |
| Release energy (mJ) | 0.0156 | 0.0234 | 0.0257 | 9.0 % | 3.4 |
| Mean Φc (1e-6) | 1.500 | 2.272 | 2.539 | 10.5 % | 2.9 |
| Mean Φk (1e-6) | 1.459 | 2.226 | 2.489 | 10.6 % | 2.9 |
| **Point 1**: Φc (1e-5) | 0.361 | 2.143 | 1.822 | 17.6 % | 5.5 |
| **Point 1**: Φk (1e-5) | 0.353 | 2.130 | 1.810 | 17.7 % | 5.5 |
| **Point 1**: largest von Mises stress (MPa) | 169.2 | 220.6 | 212.4 | 3.9 % | 6.2 |
| **Point 2**: Φc (1e-8) | 2.168 | 1.973 | 1.897 | 4.0 % | 2.5 |
| **Point 2**: largest von Mises stress (MPa) | 47.20 | 52.94 | 54.51 | 2.9 % | 3.7 |
| Largest von Mises stress, one Gauss point (MPa) | 196.3 | 273.2 | 326.8 | 16 % | 1.4 |
| Volume above 250 MPa | 0 | 2.5 % | 3.0 % | | |
| Work defect over the loss | 0.14 % | 0.13 % | 0.11 % | | |
| Mechanical imbalance over the loss | 0.40 % | 0.30 % | 0.25 % | | |
| Seconds | 56 | 162 | 1251 | | |

Point 1 is at (0.03, 0.007, 0.003) m, in the microplastic zone 3 cm from the clamp, and point 2 at (0.21, 0.004, 0.003) m, which stays elastic. Both are now material points of their own (Section 1).

**Where the loss fails to converge.** The split at one section size from the clamp answers this. The loss beyond 2 cm changes 51 % from level 1 to 2 and 3.3 % from level 2 to 3. The loss within 2 cm grows from 12.6 to 30.0 mJ at the last refinement, more than the whole change of the total. It follows the stress at the clamp's edge, where the largest von Mises stress at a Gauss point grows 16 % per level and does not converge. So the slow convergence of the 900 N damping that I reported last time comes from the idealized clamp, not from the body. In my last response I gave a limit of about 134 mJ for the total loss. I withdraw it: the end-zone loss has not settled, so no limit of the total can be drawn from these levels. On the finest mesh the end zone holds 24 % of the loss, and on the input file's mesh 11 %.

**Caveats.** The bulk loss's changes changed sign between the two refinements, so I would not use their ratio to extrapolate. I take the bulk loss as converged to a few percent, not better. Its edge at 2 cm also cuts through elements, so the share counted on each side of it converges only at first order in the element length. On the 100 N case that costs 1.5 % when the elements along are doubled, while the total moves 0.23 %.

**Point 1** changes 18 % at the last refinement, and its changes fall 5.5-fold per level. The interpolated values of version 6.1 changed 8 % there; the two agree at level 3 to 0.2 %. The material point takes its strain from the displacement field at the point and not from the Gauss points around it, so on the coarse meshes it differs more.

**Why I do not extend this study.** At 900 N the nominal stress at the clamp is 270 MPa, above A36's 250 MPa, and on the finest mesh the von Mises stress passes 250 MPa in 3.0 % of the volume. On the input file's mesh that region reaches 4.4 cm from the clamp. There the law is outside its domain: it describes microplasticity and anelasticity in a body below macroscopic yield. A converged number for this case would be a converged number for a body the law does not describe. A fourth level would take about two and a half hours, and its end-zone loss would again follow the clamp's edge. I put that effort into the cases of Section 3, which lie inside the domain.

## 3. Macroscopic yield, the clamp, and cases below yield

**Macroscopic yield.** The material now has a macroscopic yield stress, `macro_yield`, which the user is prompted for (250 MPa by default, A36's specified minimum). It changes no result. The summary reports the largest von Mises stress of the run against it. Where the stress passes it, the summary gives a WARNING with the share of the volume involved and how far that region reaches from a support.

**The clamp.** The summary also reports the loss within one section size of a support, where a fixed face's edge makes the elastic stress singular, and the loss beyond it ("bulk loss"). The bulk loss is a whole-body outcome, so the strict mode tests its convergence. I have not regularized the clamp: a compliant or distributed support is not in the program. The end-zone loss tells how much of the damping depends on that idealization.

**The 100 N case, far below yield.** The largest von Mises stress is 35 MPa (36 MPa on the finest mesh along), a seventh of the yield stress. Its loss is relaxation and pinning; no microplastic flow starts. It now converges in time step (Table 1, 16 × 2 × 2 elements):

| Steps in 10 ms | 320 | 640 | 1280 | 2560 |
|---|---|---|---|---|
| Total loss (µJ) | 162.63 | 165.57 | 166.89 | 166.86 |
| Change from the previous column | 3.5 % | 1.8 % | 0.79 % | 0.019 % |
| Pinning loss (µJ) | 152.53 | 155.47 | 156.79 | 156.75 |
| Relaxation loss (µJ) | 10.105 | 10.106 | 10.106 | 10.106 |
| Vibration frequency (Hz) | 99.697 | 99.744 | 99.748 | 99.746 |
| Work defect over the loss | 0.13 % | 0.11 % | 0.085 % | 0.081 % |
| Mechanical imbalance over the loss | 5.8 % | 3.1 % | 1.5 % | 0.57 % |
| Seconds | 346 | 530 | 674 | 894 |

At 2560 steps every loss changes by under 0.03 % from 1280. Both energy checks are within 1 %, the work defect at 0.08 % and the mechanical imbalance at 0.57 %.

Space at 320 steps (Tables 2a and 2b): doubling the elements along the length, 16 to 32, moves the total loss 0.23 %, the pinning loss 0.32 % and the frequency 0.23 %. Going from 2 × 2 to 4 × 4 elements across moves them 0.06 %, 0.08 % and 0.07 %. Only the relaxation loss moves more, 1.2 % along the length, with changes falling 2.4-fold; that is 0.07 % of the total.

So for the 100 N case the motion, the total loss and the pinning loss meet a 1 % tolerance in both space and time. I refined space and time separately, as the review asked; the combined study is Table 9. The input file itself, at 320 steps, is still NOT ACCEPTED in the strict mode (Table 11), as it should be: its time step is too long for the mechanical-energy check. I have not run the strict mode at 2560 steps; its three reruns at that step would take some hours.

**The 600 N case, below yield with microplastic flow** (Table 14, new input `ring_down_below_yield.json`). It is the 900 N case at two thirds of the load: 180 MPa nominal at the clamp, above the microscopic yield of 155 MPa and below A36's 250 MPa. The levels are those of Table 12.

| Level | 4×1×1, 160 steps | 8×2×2, 320 steps | 16×4×4, 640 steps | Last change | Ratio of changes |
|---|---|---|---|---|---|
| Largest von Mises stress, one Gauss point (MPa) | 132.6 | 184.2 | 219.6 | 16 % | 1.5 |
| Vibration frequency (Hz) | 104.63 | 100.71 | 99.95 | 0.76 % | 5.2 |
| Largest displacement (mm) | 4.581 | 4.740 | 4.784 | 0.91 % | 3.7 |
| Total loss (mJ) | 0.923 | 11.358 | 14.109 | 19.5 % | 3.8 |
| of it within 2 cm of the clamp (mJ) | 0.101 | 0.140 | 4.826 | | |
| of it beyond 2 cm, "bulk loss" (mJ) | 0.822 | 11.218 | 9.282 | 21 % | 5.4 |
| Microplastic loss (mJ) | 0 | 10.366 | 13.008 | 20 % | 3.9 |
| Relaxation loss (mJ) | 0.313 | 0.347 | 0.358 | 3.1 % | 3.1 |
| Pinning loss (mJ) | 0.610 | 0.643 | 0.740 | 13 % | 0.34 |
| Mean Φk (1e-7) | 0 | 1.872 | 2.392 | 22 % | 3.6 |
| **Point 1**: Φk (1e-5) | 0 | 1.313 | 1.167 | 13 % | 9.0 |
| **Point 1**: largest von Mises stress (MPa) | 154.3 | 198.7 | 194.9 | 2.0 % | 11.5 |
| **Point 2**: Φc (1e-8) | 1.597 | 1.312 | 1.229 | 6.7 % | 3.5 |
| Work defect over the loss | 0.28 % | 0.43 % | 0.41 % | | |
| Mechanical imbalance over the loss | 15 % | 1.5 % | 1.1 % | | |
| Seconds | 140 | 159 | 1268 | | |

Point 1 is at (0.03, 0.0095, 0.003) m, by the top face 3 cm from the clamp; point 2 is where it is in Table 12.

The stress stays below 250 MPa at every Gauss point of all three meshes, at most 220 MPa, and the summary gives no yield warning. Microplastic flow is confined to a thin layer by the top and bottom faces, within 5.6 cm of the clamp, where the nominal stress passes 155 MPa. The coarsest mesh does not reach 155 MPa anywhere, so no flow starts there. Ratios that involve level 1 therefore mean little.

The motion converges as in the 900 N case, with the frequency and displacement within 1 %. The loss does not converge on these levels: it changes 19.5 % at the last refinement. As at 900 N, the clamp's end zone carries the change: the loss within 2 cm grows from 0.14 to 4.8 mJ, while the loss beyond it falls 1.9 mJ. Below yield, the microplastic loss is still dominated by the clamp's edge, and the thin layer needs finer meshes than three uniform levels give. Point 1's Φk changes 13 % at the last refinement. The mechanical imbalance at level 3, 1.1 %, is just over the tolerance and falls with the time step.

I give the 600 N case as the review asked: below yield, with microplastic flow, and with its convergence as it stands, which is not yet 1 %.

## 4. Section 8.4 and Eq. (64)

The review is right, and my last response was wrong to keep the run-wide check in place of the local one. The program now does what Section 8.4 says. An update is accepted at a point only when n and 2n substeps agree, and when the absolute substep defects of Eq. (64) are within the tolerance of the update's loss. A hundredth of the largest loss any point has had in a step is added to that loss, so a point where almost nothing happens cannot demand substeps. Substeps are doubled until both hold, up to the limit, and a point left over the limit makes the run NOT ACCEPTED.

The test `test_every_accepted_update_meets_the_work_defect_of_eq_64_at_every_point` checks every accepted update at every point of a released cantilever whose pinning branches reverse inside the steps. Without the local test, the defects of that run add up to 1.6 times its loss. With it, they add up to under 1 %.

What the local test costs and changes, on the 100 N ring-down at 160 steps:

| | Without the local test (6.1) | With it (6.2) |
|---|---|---|
| Work defect over the loss, summed over the run | 5.6 % | 0.17 % |
| Total loss (J) | 1.56948e-4 | 1.57002e-4 |
| Mechanical imbalance over the loss | 9.17 % | 9.18 % |
| Run time | 54 s | 95 s |

The damping moves by 0.03 %, and the run takes 1.75 times as long. The mechanical imbalance does not move. That imbalance is the error of the trapezoid work of each step's end stresses, which the equilibrium uses: a strain reversal inside a step hides work from it whatever the substeps. The local test cannot see this error. The mechanical energy check of spec Eq. (18), against the mechanical loss, measures it, and only the time step reduces it. Both run-wide checks stay in the numerical status as audits. Neither is described as a per-increment bound.

**A sentence the authors may wish to add to Section 8.4:** "The local test bounds the material integration within a step. It does not bound the error of the work of the step's end stresses at a strain reversal inside the step, which the global energy balance against the mechanical loss measures and only a shorter time step reduces."

## 5. Preserved

All the corrections the review lists are unchanged and still tested: the relaxation time without a g_k factor, Φc and Φk kept apart, f fixed within each substep of the microplastic return, event-aware loading, the source-specific impulse comparisons, the mechanical and thermal balances, the Fourier attribution, and the forward-only structural reaction, described as a restricted kinetic closure.

## Still open

1. A converged loss for the cases with microplastic flow. Beyond the clamp's end zone the 900 N loss settles to a few percent; within it, the loss follows the clamp's singular edge, and at 600 N the thin microplastic layer needs finer or graded meshes
2. A regularized or compliant clamp, which would remove the singular edge the end-zone loss depends on.
3. Validation: independently measured microstructural parameters and measured A36 damping. Nothing here replaces that, as the review says.
