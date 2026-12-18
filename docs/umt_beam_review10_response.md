# Response to the ninth review (18 December 2026)

**Code:** `umt_beam.py` version 6.4, SHA-256 `d02baf4a1b0d7d1fa7c6e273830272e93271c11af2172eb73a7f6dfd605d0085`, commit `148dfd9` of github.com/aryanmudgal-tech/umt-research.
**Compared with:** `Paper175-New.pdf` (the JMPS manuscript of 17 December 2026, SHA-256 `811f5210ffff522d80b9f083bbec45c287148a0e70128ed2d7f67b4ac26ab8d3`) and the FE specification of 4 December.
**Tests:** `python -m pytest evals/test_umt_beam_*.py`: 134 tests. 132 pass, and 2 are strict expected failures that show where an approximation breaks (Section 5). The log is `test_output.txt`, run from the unpacked package. The 127 tests of version 6.3 are all kept.
**Numbers:** `benchmarks/umt_beam/results_review10.txt` (new, computed with this exact file) and the raw runs in `benchmarks/umt_beam/runs/`. The tables of version 6.3 (`results_attached.txt`) carry its SHA-256. The 6.4 changes leave the spring-layer results unchanged: the 16 × 8 run at 640 steps gives 15.4865 mJ total and 14.8390 mJ microplastic, the same digits as in 6.3.

The constitutive law, the weak form and the solver are unchanged. Version 6.4 adds three things:

1. an attachment layer meshed in linear elastic, lossless elements of its own, held at its base, to check the springs;
2. an acceptance check that no source admits a negative heat in any accepted update, at any point;
3. tests of a sharp Φk at a loaded face and at traced points, with two strict expected failures.

To save time I ran the new studies up to the 16 × 8 mesh at 640 steps. The 32 × 16 level at 1280 steps from version 6.3 is quoted where it helps, for the springs only.

| Requested | Result | Section |
|---|---|---|
| 1. Compliant attachment against an explicitly meshed layer, static and cyclic | Done: for the 20 mm layer they agree to 0.8 % in static deflection and 1.7 % in the cyclic loss; they part for a 40 mm layer | 1 |
| 2. Joint mesh and time convergence, fixed points apart from maxima | Done at three levels, plus 6.3's fourth for the springs. The loss converges; some local maxima do not reach 1 % | 2 |
| 3. Microyield study with onset and persistence | Done: 50, 100, 150, 200, 220, 240 MPa | 3 |
| 4. Bookkeeping | Done: four checks, all exact or within tolerance in every run | 4 |
| 5. Boundary and observation-point tests, with a failing test | Done: 5 new tests and 2 strict xfails | 5 |
| 6. Traceability to the current manuscript, Figs. 13-15 | Done: `docs/umt_beam_traceability.md`, Part C | 6 |
| Weak form, momentum and impulse relations, absent fields | Stated | 7 |
| Verified, conditional and unverified claims | Listed | 8 |

## 1. The attachment against an explicitly meshed layer

**The meshed layer.** A support `{"type": "layer", "meshed": n}` adds n elements over the layer's thickness, beyond the end of the beam, with the beam's own section mesh, and holds their far face (the rigid base). The layer's elements are linear elastic, with the layer's E and ν, and lossless: their points carry no state indices, no entropy and no heat (`MeshedLayer`). Every stress, volume, state-index mean, validity check and mechanism report is over the specimen only. The layer's own largest stress is reported apart, because the rigid base's edge makes it singular. The geometry, stiffness and loading are matched: the same 20 mm of the same steel (E = 200 GPa, ν = 0.3), the same beam and load.

**Static, elastic (Tables B1, B2).** The steel's sources are switched off, and 4 kN/m is ramped on in one static step. On the 16 × 8 mesh, with the 20 mm layer meshed in 4 elements:

| | Springs | Meshed | Difference |
|---|---|---|---|
| Tip deflection | 5.7690 mm | 5.8162 mm | 0.81 % |
| Turn of the end face | 2.4066 mrad | 2.4469 mrad | 1.6 % |
| Deflection of the end face | 0.41 µm | 24.9 µm | the layer's own bending |
| Reaction | 1600.000 N | 1600.000 N | 1e-9 |
| Largest von Mises stress in the specimen | 224.76 MPa | 228.55 MPa | 1.7 % |
| σxx on the top surface at x = 1, 5, 10, 20 mm | 235.39, 230.35, 224.84, 216.42 MPa | 234.05, 230.20, 225.45, 216.19 MPa | 0.57, 0.07, 0.27, 0.11 % |
| Stored energy, of it in the support | 1.9255 J, 0.3860 J | 1.9542 J, 0.4116 J | 1.5 %, 6.6 % |
| Energy balance, imbalance over the work | 1.6e-8 | 1.4e-8 | |

The meshed layer is converged in its own elements: with 1, 2, 4 and 8 elements through the 20 mm, the tip deflection is 5.7958, 5.8111, 5.8162 and 5.8177 mm (last change 0.026 %), and the largest specimen stress changes by 0.02 %. The layer's own largest stress, 244-246 MPa at the edge of the rigid base, does not converge, as a singular stress does not; it is outside the specimen and is not used.

The springs are an approximation whose error grows with the layer's thickness. At 10 mm the tip deflections agree to 0.04 %, and the meshed layer turns 3.1 % less: held by the rigid base, it cannot contract sideways, and its normal stiffness exceeds E/t. At 40 mm the meshed layer bends as a short beam, which the springs cannot represent, and the tip deflections differ by 3.8 % and the turns by 7.4 %. The 20 mm layer of the benchmark sits between the two.

