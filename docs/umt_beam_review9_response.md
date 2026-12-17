# Response to the review of version 6.2 (17 December 2026)

**Code:** `umt_beam.py` version 6.3, SHA-256 `8b17723136636d92f18f51d00de58fb3217481bdef7b4a3234f0af662220b3ba`, commit `40fbdc5` of github.com/aryanmudgal-tech/umt-research.
**Compared with:** `Paper175-New.pdf` (the JMPS manuscript of 17 December 2026, SHA-256 `811f5210ffff522d80b9f083bbec45c287148a0e70128ed2d7f67b4ac26ab8d3`) and the FE specification of 4 December. Every result prints both.
**Tests:** `python -m pytest evals/test_umt_beam_*.py`: 127 tests, all passing. They ran in 354 s from the unpacked package, one after another, while three benchmark runs shared the machine (`test_output.txt`). The 111 tests of version 6.2 are all kept, and 16 are new: 14 in three new files and 2 among the traced-point tests.
**Numbers:** `benchmarks/umt_beam/results_attached.txt`, the new benchmark, Tables A1 to A11, computed with this exact file. The earlier Tables 1 to 14 in `results.txt` are version 6.2's and carry its SHA-256: I did not rerun them all. I reran one of them, the 900 N case at 5120 steps, with version 6.3. Of 72 numbers compared, those that are not zero agree with version 6.2 to 1e-7, except Φc and s_c at traced point 2, which move by 3e-4.

The constitutive formulation is unchanged, and the solver is not rebuilt.

The main request is met for the total loss and its microplastic part. A steel beam bonded to an elastic attachment layer is released from 240 MPa nominal stress at the attachment. Microplastic flow gives 96 % of its loss, and its largest stress is 0.91 of the macroscopic yield stress on every mesh. Refining the time step and the mesh together changes the total and the microplastic loss by 0.65 % at the last level. Each spatial direction alone changes them by under 0.1 %, and the time step alone by 0.17 % at its last doubling. The same beam on the ideal fixed face still changes by 9.2 %.

Not everything converges to 1 %, and I do not claim it. Φk at a traced point 2 cm from the attachment changes by 2.8 % at the last combined level, and the peak values at the corner of the attached face by about 7 %. The program's strict mode, which holds every outcome to 1 %, says NOT CONVERGED for the 640-step run because of the pinning loss (1.1 %) and a traced point in the elastic zone. The damping also depends on the support: doubling the layer's thickness changes it by about 7 %.

One correction to my last response: the 100 N case converged to 1 % in space and in time separately, not in their combined refinement, where its total loss still changes by about 3 % at the last level (Table 9). It is not a verified combined 1 % result.

| Requested | Result | Section |
|---|---|---|
| 1. Source, SHA-256, changed routines | Done | 9 |
| 2. Tests for the probe acceptance and a sharp g_c on a loaded face | Done | 4, 5 |
| 3. Regularized-support benchmark with separate and combined convergence | Done: 0.65 % in the total and microplastic loss at the last combined level; some local values are not converged | 1, 2 |
| 4. Mechanism-resolved loss and entropy report | Done: every run writes `mechanisms.json` and prints the ledger | 3 |
| 5. Status flags | Done: numerical status, convergence and physical validity are three separate lines | 6 |
| 6. Traceability against the named paper version | Done: `docs/umt_beam_traceability.md` | 8 |
| 7. Inputs, raw outputs, test output, instructions, expensive cases | Done | 10 |

## 1. The support and the benchmark

**The support.** The new support type, "attached" in the prompts, bonds the end face to an elastic layer of thickness t on a rigid base. Each unit area of the face is held by a normal spring E/t and two shear springs G/t. The end face can then rotate, warp and contract across the beam, so no edge is held rigid against its surroundings and the stress has no singular edge there. The layer is a physical support that can be specified: a length of the same steel between the beam and the rigid part of the fixture. It is elastic and loses nothing. Its stored energy is reported by itself, so every loss in the ledger is the specimen's. What a real joint loses by friction is outside the model, and the program says so.

**The case** (`attached_beam.json`): a steel beam 0.4 m long with a 20 × 20 mm section, bonded through 20 mm of the same steel, and released from rest under a distributed load of 4 kN/m. The nominal stress at the attachment is 240 MPa, between the microscopic yield stress of 155 MPa and the macroscopic one of 250 MPa. Both are declared values. The record is 12 ms: one whole cycle and the start of the next, ending at a time when no microplastic flow is under way.

**Why a distributed load.** A beam released from a tip force overshoots its static stress, because the higher modes fall out of step with the first. At 700 N the trial peak was 253 MPa, above macroscopic yield. Released from a uniform load, the peak is the static value at the release, so the stress stays inside the domain for the whole run.

The mesh is uniform in every run, so there is no graded mesh to verify. The section's depth and width now have separate element sizes; the width, along which a beam bent in one plane changes little, has its own table (A2c).

### Combined refinement (Table A3)

The three levels refine the time step and the mesh together. Each level halves the elements' length along the beam, their size through the depth and the time step: 8 × 4 elements and 320 steps, then 16 × 8 and 640, then 32 × 16 and 1280. All three levels have one element across the width, which Table A2c justifies.

| | 8 × 4, 320 steps | 16 × 8, 640 | 32 × 16, 1280 | Last change |
|---|---|---|---|---|
| Total loss (mJ) | 13.872 | 15.487 | 15.588 | 0.65 % |
| Microplastic loss (mJ) | 13.229 | 14.839 | 14.938 | 0.66 % |
| Cyclic relaxation (mJ) | 0.3825 | 0.3838 | 0.384 | 0.042 % |
| Magnetic pinning (mJ) | 0.05214 | 0.05377 | 0.05498 | 2.2 % |
| Dislocation pinning (mJ) | 0.1529 | 0.1539 | 0.1552 | 0.84 % |
| Frequency (Hz) | 93.771 | 93.815 | 93.816 | 0.00061 % |
| Largest displacement (mm) | 5.895 | 5.905 | 5.906 | 0.019 % |
| Largest von Mises stress (MPa) | 209.85 | 223.67 | 228.56 | 2.1 % |
| 99 % of the volume below (MPa) | 198.17 | 195.8 | 193.68 | 1.1 % |
| Largest microplastic strain (1e-5) | 3.364 | 4.219 | 4.559 | 7.5 % |
| Active volume (%) | 4.996 | 4.186 | 4.192 | 0.14 % |
| Physical entropy (1e-5 J/K) | 6.162 | 6.813 | 6.848 | 0.51 % |
| ∫ρ₀ s_c dV (1e-5 J/K) | 6.161 | 6.811 | 6.846 | 0.51 % |
| ∫ρ₀ s_k dV (1e-5 J/K) | 5.794 | 6.442 | 6.476 | 0.52 % |
| Mean Φc (1e-7) | 3.316 | 3.666 | 3.685 | 0.51 % |
| Mean Φk (1e-7) | 3.118 | 3.467 | 3.486 | 0.52 % |
| Largest Φk (1e-5) | 1.936 | 2.426 | 2.617 | 7.3 % |
| Point 1: Φc (1e-5) | 1.306 | 1.434 | 1.396 | 2.8 % |
| Point 1: Φk (1e-5) | 1.291 | 1.419 | 1.381 | 2.8 % |
| Point 1: microplastic strain (1e-5) | 2.229 | 2.453 | 2.39 | 2.7 % |
| Point 2: Φc (1e-9) | 6.492 | 6.124 | 6.482 | 5.5 % |
| Work defect over the loss (%) | 0.0781 | 0.03152 | 0.01037 | |
| Mechanical imbalance over the loss (%) | 0.0482 | 0.01326 | 0.00433 | |
| Seconds | 132 | 453 | 2734 | |