**The cycle (Table B3, B4).** The benchmark itself, released from 4 kN/m, 12 ms, at the three levels, with the layer meshed in 1, 1 and 2 elements (about the beam's element length). At 16 × 8 and 640 steps:

| | Springs | Meshed | Difference |
|---|---|---|---|
| ΔW_total | 15.487 mJ | 15.737 mJ | 1.6 % |
| ΔW_μ | 14.839 mJ | 15.091 mJ | 1.7 % |
| Frequency | 93.82 Hz | 93.92 Hz | 0.11 % |
| Largest von Mises stress in the specimen | 223.7 MPa (0.895 of yield) | 227.2 MPa (0.909) | 1.6 % |
| Largest Φk; largest microplastic strain | 2.426e-5; 4.22e-5 | 2.536e-5; 4.40e-5 | 4.5 %; 4.4 % |
| Δ∫ρ0 s_phys dV over the record | 5.197e-5 J/K | 5.281e-5 J/K | 1.6 % |
| Δ∫ρ0 s_c dV; Δ∫ρ0 s_k dV | 5.196e-5; 4.980e-5 J/K | 5.280e-5; 5.064e-5 J/K | 1.6 %; 1.7 % |
| Microplastically active volume | 4.19 % | 4.19 % | 0 |

The difference shrinks with refinement: 18 % at 4 × 2, 2.3 % at 8 × 4 and 1.6 % at 16 × 8 in the total loss.

**Distributions.** Φk along the top surface at x = 1, 5, 10, 20, 40, 80 and 160 mm (Φc is within 1 % of Φk at each point, since the microplastic heat drives both):

| x | 1 mm | 5 mm | 10 mm | 20 mm | 40 mm | 80 mm | 160 mm |
|---|---|---|---|---|---|---|---|
| Springs | 2.61e-5 | 2.54e-5 | 2.43e-5 | 2.15e-5 | 1.35e-5 | 1.04e-6 | 0 |
| Meshed | 2.75e-5 | 2.62e-5 | 2.45e-5 | 2.11e-5 | 1.36e-5 | 7.7e-7 | 0 |
| Difference | 5.2 % | 3.2 % | 1.1 % | 1.6 % | 0.5 % | 26 % | |

Through the depth at x = 20 mm, Φk is 2.15e-5 at the top surface (y = 9.9 mm), 6.2e-6 at y = 8 mm, and 0 at y = 6 mm and below (springs). The two supports differ most at the attached corner, 1 mm from the face, and at the front of the active zone, near x = 80 mm, where the values are small and move with the mesh. Full Gauss-point maps of the microplastic strain, Φc, Φk, the largest von Mises stress, s_phys and the heat per unit volume are in `histories/springs_finest_field.csv` and `histories/meshed_finest_field.csv`.

**What this shows.** For the 20 mm layer, replacing the meshed layer with springs changes the integrated loss by 1.6-1.7 % and the stresses on the surface 1-20 mm from the attachment by under 0.6 %. It changes the local maxima at the attached corner by about 5 %. The springs are therefore an adequate approximation for the integrated loss of this case, and a 5 % approximation for the corner values. For thicker layers they are not adequate, and a strict expected failure in the tests records this.

## 2. Joint refinement: integrated outputs, fixed points and maxima

Three levels, mesh and time step together: 4 × 2 at 160 steps, 8 × 4 at 320 and 16 × 8 at 640. Version 6.3 ran a fourth, 32 × 16 at 1280, for the springs, and the 6.4 changes leave those results unchanged (the 16 × 8 numbers repeat exactly). I added the coarser level instead of a finer one: a 64 × 32 run at 2560 steps would take about eight hours on this machine.

**Integrated loss (springs).**

| Level | 4 × 2, 160 | 8 × 4, 320 | 16 × 8, 640 | 32 × 16, 1280 (6.3) |
|---|---|---|---|---|
| ΔW_total | 9.248 mJ | 13.872 mJ | 15.487 mJ | 15.588 mJ |
| ΔW_μ | 8.602 mJ | 13.229 mJ | 14.839 mJ | 14.938 mJ |
| Change | | 33 % | 10.4 % | 0.65 % |

The change falls at every level, and the ratio of successive changes is 2.9 and then 16. A steady ratio would mark the asymptotic range, and two different ratios do not. So I do not quote an extrapolated limit. What I can state is that the loss changed by 0.65 % at the last doubling, and that the trend is monotone.

**Fixed points against maxima (springs, Table B5).** The change from 8 × 4 to 16 × 8, then, where 6.3 has it, from 16 × 8 to 32 × 16:

| Quantity | Fixed points 1-40 mm from the attachment, on the surface and at the corners | Point P1 (20, 9, 3) mm | Near the front of the active zone (x = 80 mm; y = 8 mm at x = 20 mm) | Maximum over the body |
|---|---|---|---|---|
| Microplastic strain | 6-9 % | 9.1 % | 44 %; 18 % | 20 %, then 7.5 % |
| Φk | 6-10 % | 9.0 %, then 2.8 % | 44 %; 17 % | 20 %, then 7.3 % |
| Φc | 6-10 % | 8.9 % | 41 %; 17 % | 20 % |
| Equivalent stress | 2.0-2.8 % | 1.9 % | 0.5 %; 1.8 % | 6.2 %, then 2.2 % |

The ratios of successive changes at the fixed points are 3 to 5, about what a second-order method gives, which puts the remaining error of the 16 × 8 values at about 2 to 3 %. The maxima converge more slowly, because they sit at the corner of the attached face and move as the mesh refines. **The local fields are not converged to 1 %**, and I do not claim they are. The integrated loss is at 0.65 % at the last level. As the review says, that is no substitute for local convergence.

**Source-resolved cycle losses and entropy (springs, 16 × 8, 640 steps).**

| Source | Heat (mJ) | Entropy (J/K) | Drives |
|---|---|---|---|
| Snoek C | 0.00127 | 4.25e-9 | s_c |
| Snoek N | 0.0522 | 1.75e-7 | s_c |
| Cyclic relaxation | 0.3838 | 1.29e-6 | s_c |
| Magnetic-wall pinning | 0.0538 | 1.80e-7 | s_c |
| Dislocation breakaway | 0.1539 | 5.16e-7 | s_c |
| Microplasticity | 14.839 | 4.98e-5 | s_c and s_k |
| Stiffness release | 0.0026 | 8.72e-9 | neither |
| **Sum** | **15.487 = ΔW_total** | **5.197e-5 = Δ∫ρ0 s_phys dV** | |

Over the 12 ms record, Δ∫ρ0 s_c dV = 5.196e-5 J/K (every source but the release) and Δ∫ρ0 s_k dV = 4.980e-5 J/K (microplasticity alone). Closure: the sum of the source heats minus the mechanical loss is 1e-16 of the loss. Δ∫ρ0 s_c dV equals the entropy of the sources that drive it, Δ∫ρ0 s_k dV equals the microplastic entropy alone, and Δ∫ρ0 s_phys dV equals all of them once: each identity holds to 0, in every run. Φ = 1 − exp(−α s) holds at every point to 9e-15.

## 3. The microscopic yield stress

The same beam and load, σ_y^μ = 50, 100, 150, 200, 220 and 240 MPa, at 4 × 2 and 8 × 4, and 150 MPa also at 16 × 8 (Table B6). The 12 ms record:

| σ_y^μ | ΔW_total (mJ) | ΔW_μ (mJ) | Change of ΔW_total at the last level | Active volume | First microplastic increment (8 × 4) |
|---|---|---|---|---|---|
| 50 MPa | 94.24, 97.02 | 93.58, 96.36 | 2.9 % | 37 % | in the preload, at 30 % of the load, 5.6 mm from the attachment |
| 100 MPa | 49.91, 59.61 | 49.26, 58.96 | 16 % | 14 % | in the preload, at 50 % of the load |
| 150 MPa | 13.01, 17.34, 18.38 | 12.37, 16.69, 17.73 | 5.7 % | 4.8 % | in the preload, at 80 % of the load (70 % at 16 × 8, 2.8 mm from the attachment) |
| 200 MPa | 0.645, 1.143 | 0, 0.502 | not converged | 0, 0.48 % | at 8 × 4 only: at the full load, 5.6 mm from the attachment, then once more at the opposite peak (5.4 ms) |
| 220 MPa | 0.645, 0.641 | 0, 0 | | 0 | none at 4 × 2 or 8 × 4 |
| 240 MPa | 0.645, 0.641 | 0, 0 | | 0 | none |

The other sources (relaxation and pinning) give 0.64 mJ at every yield stress, so the difference between 0.64 mJ and the total is the microplastic loss, which the program integrates separately and which closes the ledger in every run. The largest von Mises stress in the specimen is 0.70, 0.84 and 0.89 of the macroscopic yield stress at the three levels, whatever σ_y^μ, so the local stresses stay in the law's range. Eq. (22) holds in every run.

**Where the increment becomes nonzero.** It always starts in the outer fibres within 6 mm of the attachment, during the preload, at the fraction of the load where the local stress first passes the microscopic yield stress. On a finer mesh it starts earlier (90 %, 80 %, 70 % of the load at 150 MPa), because the finer mesh resolves a higher peak stress (176, 210, 224 MPa at the three levels, and 229 MPa at 32 × 16). Near the threshold the mesh therefore decides whether flow occurs at all. At 200 MPa the 4 × 2 mesh shows none and the 8 × 4 mesh shows some. At 220 MPa neither does, although the 16 × 8 and 32 × 16 peaks (224 and 229 MPa) pass 220 MPa, so a finer mesh would probably show flow there. **The threshold-adjacent results are not converged**, and I would need the two finer levels at 200-220 MPa to say more.

**Persistence over repeated cycles (Table B7, 8 × 4, 960 steps over 36 ms).**

| σ_y^μ | Cycle 1 | Cycle 2 | Cycle 3 |
|---|---|---|---|
| 100 MPa, ΔW_μ | 58.93 mJ | 54.23 mJ | 52.90 mJ |
| 220 MPa, ΔW_μ | 0 | 0 | 0 |
| 220 MPa, ΔW_total | 0.632 mJ | 0.578 mJ | 0.544 mJ |

At 100 MPa the microplastic loss persists in every cycle and falls by 8 % and then 2.4 % as the amplitude decays and the inclusions harden. At 220 MPa there is none in any cycle on this mesh. Version 6.3 found the same for 155 MPa at 16 × 8: 15.35, 13.87 and 13.54 mJ.

**Not accepted.** The 4 × 2 runs at 200, 220 and 240 MPa fail the program's mechanical-energy check: the imbalance is 2.5 % of their small loss. The program marks them NOT ACCEPTED, and they are shown only to complete the table.

## 4. Bookkeeping

Each of the four items is checked in every run, and holds in every one of the 42 runs of `results_review10.txt`.

| Item | How it is checked | Value in every run of version 6.4 |
|---|---|---|
| Non-negative admitted dissipation | New in 6.4. In every accepted update, at every Gauss point, traced point and face point, the heat of every source separately must be ≥ 0. The most negative one, over the largest heat of a point in a step, must be under 1e-9, or the run is not accepted (`assess`). | 0 |
| Controlled work defect | The Eq. (64) acceptance at every point, as in 6.3: the absolute substep defects within a hundredth of the update's loss, n and 2n substeps agreeing. Summed over the run and divided by the loss, it is reported | At most 0.94 % of the loss in any run (at 220-240 MPa, where the loss is smallest); 3.2e-4 in the benchmark at 16 × 8 |
| Microplastic heat in both histories, once in the physical entropy | `ledger_identities`: Δ∫ρ0 s_c dV against the entropy of all six sources, Δ∫ρ0 s_k dV against the microplastic entropy alone, Δ∫ρ0 s_phys dV against all sources once. The sum of the source heats against the mechanical loss | Heats against the loss: 8e-16 at worst. Each entropy identity: 0. Φ on its map: 2e-14 |
| Stiffness release apart from the Φk driver | The release energy (Eq. 62) enters s_phys and no history. The s_k identity above holds only if the release is not in it: a test adds it twice and the ledger fails (`test_a_source_counted_twice_fails_the_ledger`) | as above |

## 5. Boundary and observation-point tests

New tests (all in `evals/`): 5 that pass and 2 strict expected failures.

- `test_a_sharp_phi_k_by_a_loaded_face_is_bounded_on_its_map_and_its_heat_is_admitted`: Φk, driven only by the microplastic heat, is localized by the clamp in the outer fibres, with its front just before a loaded face at x = 0.05 m (an exponent m_s/R of 240 sharpens it). Through the depth at that station, Φk is above 0.1 at the surface and exactly 0 on the axis. At the face's own 36 points and at the traced points: g_k in (0, 1], g_k = exp(−α s_k) to 1e-12, no source admitting a negative heat, and the Eq. (64) defects within a hundredth of each point's heat. The run's own acceptance check passes.
- **Failing test (strict xfail)** `test_the_polynomial_through_the_gauss_points_keeps_phi_k_on_a_loaded_face_non_negative`: the same field, taken to the face by the 27-point polynomial through the Gauss points as versions before 6.3 did, gives g_k = 1.0024, a negative Φk of −0.0024, where the face's own points give Φk = 0. The test is marked to fail, and fails, so the suite shows where the approximation breaks.
- **Failing test (strict xfail)** `test_the_springs_hold_for_a_thick_layer_to_one_percent`: at 40 mm the springs miss the layer's own bending, and the tip deflection differs from the meshed layer's by 4 %.
- `test_a_negative_heat_admitted_anywhere_fails_the_run`: the new check is 0 on a clean run and fails a run that admitted −1 J/m³ against 10 J/m³.
- `test_a_meshed_layer_is_elastic_lossless_and_held_at_its_base`, `test_the_springs_and_the_meshed_layer_agree_for_a_thin_layer`, `test_a_meshed_layer_loses_nothing_while_the_steel_by_it_does`: the meshed layer returns the whole load, is in the energy balance, loses nothing over a cycle past the microscopic yield stress while the steel by it does, and is excluded from every stress, volume and state-index report.

Sharp Φc at a loaded face, the impulse it transmits, the polynomial leaving its bounds there, and sharp Φc and Φk at traced points were tested in 6.3 and are kept (`test_umt_beam_faces.py`, `test_umt_beam_probes.py`). No result anywhere is clipped: Φc and Φk are read from each point's own s_c and s_k.


## 6. Traceability

`docs/umt_beam_traceability.md` is compared with the current manuscript (`Paper175-New.pdf`, 17 December, SHA-256 above). Part C is new: a table of where the beam study differs from the mechanism-resolved material-point analysis of Section 11.1.2 (Fig. 13), the C40/C80 comparison of Section 11.1.3 (Fig. 14) and the microyield sweep of Section 11.5 (Fig. 15). The differences are in the body, stress state, loading, frequency, time steps, support, parameters and output. In short:

- **Loading.** The manuscript uses a material point under uniaxial strain (Fig. 13), or under uniaxial stress with a mean stress of 90 or 130 MPa and an amplitude of 80 or 100 MPa (Figs. 14-15). The beam bends, released from a static load with zero mean stress.
- **Frequency.** 160-162 Hz in the manuscript; about 94 Hz for the attached beam.
- **Support.** The material point has none; the beam has an elastic attachment layer.
- **Microstructure.** The manuscript uses the AISI 1020 calibration transferred to C40/C80. The beam uses the illustrative values of Table 3.
- **Output.** The manuscript reports an SDC at one stress amplitude. The beam reports the loss of the whole body in joules.

The beam study does not reproduce the C40/C80 comparisons and is not compared with any measurement. What it shares with Section 11 is the bookkeeping of Eqs. (67)-(68). The traceability rows for Eqs. (4)-(5) of the specification and Eq. (8) of the manuscript name the new code and tests.

## 7. What is solved, and what is not tested at field level

**The FE weak form.** The program solves spec Eq. (6), virtual work over the body:
∫ σ_tot : δε dV + ∫ ρ0 ü · δu dV = ∫ t_phys · δu dA + ∫ g_c t_ref · δu dA + ∫ b · δu dV,
with hex20 elements and 27 Gauss points (Eq. 13), the consistent mass (Eq. 15), Newmark's average acceleration (Eq. 23) and modified Newton on a numerical tangent that keeps its unsymmetric part (Eqs. 24-26). The attachment adds the springs' K d, or the meshed layer's own elements, to the internal force.

**Momentum and impulse relations implemented.**
- Eqs. (1)-(2): m0 = g_c π0 = ρ0 v. The unknown is the physical velocity; π0 = ρ0 v / g_c is formed only for the audit.
- Eq. (3): the impulse a reference load transmits is ∫∫ g_c t_ref dA dt, with g_c of the loaded face's own material points.
- Eqs. (4)-(5) through Eq. (6): the momentum balance and boundary conditions in weak form.
- Eq. (12): no separate damping force is added; the loss comes only from the material's sources.
- Eq. (16): the discrete impulse identity, checked as an audit at every step.
- Eqs. (17)-(18): the work identity and the mechanical energy balance, an acceptance check.

**Not tested at field level.** These are checks of the finite element implementation and its bookkeeping: that the weak form, the g_c-weighted load and the impulse audit agree with each other, and that the ledger closes. None of them establishes that the five-dimensional UMT momentum equation, Φc in the transmitted impulse, or the predicted loss distribution are right for a real beam. That needs measured fields (a strain or temperature map, a measured decay of a known specimen on a known support), and the program has none.

**Absent fields.** The program has no micromagnetic field (magnetic-wall pinning is a reduced branch; there is no magnetization, magnetostriction or eddy-current field, and the eddy viscosity is 0 in the benchmark), no thermoelectric coupling (no electric field, no Seebeck, Peltier or Thomson effect, no electromigration) and no chemical transport (no diffusion of carbon, nitrogen, hydrogen or vacancies: the Snoek branches are local internal variables, and the structural reaction is a local progress variable with a declared driving force). The temperature field of spec Eq. (27) exists, and is off in the benchmark, which is isothermal. Every result prints the program's list of absent mechanisms (`NOT_IMPLEMENTED`), which names the vacancy reaction and transport and the electromagnetic field of Eq. (39). The thermoelectric coupling is not yet in that list; it is absent all the same.

## 8. Claims

**Numerically verified by this code**, at the stated tolerances:
- The ledger closes in every one of the 42 runs: the source heats sum to the mechanical loss to 8e-16, the three entropy identities hold to 0, Φ = 1 − exp(−α s) holds at every point to 2e-14, and no source admitted a negative heat in any accepted update.
- The Eq. (64) work defect is at most 0.94 % of the loss in any run, and 3.2e-4 in the benchmark at 16 × 8. The mechanical energy imbalance is at most 1.6e-4 of the loss at 16 × 8. The three coarsest runs at 200-240 MPa fail it (2.5 %) and are marked NOT ACCEPTED.
- For the 20 mm attachment, the springs and the meshed layer agree to 0.8 % in static tip deflection, 1.6 % in the face's turn and 1.7 % in the cyclic loss. They differ by 3.8 % in tip deflection for a 40 mm layer.
- The integrated loss changes by 0.65 % at the last joint doubling (6.3's fourth level).
- Φc and Φk stay in [0, 1) and on their entropy maps at traced points and loaded faces under sharp fields. The polynomial extrapolation used before 6.3 does not (two strict xfails).

**Physically conditional**: true if the law, its parameters and the attachment describe a real beam, which nothing here establishes:
- Microplasticity gives about 96 % of this beam's loss at σ_y^μ = 155 MPa, and on the 8 × 4 mesh its loss falls from 96 mJ to nothing as σ_y^μ rises from 50 to 220 MPa.
- It persists over repeated cycles while the stress passes σ_y^μ.
- The microplastic zone, Φc and Φk lie in the outer fibres within about 80 mm of the attachment.
- The parameters are the illustrative values of Table 3, not a calibration of any steel.

**Not verified, and needing experiment**:
- The loss factor or decay of a real attached beam.
- Any value of σ_y^μ.
- The location and size of the microplastic zone, and the entropy and TSI distributions.
- The C40/C80 comparisons, which this study does not attempt.
- The field-level validity of the UMT momentum equation and of Φc in the transmitted impulse.

**Not verified numerically either**:
- Convergence of the local fields to 1 %: 2-3 % estimated at fixed points, 7.5 % in the maxima at 32 × 16.
- The asymptotic range of the integrated loss.
- The threshold-adjacent microyield results at 200-220 MPa.

## 9. Changed routines

`isotropic_stiffness`, `_where_points`, `MeshedLayer` (new); `layer_base` (new), `support_dofs`, `Problem.__init__` (the layer's points, the specimen, `gauss_material`), `build` (the layer's stations), `ask_layer` (the prompt), `convergence_studies` (a meshed layer's elements double with those along); `Run.__init__` (the layer's peak stress, the least heat, no traced point in the layer); `Run._tangent`, `Run._refine`, `Run._trial`, `Run._rounding` and the release use `gauss_material`; `Run._commit`, `Run._record`, `Run._mean`; `MaterialPoints` and `Probe.read` (each point's heat, Eq. (64) defects and least heat); `assess` (the new check); `mechanism_report`, `model_validity`, `_domain_lines` and the summary (over the specimen). With no meshed layer the specimen is the whole body, and every result of 6.3 is unchanged.

## 10. Reproducing

```bash
shasum -a 256 umt_beam.py
python -m pytest evals -q
python benchmarks/umt_beam/run_review10.py 4
```

The benchmark script reads the finished runs from `runs/<first 16 characters of the SHA-256>/` and only rebuilds `results_review10.txt`. Delete that folder to run everything again: about 25 minutes on four cores of an 8 GB laptop, with the three 16 × 8 runs taking 23 minutes each. To check the springs alone, `python umt_beam.py` asks for every input: choose "attached" supports and, for the layer, "elements of its own".

## Still open

- The local fields near the attachment, and the maxima, are not converged to 1 %. The next level (64 × 32 at 2560 steps) is about eight hours here.
- The threshold-adjacent microyield values (200-220 MPa) need the 16 × 8 and 32 × 16 levels.
- The thermoelectric coupling is absent and is not yet in the program's printed list of absent mechanisms.