**The time step.** Table A1 refines the time step alone on 16 × 8 elements. The total loss goes 14.799, 15.357, 15.487, 15.588, 15.615 mJ from 160 to 2560 steps, changing by 3.6 %, 0.84 %, 0.65 % and 0.17 %. The 0.65 % at 1280 steps fell less than its neighbours, so I ran 2560 steps, and 640 and 1280 steps again with the substep tolerance a tenth of its default (Table A1b). The tighter tolerance changes the loss by at most 0.0017 %, so the material substeps are not the cause; at that tolerance some points reached the 64-substep limit, which the numerical status reports. At 2560 steps the change is 0.17 %. The combined level 3, 15.588 mJ, is 0.17 % from the 2560-step value, and the spatial refinements move it by under 0.1 %.

**The program's own strict mode** (Table A9) reruns the 640-step case with half the step, twice the elements along and half the size across, and holds every outcome to 1 %, the traced points included. It reports NOT CONVERGED: the pinning loss, 1.3 % of the total, changes by 1.08 % with half the step, and the Φc of traced point 2, of order 6e-9, changes by 4.9 % with twice the elements along. The total and microplastic loss, the entropies and the motion pass. The flag is correct and I leave it as it is; it holds the case to more than the claim above.

**Each direction separately (Tables A1, A2a to A2c):**

| Refinement | Total loss | Microplastic loss | ∫ρ₀ s_k dV | Φk at point 1 |
|---|---|---|---|---|
| Time step, 16 × 8 elements: 640 → 1280 steps | 0.65 % | 0.66 % | 0.51 % | 0.32 % |
| Time step: 1280 → 2560 steps | 0.17 % | 0.18 % | 0.14 % | 0.15 % |
| Elements along, 320 steps: 32 → 64 | 0.04 % | 0.04 % | 0.03 % | 0.42 % |
| Elements through the depth: 16 → 32 | 0.08 % | 0.08 % | 0.04 % | 0.02 % |
| Elements across the width: 1 → 2 | 0.10 % | 0.11 % | 0.10 % | 0.30 % |
| Combined: level 2 → level 3 | 0.65 % | 0.66 % | 0.52 % | 2.78 % |

**Microplastic share and location.** Microplastic flow gives 95.8% of the loss at level 3. It is active in 4.19% of the volume, by the top and bottom faces, from the attachment out to x = 8.6 cm. Its largest accumulated strain, 4.559e-05, lies at a Gauss point 1.4 mm from the attached face.

**Stress.** The largest von Mises stress of the run is 228.6 MPa, 0.914 of the 250 MPa macroscopic yield stress, and no mesh puts any point above yield. Half of the volume stays below 31 MPa, 90 % below 120 MPa and 99 % below 194 MPa. The peak lies at the corner of the attached face. Refining through the depth gives 217.3, 223.7, 226.9, 228.5 MPa: the increases halve with each refinement, so the peak converges, at first order, towards about 230 MPa. A clamp's edge would keep rising instead.

**What is converged and what is not.** The motion, the total and microplastic loss, the relaxation losses, the body's entropies and the mean Φc and Φk change by under 1 % at the last combined level. The pinning losses, 1.3 % of the total, change by 0.84 % (dislocations) and 2.2 % (magnetic walls). Traced point 1 lies 2 cm from the attachment, by the top face, inside the microplastic zone. Its Φc, Φk and microplastic strain change by at most 0.4 % in each direction alone, and by 2.8 % at the last combined level. Traced point 2 is at mid-span and stays elastic. Its Φc, of order 6e-9 and driven by relaxation alone, moves by up to 5.5 % between levels without a trend. The largest microplastic strain and the largest Φk at any one point still change by about 7 % at the last level: both sit at the corner whose peak stress is still rising. So the TSI histories meet a few percent at the traced points, not 1 %, and the local peaks at the corner are not converged.

## 2. The ideal fixed face

Table A4 runs the same beam with the same load, at 320 steps, on the attachment layer and on the ideal fixed face:

| Total loss (mJ) | 8 × 4 | 16 × 8 | 32 × 16 | Last change |
|---|---|---|---|---|
| Attachment layer | 13.872 | 15.357 | 15.406 | 0.32 % |
| Fixed face | 7.463 | 10.967 | 12.072 | 9.2 % |

On the fixed face the loss changes by 9.2 % at the last level, and its largest von Mises stress rises with each refinement (191, 216, 223 MPa). The layer's loss changes by 0.32 %. The fixed face is also stiffer: the beam vibrates at 103.6 Hz on it and at 93.9 Hz on the layer. On the finest mesh the two supports differ by 22 % in loss, and that gap is still changing.

**The support is part of the specimen.** Table A5 changes the layer from 10 to 20 to 40 mm of steel: the loss goes 14.25, 15.36, 16.50 mJ and the frequency 98.4, 93.9, 85.9 Hz. A softer layer lets the attached face rotate and warp further, and puts more of the volume near it above the microscopic yield stress: the active volume grows from 3.87% to 4.38%. A damping computed for a beam therefore belongs to its support as well as to its steel. A comparison with a test needs the fixture's own compliance, and the 20 mm here is a declared choice, not a measured fixture.

## 3. Losses and entropy by mechanism

Every run now keeps the heat and the entropy of each physical source by itself, at every point and every substep, with the substep's own temperature. The ledger follows Eqs. (8), (57), (67) and (68): each source once in s_phys; relaxation, pinning and microplastic heat in s_c; microplastic and reaction heat in s_k; the stiffness release in s_phys only. The check sums the sources once and compares them with the entropies the material points carry. It is part of the numerical status, and a test shows that a source counted twice fails it.

When a temperature is solved, the source powers are divided by the temperature at each substep's middle at each point, never by one temperature for the body or the step.

The ledger of the finest combined level (Table A8) sums every source once against the entropies the points carry. The difference is zero for s_phys, s_c and s_k, and Φ = 1 − exp(−(M_s/R) s) holds at every point to 2e-14. The microplastic heat drives both s_c and s_k but is counted once in s_phys, and the stiffness release drives neither history.

Table A7 follows the 16 × 8 beam over three cycles, 36 ms and 960 steps, cut at the extremes of the tip's motion:

| Cycle | 1 | 2 | 3 |
|---|---|---|---|
| From, to (ms) | 0.00, 10.86 | 10.86, 21.46 | 21.46, 32.10 |
| Energy at its start (J) | 1.9278 | 1.9124 | 1.8986 |
| **Total loss (mJ)** | **15.348** | **13.874** | **13.536** |
|   of the energy at its start | 0.796% | 0.725% | 0.713% |
| Microplastic (mJ) | 14.72 | 13.29 | 12.99 |
| Cyclic relaxation (µJ) | 382.7 | 345.3 | 313.8 |
| Snoek N (µJ) | 52.07 | 46.4 | 41.72 |
| Snoek C (µJ) | 1.149 | 1.111 | 1.107 |
| Magnetic pinning (µJ) | 49.44 | 45.66 | 44.57 |
| Dislocation pinning (µJ) | 144.5 | 140.7 | 137.5 |
| Stiffness release (µJ) | 2.571 | 2.282 | 2.327 |
| Sum of the sources against the total | 0e+00 | 3e-16 | 1e-16 |
| Δ∫ρ₀ s_phys dV (1e-5 J/K) | 5.1503 | 4.6556 | 4.5422 |
| Δ∫ρ₀ s_c dV (1e-5 J/K) | 5.1494 | 4.6548 | 4.5414 |
| Δ∫ρ₀ s_k dV (1e-5 J/K) | 4.9381 | 4.4605 | 4.3606 |
| Δ mean Φc (1e-7) | 2.7716 | 2.5054 | 2.4443 |
| Δ mean Φk (1e-7) | 2.6578 | 2.4008 | 2.3470 |
| Δ largest microplastic strain (1e-5) | 4.216 | 3.867 | 3.871 |

Microplastic flow gives 96 % of every cycle's loss, and the cycle's loss falls as the vibration decays. Δ∫ρ₀ s_c dV equals the cycle's loss over T = 298 K, apart from the stiffness release, and Δ∫ρ₀ s_k dV equals its microplastic heat over T. The sum of the sources matches the mechanical loss to rounding, but both come from the same material updates, so that agreement is bookkeeping only. The independent check is the mechanical energy balance: work against the kinetic and stored energy and the loss, within 0.05% of the loss over the three cycles.

The histories at the two traced points, every step, are in `histories/attached_three_cycles.csv`, columns `probe1_*` and `probe2_*`: axial and von Mises stress, s_phys, s_c, s_k, Φc, Φk and microplastic strain. The run's ledger is in `attached_three_cycles_mechanisms.json`, and the program's own report is in `attached_three_cycles_summary.txt`. There are no specimen losses outside the material: the layer is elastic, and nothing models a fixture or the air.

## 4. Traced points

The review is right: `Probe.advance` compared losses and entropies only, and `unresolved` never reached the acceptance.

Gauss points, traced points and the points of a loaded face now go through one function, `update_disagreement`. It compares n with 2n substeps in every mechanism's loss, the stored energy, s_phys, s_c and s_k separately, and every internal variable: the anelastic strains, the pinning strains and the microplastic strain. It also holds the absolute substep work defects of Eq. (64) against the update's loss. A point that reaches the substep limit without agreeing is counted, reported by name in the summary, and makes the numerical status NOT ACCEPTED.

Two tests cover it. `test_a_front_that_crosses_a_point_is_resolved_in_its_internal_variables` takes a flow front across a point at which the losses and entropies of n and 2n substeps agree to about 0.1 % while the internal variables differ by 3.5 %: the old comparison accepted it and the new one refines it. `test_a_point_that_stays_apart_at_the_limit_is_reported_and_not_accepted` caps the substeps and checks that the run is not accepted.

## 5. The loaded face

The extrapolation and the clipping are gone. A face that carries a reference traction now has material points of its own at its quadrature points (`FacePoints`), integrated along the strain at the face under the acceptance of Section 4. There g_c = exp(−(M_s/R) s_c) by construction, so it lies in (0, 1] with nothing clipped.

Tables A10 and A11 bend a cantilever to and fro while a small reference force passes through an inner face, as in the test. The exponent M_s/R is set far above steel's, so that g_c falls from 1 to about 0.1 across that face:

| Mesh | 4 × 2 × 2 | 8 × 4 × 4 | 16 × 8 × 8 |
|---|---|---|---|
| Impulse transmitted, the face's own points (N s) | 135.604 | 134.351 | 135.427 |
| Impulse transmitted, polynomial clipped (N s) | 136.065 | 134.399 | 135.442 |
| Their difference | 0.34% | 0.04% | 0.01% |
| Largest g_c of the polynomial | 1.03473 | 1.00000 | 1.00017 |
| g_c of the face's own points | 0.120 to 1 | 0.109 to 1 | 0.101 to 1 |

**The error and its effect.** The polynomial puts g_c above 1 by up to 3.5 %, which is a negative Φc that the clipping hid. The face's own points never leave (0, 1]. The effect on the transmitted impulse is 0.34 % on the coarsest mesh, and it falls about tenfold and then threefold with each refinement. The transmitted impulse itself still changes by 0.8 % between the two finer meshes, by either construction, so a field this sharp is not converged in the mesh to 1 %. Halving the time step on the middle mesh changes it by 0.003 %. On the coarsest mesh the face's own points are closer to the finest value, and on the middle mesh the polynomial is, by 0.04 %. The new construction is preferred because it stays within its bounds and on its entropy map, not because it is more accurate. With steel's own exponent, g_c stays within 1.2e-4 of 1 and the two constructions agree to 8e-8.

As the review says, this verifies the chosen finite element implementation and its bookkeeping: that the g_c-weighted load and the algebraic momentum audit agree with each other. It does not establish the field-level validity of the five-dimensional UMT momentum equation, and the program's text does not claim it.

## 6. Status flags

A run now ends with three separate lines:

- **Numerical status:** ACCEPTED, NOT ACCEPTED or NOT ASSESSED, from the checks on the run itself.
- **Convergence:** CONVERGED, NOT CONVERGED or NOT STUDIED, from the repeated runs with half the step and finer meshes.
- **Physical model:** WITHIN or OUTSIDE its range of validity: the largest von Mises stress against the macroscopic yield stress, the microscopic against the macroscopic yield stress, and the storage positivity of Eq. (22).

A run can be converged and outside the model, and the flags then say both.

**Global time step.** The program does not adapt it. The material takes its own substeps, and these cannot recover a strain reversal missed inside a global step. The separate check of the mechanical energy, against the mechanical loss, stays in force. The summary lists automatic choice of the global step among what is not implemented, and the strict mode repeats a run with half the step and reports the change.

## 7. Microscopic yield stress

Table A6 repeats the 320-step runs on 8 × 4 and on 16 × 8 elements with σ_y^μ = 50, 75, 100, 120 and 155 MPa, everything else unchanged. The losses are those of the first cycle, on 16 × 8 elements:

| σ_y^μ (MPa) | 50 | 75 | 100 | 120 | 155 |
|---|---|---|---|---|---|
| Total loss (mJ) | 97.47 | 84.27 | 60.40 | 41.03 | 15.35 |
| Microplastic (mJ) | 96.82 | 83.63 | 59.76 | 40.40 | 14.72 |
| Relaxation, Snoek C + N + cyclic (µJ) | 451.7 | 444.6 | 440.0 | 437.8 | 435.9 |
| Magnetic pinning (µJ) | 49.70 | 49.70 | 49.71 | 49.59 | 49.44 |
| Dislocation pinning (µJ) | 144.2 | 144.4 | 144.9 | 144.8 | 144.5 |
| Stiffness release (µJ) | 3.81 | 4.72 | 4.96 | 4.48 | 2.57 |
| Active volume (%) | 36.9 | 24.2 | 15.3 | 9.8 | 4.2 |
| Largest von Mises over macroscopic yield | 0.896 | 0.896 | 0.895 | 0.895 | 0.895 |
| Change of the total from 8 × 4 | 0.9 % | 0.5 % | 1.4 % | 1.7 % | 9.7 % |

The microplastic loss carries the whole change: lowering σ_y^μ from 155 to 50 MPa multiplies the loss by 6.4, while relaxation and pinning stay within a few percent. Every run is inside the model: the largest von Mises stress stays at 0.90 of the macroscopic yield stress, and the storage condition of Eq. (22) is 0.215 < 1 in all of them (it does not involve σ_y^μ). The mesh changes the loss by 0.5 % to 1.7 % for 50 to 120 MPa, where the flow fills a larger volume, and by 9.7 % at 155 MPa, where the flow is a thin layer at the faces. At 155 MPa the third mesh brings that change to 0.32 % (Table A4). The sweep has two meshes only, so its values for 50 to 120 MPa carry an uncertainty of about 2 %, not 1 %.

These values are declared assumptions. They are the activation threshold of the return map, which is not the microyield stress a test defines by a residual plastic strain. Nothing here was fitted to A36, C40 or C80, and nothing here validates against them.

## 8. Traceability

`docs/umt_beam_traceability.md` now names the 17 December paper and covers Eqs. (4), (8) to (10), (25) to (28), (35) to (38), (57), (61) to (64), and the paper's new Eqs. (67) and (68), each as implemented, reduced or not implemented. The program does not reproduce Section 11 or Figures 12 to 15: those are material-point calculations under uniaxial loading with AISI 1020 parameters, a 160 s hold and, for Figures 14 and 15, stress control. The source accounting of Figure 13 is the same as Section 3's. The sweep of Section 7 asks the question of Figure 15 for a bent beam, with other parameters, so its numbers cannot be set against the figure's.

## 9. Changed routines

Compared by their code with version 6.2, 198 of the 265 routines and classes are the same. `SteelPoint.update` and `integrate` changed only in what they record: the heat and entropy of each source and the microplastic strain walked. The formulas in them are unchanged.

| Part | Routines |
|---|---|
| Attachment layer | new: `layer_stiffness`, `Model.section_stiffness`, `Run._internal`, `Run._tangent_matrix`, `ask_layer`; changed: `support_dofs`, `Problem.__init__`, `Run._rounding`, `Run._record`, `ask_supports` |
| Element sizes by depth and width | new: `ask_element_size`; changed: `grid_mesh`, `rectangle`, `build_section`, `convergence_studies`, `ask_geometry` |
| One acceptance for every material point | new: `update_disagreement`, `next_substeps`, `MaterialPoints`; changed: `Probe`, `Run._refine`, `Run._trial`, `Run._commit`, `Run._jump`, `Run.static_step`, `Run.static`, `Run.dynamic`, `Run._prepare_once`; removed: `Probe.start`, `Probe.advance`, `Probe.temperature_rise`, `Probe._fourier` (now in `MaterialPoints`) |
| Loaded face | new: `FacePoints`, `Run._loads`; changed: `LoadSet.__init__`, `LoadSet.vector`, `LoadSet.at`, `Run._load`; removed: `LoadSet.face_gc` |
| Losses and entropy by source | new: `source_names`, `source_drives`, `ledger_identities`, `mechanism_report`, `cycle_ends`, `_loading_period`, `_mechanism_lines`, `_slugs`; changed: `SteelPoint.update`, `SteelPoint.integrate`, `cycle_losses`, `summary`, `write_all` |
| Status flags | new: `model_validity`; changed: `assess`, `acceptance_lines`, `_domain_lines` |
| Prompts | changed: `ask_loads`, `ask_advanced` |

## 10. Reproducing the results

```
python -m pytest evals/test_umt_beam_*.py -q                    # 127 tests, about 6 minutes
python umt_beam.py --input benchmarks/umt_beam/attached_beam.json   # the benchmark at 16 x 8 x 1, 640 steps
python benchmarks/umt_beam/run_attached.py 4                    # Tables A1 to A11
python benchmarks/umt_beam/run_benchmarks.py 4                  # Tables 1 to 14 (in the package: version 6.2's)
```

**Expensive cases.** The times are for four runs side by side on an 8 GB laptop with four performance cores. The longest runs are the third combined level (32 × 16 elements, 1280 steps, 2734 s), 32 elements through the depth (1444 s), 64 along (1352 s), the fixed face on 32 × 16 (1027 s), the layer on 32 × 16 (966 s) and the two runs at the tighter tolerance (1473 and 1790 s). The whole of `run_attached.py` took about 75 minutes, plus 30 for Table A1b and the 2560 steps. The input file alone takes under 8 minutes.

`runs/8b17723136636d92/` holds every finished run, named by the SHA-256 of `umt_beam.py`, so the script rewrites all its tables in seconds. Delete that folder to compute them again. `histories/` holds, for the finest combined level, the fixed face on 32 × 16 and the three cycles, the history of every step (CSV), the mechanism report (JSON) and the program's summary.

## Still open

1. **Local values.** The TSI at a traced point near the attachment converges to about 3 %, and the peaks at the corner of the attached face to about 7 %. The strict mode says NOT CONVERGED for the 640-step run.
2. **The support.** The damping depends on the layer, by about 7 % per doubling of its thickness. A comparison with a test needs the real fixture's compliance. Losses in a joint, in a fixture or in the air are outside the model.
3. **The yield-stress sweep** has two meshes, about 2 % apart for 50 to 120 MPa.
4. **The earlier Tables 1 to 14** are version 6.2's. The one I reran agrees to 1e-7, except at traced point 2.
5. **Validation.** Nothing here replaces independently measured microstructural parameters and measured A36 damping.
