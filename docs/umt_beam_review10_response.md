# Response to the ninth review (18 December 2026)

**Code:** `umt_beam.py` version 6.4, SHA-256 `d02baf4a1b0d7d1fa7c6e273830272e93271c11af2172eb73a7f6dfd605d0085`, commit `148dfd9` of github.com/aryanmudgal-tech/umt-research.
**Compared with:** `Paper175-New.pdf` (the JMPS manuscript of 17 December 2026, SHA-256 `811f5210ffff522d80b9f083bbec45c287148a0e70128ed2d7f67b4ac26ab8d3`) and the FE specification of 4 December.
**Tests:** `python -m pytest evals/test_umt_beam_*.py`: 134 tests. 132 pass, and 2 are strict expected failures that show where an approximation breaks (Section 5). The log is `test_output.txt`, run from the unpacked package. The 127 tests of version 6.3 are all kept.
**Numbers:** `benchmarks/umt_beam/results_review10.txt` (new, computed with this exact file) and the raw runs in `benchmarks/umt_beam/runs/`. The tables of version 6.3 (`results_attached.txt`) carry its SHA-256. The 6.4 changes leave the spring-layer results unchanged: the 32 × 16 run at 1280 steps gives 15.588 mJ total and 14.938 mJ microplastic, as in 6.3.

The constitutive law, the weak form and the solver are unchanged. Version 6.4 adds three things:

1. an attachment layer meshed in linear elastic, lossless elements of its own, held at its base, to check the springs;
2. an acceptance check that no source admits a negative heat in any accepted update, at any point;
3. tests of a sharp Φk at a loaded face and at traced points, with two strict expected failures.

The new studies are 42 runs of the vibrating beam and 27 static ones. The refinement goes up to the 32 × 16 mesh at 1280 steps, at six levels, with both supports.

| Requested | Result | Section |
|---|---|---|
| 1. Compliant attachment against an explicitly meshed layer, static and cyclic | Done: for the 20 mm layer they agree to 0.8 % in static deflection and 0.9 % in the cyclic loss at the finest level; for a 40 mm layer they differ by 3.8 % and 6 % | 1 |
| 2. Joint mesh and time convergence, fixed points apart from maxima | Done at six levels with both supports. The loss changes by under 0.3 % at the last level, the fixed points in the active zone by at most 1.15 %. No steady order of convergence shows yet, and the maxima are still 1-5 % below their estimated limits | 2 |
| 3. Microyield study with onset and persistence | Done: 50 to 240 MPa, with 200 and 220 MPa up to 32 × 16. The flow starts where the corner's peak stress passes σ_y^μ. 220 MPa is not converged | 3 |
| 4. Bookkeeping | Done: four checks, met in all 42 runs of the vibrating beam | 4 |
| 5. Boundary and observation-point tests, with a failing test | Done: 5 new tests and 2 strict xfails | 5 |
| 6. Traceability to the current manuscript, Figs. 13-15 | Done: `docs/umt_beam_traceability.md`, Part C | 6 |
| Weak form, momentum and impulse relations, absent fields | Stated | 7 |
| Verified, conditional and unverified claims | Listed | 8 |

## 1. The attachment against an explicitly meshed layer

**The meshed layer.** A support `{"type": "layer", "meshed": n}` adds n elements over the layer's thickness, beyond the end of the beam, with the beam's own section mesh, and holds their far face (the rigid base). The layer's elements are linear elastic, with the layer's E and ν, and lossless: their points carry no state indices, no entropy and no heat (`MeshedLayer`). Every stress, volume, state-index mean, validity check and mechanism report is over the specimen only. The layer's own largest stress is reported apart, because the rigid base's edge makes it singular. The geometry, stiffness and loading are matched: the same 20 mm of the same steel (E = 200 GPa, ν = 0.3), the same beam and load.

**Static, elastic (Tables B1, B2).** The steel's sources are switched off, and 4 kN/m is ramped on in one static step. On the 16 × 8 mesh, with the 20 mm layer meshed in 4 elements (differences relative to the meshed layer):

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

In the static tip deflection, the springs' error grows with the layer's thickness. At 10 mm the tip deflections agree to 0.04 %, and the meshed layer turns 3.1 % less: held by the rigid base, it cannot contract sideways, and its normal stiffness exceeds E/t. At 40 mm the meshed layer bends as a short beam, which the springs cannot represent, and the tip deflections differ by 3.8 % and the turns by 7.4 %. The 20 mm layer of the benchmark sits between the two. On the 32 × 16 mesh the differences in tip deflection are the same: 0.04, 0.82 and 3.8 % for 10, 20 and 40 mm.

**The cycle (Tables B3, B4).** The benchmark itself, released from 4 kN/m, 12 ms, at the six levels of Section 2. The layer is meshed in elements of about the beam's own element length: 1, 1, 1, 2, 3 and 4 through its 20 mm for n = 4 to 32. At 32 × 16 and 1280 steps:

| | Springs | Meshed | Difference |
|---|---|---|---|
| ΔW_total | 15.588 mJ | 15.724 mJ | 0.87 % |
| ΔW_μ | 14.938 mJ | 15.075 mJ | 0.92 % |
| Frequency | 93.82 Hz | 93.89 Hz | 0.08 % |
| Largest von Mises stress in the specimen | 228.6 MPa (0.914 of yield) | 233.3 MPa (0.933) | 2.1 % |
| Largest Φk; largest microplastic strain | 2.617e-5; 4.559e-5 | 2.758e-5; 4.794e-5 | 5.4 %; 5.2 % |
| Δ∫ρ0 s_phys dV over the record | 5.231e-5 J/K | 5.276e-5 J/K | 0.87 % |
| Δ∫ρ0 s_c dV; Δ∫ρ0 s_k dV | 5.230e-5; 5.013e-5 J/K | 5.275e-5; 5.059e-5 J/K | 0.87 %; 0.92 % |
| Microplastically active volume | 4.19 % | 4.22 % | 0.6 % |

The difference in ΔW_total, meshed against springs, is 18, 2.3, 0.54, 1.6, 1.3 and 0.87 % at n = 4, 8, 12, 16, 24 and 32. From n = 16 on it falls at every level. At n = 12 the layer is one element, 20 mm through its thickness against 33 mm along the beam, so I give that value little weight.

**Distributions at 32 × 16.** Φk along the top surface (y = 9.9 mm, z = 0). Φc is within about 1 % of Φk at each point, since the microplastic heat drives both:

| x | 1 mm | 5 mm | 10 mm | 20 mm | 40 mm | 80 mm | 160 mm |
|---|---|---|---|---|---|---|---|
| Springs | 2.654e-5 | 2.614e-5 | 2.510e-5 | 2.101e-5 | 1.330e-5 | 1.14e-6 | 0 |
| Meshed | 2.808e-5 | 2.664e-5 | 2.477e-5 | 2.074e-5 | 1.330e-5 | 1.11e-6 | 0 |
| Difference | 5.8 % | 1.9 % | 1.3 % | 1.3 % | 0.1 % | 3.4 % | |

At the corner of the attached face (x = 1 mm, y = z = 9.9 mm) Φk is 2.56e-5 with springs and 2.79e-5 with the meshed layer (8.8 %). Through the depth at x = 20 mm it is 2.10e-5 and 2.07e-5 at the surface, 5.83e-6 and 5.59e-6 at y = 8 mm (4.0 %), and 0 from y = 6 mm inwards with both. The equivalent stress on the top surface differs by 2.2 % at 1 mm, 0.9 % at 5 mm and under 0.2 % from 10 to 40 mm. The full Gauss-point fields of the finest runs (microplastic strain, Φc, Φk, the largest von Mises stress, s_phys and the heat per unit volume) are in `histories/springs_finest_field.csv` and `histories/meshed_finest_field.csv`, and `figures/review10_maps.png` maps them by the attachment.

**The attachment's thickness (Table B8).** The review notes that version 6.3's loss changed by about 7 % when the layer's thickness was doubled. To tell the support's own effect from the error of the springs, I ran the cycle with layers of 10, 20 and 40 mm, with both supports, at 16 × 8 and 640 steps:

| | Springs 10 mm | Meshed 10 mm | Springs 20 mm | Meshed 20 mm | Springs 40 mm | Meshed 40 mm |
|---|---|---|---|---|---|---|
| ΔW_total (mJ) | 14.414 | 14.735 | 15.487 | 15.737 | 16.427 | 17.486 |
| ΔW_μ (mJ) | 13.787 | 14.106 | 14.839 | 15.091 | 15.748 | 16.800 |
| Frequency (Hz) | 98.39 | 98.56 | 93.82 | 93.92 | 85.94 | 85.57 |
| Largest von Mises stress (MPa) | 221.5 | 225.3 | 223.7 | 227.2 | 225.0 | 227.2 |
| Largest Φk (1e-6) | 23.00 | 24.31 | 24.26 | 25.36 | 25.10 | 25.89 |
| ΔW_total, meshed against springs |  | 2.2% |  | 1.6% |  | 6.4% |

The thickness changes the loss with the meshed layer too, so the effect is the support's own and mostly not an error of the springs. From 10 to 20 mm the loss rises by 7.4 % with springs and 6.8 % with the meshed layer. From 20 to 40 mm it rises by 6.1 % with springs and 11 % with the meshed layer, so there the springs understate it by almost half. These are losses over the same 12 ms, in which the beam makes 1.18 cycles on the 10 mm layer and 1.03 on the 40 mm one. A damping computed for this beam therefore belongs to its attachment as much as to its steel, and a comparison with a test needs the real fixture's compliance.

**What this shows.** For the 20 mm layer, at the finest level, replacing the meshed layer with springs changes the integrated loss by 0.9 %, and the equivalent stress on the surface 5-40 mm from the attachment by under 1 %. At the attached corner it changes the stress by 2 % and Φk and the microplastic strain by 5-9 %. That corner is where the two models of the layer differ most. So the springs are an adequate approximation for the integrated loss of this case, and a 5-9 % one for the values at the corner. For a 40 mm layer they are not adequate: the loss is 6 % low and the static tip deflection 3.8 % low, and a strict expected failure in the tests records the second.

## 2. Joint refinement: integrated outputs, fixed points and maxima

Six levels, with the mesh and the time step refined together: n elements along, n/2 through the depth and 40 n time steps over the 12 ms, for n = 4, 8, 12, 16, 24 and 32. Both supports are run at every level (Table B3). The 32 × 16 springs run repeats version 6.3's to the digit (15.5881 mJ total, 14.9378 mJ microplastic). Every run is WITHIN the law's range and passes every acceptance check, and the substeps never exceed 16. Figure `figures/review10_refinement.png` draws the table.

**Integrated loss.**

| n (n/2 deep, 40 n steps) | 4 | 8 | 12 | 16 | 24 | 32 |
|---|---|---|---|---|---|---|
| Springs, ΔW_total (mJ) | 9.248 | 13.872 | 15.308 | 15.487 | 15.546 | 15.588 |
| Springs, ΔW_μ (mJ) | 8.602 | 13.229 | 14.662 | 14.839 | 14.897 | 14.938 |
| Change of ΔW_total | | 33 % | 9.4 % | 1.2 % | 0.38 % | 0.27 % |
| Meshed, ΔW_total (mJ) | 10.898 | 14.194 | 15.390 | 15.737 | 15.749 | 15.724 |
| Meshed, ΔW_μ (mJ) | 10.242 | 13.551 | 14.746 | 15.091 | 15.101 | 15.075 |
| Change of ΔW_total | | 23 % | 7.8 % | 2.2 % | 0.08 % | −0.16 % |

From n = 16 on, both losses settle. The springs' loss still rises, by 0.38 % and then 0.27 %. The meshed layer's moves by 0.08 % and then −0.16 %, so it has stopped changing at the 0.2 % level. From n = 16 on, the microplastic loss changes by the same fractions to within 0.02 %, as it is 96 % of the total.

I fitted Q = Q0 + C h^p through each three successive levels (`order` in the script). Through 8-12-16 and 12-16-24 the springs give p = 4.8 and 4.3, with limits of 15.546 and 15.558 mJ. Both are above 2, the order of the time integration, which should dominate when mesh and time step are refined together. So these levels are not yet in the asymptotic range. Through 16-24-32 no order fits, because the change falls too slowly for these refinement ratios. The 32 × 16 value already lies 0.19 % above the earlier limit. So the remaining variation is too small and too irregular to have a clean order.

My explanation, which I have not tested separately: the microplastic loss comes from Gauss points that pass a threshold, so it is not a smooth function of h at the 0.1-0.3 % level. If the springs' changes keep falling as they did between the last two levels, the loss would rise by about 0.6 % more. I take that as an assumption, not a result. In short, the integrated loss meets the review's 1 % target at the last two levels with both supports. **A stable asymptotic trend, with a steady order, is not demonstrated**, so I do not quote an extrapolated limit.

**Source-resolved cycle losses and entropy at 32 × 16, 1280 steps.**

| Source | Heat, springs (mJ) | Heat, meshed (mJ) | Entropy, springs (J/K) | Drives |
|---|---|---|---|---|
| Snoek C | 0.00127 | 0.00128 | 4.25e-9 | s_c |
| Snoek N | 0.0522 | 0.0527 | 1.75e-7 | s_c |
| Cyclic relaxation | 0.3840 | 0.3877 | 1.29e-6 | s_c |
| Magnetic-wall pinning | 0.0550 | 0.0521 | 1.84e-7 | s_c |
| Dislocation breakaway | 0.1552 | 0.1517 | 5.21e-7 | s_c |
| Microplasticity | 14.938 | 15.075 | 5.013e-5 | s_c and s_k |
| Stiffness release | 0.00262 | 0.00265 | 8.78e-9 | neither |
| **Sum** | **15.588 = ΔW_total** | **15.724 = ΔW_total** | **5.231e-5 = Δ∫ρ0 s_phys dV** | |

Over the 12 ms record (springs), Δ∫ρ0 s_c dV = 5.230e-5 J/K, from every source but the release, and Δ∫ρ0 s_k dV = 5.013e-5 J/K, from microplasticity alone. For the meshed layer these are 5.276e-5, 5.275e-5 and 5.059e-5 J/K.

The ledger closes. The source heats sum to the mechanical loss to 2e-16 of it. Each entropy identity holds to 0 in every run: Δ∫ρ0 s_c dV equals the entropy of the sources that drive it, Δ∫ρ0 s_k dV the microplastic entropy alone, and Δ∫ρ0 s_phys dV all of them once. Φ = 1 − exp(−α s) holds at every point to 2e-14.

**Fixed points against maxima (Table B5).** Here is the change from 24 × 12 to 32 × 16, springs first, then the meshed layer. In brackets is the change one level before, from 16 × 8 to 24 × 12, at the active fixed points.

| Quantity | Fixed points in the active zone: top surface 1-40 mm from the attachment, P1, the corners | Edge of the zone through the depth (x = 20 mm, y = 8 mm) | Front of the zone (top, x = 80 mm) | Maximum over the body |
|---|---|---|---|---|
| Microplastic strain | 0.21-1.15 %; 0.10-1.07 % (before: 0.05-3.9 %; 0.9-3.2 %) | 2.6 %; 1.1 % | 16 %; 12 % | 2.2 %; 2.4 % |
| Φk | 0.09-1.11 %; 0.10-1.04 % (before: 0.09-3.9 %; 0.9-3.2 %) | 2.4 %; 0.96 % | 16 %; 12 % | 2.1 %; 2.4 % |
| Φc | 0.09-1.10 %; 0.10-1.03 % | 2.3 %; 0.94 % | 14 %; 11 % | 2.1 %; 2.4 % |
| Equivalent stress | ≤ 0.29 %; ≤ 0.26 % | 0.19 %; 0.06 % | 0.44 %; 0.06 % | 0.60 %; 0.83 % |

**Active zone.** At the active fixed points, the largest change fell by about three times from one level to the next. Five of the eight points with springs, and six of the eight with the meshed layer, now change by less than 1 % in the microplastic strain and Φk. The others change by at most 1.15 %. Several of these points converge by oscillating (P1, the top surface at 20 mm, the corner at 20 mm): they fall from 16 × 8 to 24 × 12 and rise again to 32 × 16. So no order can be fitted there, and I give the changes only.

**Front of the zone.** At x = 80 mm Φk is about 1e-6, twenty times smaller than at the attachment, and its value moves by 12-16 %. The edge of the zone moves between Gauss points as the mesh refines, and a fixed point on that edge is the slowest to converge.

**Maxima.** The maxima converge with an observed order of 1.2-1.7 over the three finest levels (Table B3). They sit at the surface Gauss point nearest the attached face, which is 2.8, 1.9 and 1.4 mm from it on the 16, 24 and 32 element meshes, so each level samples a different place nearer the corner. The fit through the three finest levels gives these limits. In brackets is how far the 32 × 16 value lies below its limit:

| | Springs, 32 × 16 | Springs, limit | Meshed, 32 × 16 | Meshed, limit |
|---|---|---|---|---|
| Largest von Mises stress | 228.6 MPa | 230.8 MPa (1.0 %) | 233.3 MPa | 237.9 MPa (2.0 %) |
| Largest Φk | 2.617e-5 | 2.717e-5 (3.7 %) | 2.758e-5 | 2.892e-5 (4.6 %) |
| Largest microplastic strain | 4.559e-5 | 4.745e-5 (3.9 %) | 4.794e-5 | 5.014e-5 (4.4 %) |

So the maxima are not converged to 1 %. On the fitted trend Φk and the microplastic strain are 3.7-4.6 % below their limits, and the largest stress stays below the 250 MPa macroscopic yield stress (0.92 and 0.95 of it). **The local fields meet the 1 % target at most fixed points in the active zone, and nearly meet it at the rest. They do not meet it at the front of the zone or in the maxima.** As the review says, the integrated loss is no substitute for this.

Figure `figures/review10_profiles.png` draws the microplastic strain, Φk and the stress at the fixed points at 32 × 16, for both supports. Figure `figures/review10_maps.png` maps Φk and the microplastic strain over the first 100 mm.

## 3. The microscopic yield stress

**What σ_y^μ is here.** σ_y^μ is the internal yield parameter of the reduced Kröner–Eshelby-type inclusion model (JMPS Eqs. 35-37): the stress at which the return mapping of the inclusions first admits microplastic strain. A measured onset stress is defined differently, at a prescribed residual plastic strain, and the two need not be equal. The values 50-240 MPa used here are an exploratory sensitivity interval around the benchmark's 155 MPa. None of them is claimed as the microscopic yield stress of the A36 of the specimen.

The same beam, load and springs are used throughout (Table B6). Each σ_y^μ runs at n = 4, 8 and 16, and the two threshold-adjacent values, 200 and 220 MPa, also at 24 and 32. The 12 ms record:

| σ_y^μ | n | ΔW_total (mJ) | ΔW_μ (mJ) | Last change of ΔW_μ | Active volume | First microplastic increment, finest mesh |
|---|---|---|---|---|---|---|
| 50 MPa | 4, 8, 16 | 94.24, 97.02, 97.74 | 93.58, 96.36, 97.08 | 0.74 % | 37 % | preload, at 30 % of the load |
| 100 MPa | 4, 8, 16 | 49.91, 59.61, 60.58 | 49.26, 58.96, 59.93 | 1.6 % | 15 % | preload, at 50 % |
| 150 MPa | 4, 8, 16 | 13.01, 17.34, 18.38 | 12.37, 16.69, 17.73 | 5.9 % | 4.8 % | preload, at 70 % |
| 155 MPa (the benchmark, Section 2) | 4 to 32 | ... 15.487, 15.546, 15.588 | ... 14.839, 14.897, 14.938 | 0.27 % | 4.2 % | |
| 200 MPa | 4, 8, 16, 24, 32 | 0.645, 1.143, 1.702, 1.712, 1.739 | 0, 0.502, 1.057, 1.065, 1.091 | 2.4 % | 0.77 % | preload, at 90 % |
| 220 MPa | 4, 8, 16, 24, 32 | 0.645, 0.641, 0.645, 0.661, 0.672 | 0, 0, 0, 0.0145, 0.0249 | not converged | 0.14 % | preload, at 100 % |
| 240 MPa | 4, 8, 16 | 0.645, 0.641, 0.645 | 0, 0, 0 | | 0 | none |

The other sources (relaxation and pinning) give about 0.64 mJ at every yield stress, so the rest of the total is the microplastic loss. The program integrates that separately, and it closes the ledger in every run. The largest von Mises stress in the specimen depends on the mesh, not on σ_y^μ: 176, 210, 224, 228 and 229 MPa on n = 4, 8, 16, 24 and 32. That is at most 0.92 of the macroscopic yield stress, so the local stresses stay in the law's range, and Eq. (22) holds in every run.

**Where the increment becomes nonzero.** It always starts in the preload, at the surface Gauss point nearest the attached face: 2.8, 1.9 and 1.4 mm from it on the 16, 24 and 32 element meshes. It starts at the load fraction where that point's stress first passes σ_y^μ. The preload rises in steps of 10 %, so the fraction is known to 10 %, and it agrees with σ_y^μ over the peak stress:

- at n = 16 (static peak 224.8 MPa): 50/225 = 0.22 → 30 %, 100/225 = 0.44 → 50 %, 150/225 = 0.67 → 70 %, 200/225 = 0.89 → 90 %, 220/225 = 0.98 → 100 %
- at n = 32 (static peak 229.5 MPa): 200/229 = 0.87 → 90 %, 220/229 = 0.96 → 100 %

After the release, flow resumes in the first time step; its largest first increment is 11-22 mm from the attachment.

So the onset is set by the peak stress at the attached corner. The threshold is where σ_y^μ meets that peak, which tends to about 231 MPa with the springs (Section 2). The results show three regimes:

- **200 MPa:** below the peak, the flow is established from n = 16 on, and ΔW_μ is 1.057, 1.065 and 1.091 mJ. Its change grew from 0.8 % to 2.4 % at the last level, so it is not converged to 1 %.
- **220 MPa:** just below the peak, the flow appears only as the corner is resolved. There is none in the record at n ≤ 16, then 0.015 and 0.025 mJ at 24 and 32. This is 2-4 % of the total and not converged.
- **240 MPa:** above the peak, there is no flow on any of the three meshes run (n = 4, 8, 16), and none is expected on a finer one if the peak converges to about 231 MPa. With the meshed layer the margin is thin, since its peak tends to about 238 MPa.

**Persistence over repeated cycles (Table B7, three cycles over 36 ms at three times the steps).**

| σ_y^μ, mesh | ΔW_μ, cycle 1 | Cycle 2 | Cycle 3 |
|---|---|---|---|
| 100 MPa, 8 × 4 | 58.93 mJ | 54.23 mJ | 52.90 mJ |
| 155 MPa, 16 × 8 (version 6.3) | 15.35 mJ | 13.87 mJ | 13.54 mJ |
| 200 MPa, 16 × 8 | 1.057 mJ | 0.968 mJ | 0.815 mJ |
| 220 MPa, 16 × 8 | 0 | 0.052 mJ | 0 |
| 220 MPa, 8 × 4 | 0 | 0 | 0 |

At 100, 155 and 200 MPa the microplastic loss persists in every cycle. It falls as the amplitude decays, faster the nearer σ_y^μ is to the peak stress: 8 % and 16 % between cycles at 200 MPa, against 8 % and 2.4 % at 100 MPa. At 220 MPa on 16 × 8 the flow is intermittent: it occurs in the preload, not in the first cycle, at two Gauss points by the attached corner in the second (at 16.05 ms), and not in the third. I have not looked into why it appears in the second cycle and not the first. Its loss is 0.05 mJ, 8 % of that cycle's total.

**Not accepted.** The 4 × 2 runs at 200, 220 and 240 MPa fail the program's mechanical-energy check: the imbalance is 2.5 % of their small loss. The program marks them NOT ACCEPTED, and they are shown only to complete the table. Every run at n ≥ 8 passes.

## 4. Bookkeeping

Each of the four items is checked in every one of the 42 runs of the vibrating beam in `results_review10.txt`, and holds in all of them. (The 27 static runs have no sources, so no ledger.)

| Item | How it is checked | Value in every run of version 6.4 |
|---|---|---|
| Non-negative admitted dissipation | New in 6.4. In every accepted update, at every Gauss point, traced point and face point, the heat of every source separately must be ≥ 0. The most negative one, over the largest heat of a point in a step, must be under 1e-9, or the run is not accepted (`assess`). | 0 |
| Controlled work defect | The Eq. (64) acceptance at every point, as in 6.3: the absolute substep defects within a hundredth of the update's loss, n and 2n substeps agreeing. Summed over the run and divided by the loss, it is reported | At most 0.94 % of the loss in any run (at 220-240 MPa, where the loss is smallest); 1.0e-4 in the benchmark at 32 × 16 |
| Microplastic heat in both histories, once in the physical entropy | `ledger_identities`: Δ∫ρ0 s_c dV against the entropy of all six sources, Δ∫ρ0 s_k dV against the microplastic entropy alone, Δ∫ρ0 s_phys dV against all sources once. The sum of the source heats against the mechanical loss | Heats against the loss: 3e-15 at worst. Each entropy identity: 0. Φ on its map: 3e-14 |
| Stiffness release apart from the Φk driver | The release energy (Eq. 62) enters s_phys and no history. The s_k identity above holds only if the release is not in it: a test adds it twice and the ledger fails (`test_a_source_counted_twice_fails_the_ledger`) | as above |

## 5. Boundary and observation-point tests

New tests (all in `evals/`): 5 that pass and 2 strict expected failures.

- `test_a_sharp_phi_k_by_a_loaded_face_is_bounded_on_its_map_and_its_heat_is_admitted`: Φk, driven only by the microplastic heat, is localized by the clamp in the outer fibres, with its front just before a loaded face at x = 0.05 m (an exponent m_s/R of 240 sharpens it). Through the depth at that station, Φk is above 0.1 at the surface and exactly 0 on the axis. At the face's own 36 points and at the traced points: g_k in (0, 1], g_k = exp(−α s_k) to 1e-12, no source admitting a negative heat, and the Eq. (64) defects within a hundredth of each point's heat. The run's own acceptance check passes.
- **Failing test (strict xfail)** `test_the_polynomial_through_the_gauss_points_keeps_phi_k_on_a_loaded_face_non_negative`: the same field, taken to the face by the 27-point polynomial through the Gauss points as versions before 6.3 did, gives g_k = 1.0024, a negative Φk of −0.0024, where the face's own points give Φk = 0. The test is marked to fail, and fails, so the suite shows where the approximation breaks.
- **Failing test (strict xfail)** `test_the_springs_hold_for_a_thick_layer_to_one_percent`: at 40 mm the springs miss the layer's own bending, and the tip deflection differs from the meshed layer's by 3.8 %.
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
- The ledger closes in every one of the 42 runs of the vibrating beam: the source heats sum to the mechanical loss to 3e-15, the three entropy identities hold to 0, Φ = 1 − exp(−α s) holds at every point to 3e-14, and no source admitted a negative heat in any accepted update.
- The Eq. (64) work defect is at most 0.94 % of the loss in any run, and 1.0e-4 in the benchmark at 32 × 16. The mechanical energy imbalance there is 4.3e-5 of the loss. Three 4 × 2 runs, at 200-240 MPa, fail that balance (2.5 %) and are marked NOT ACCEPTED.
- For the 20 mm attachment, the springs and the meshed layer agree to 0.8 % in static tip deflection and, at 32 × 16, to 0.9 % in the cyclic loss and 2.1 % in the largest stress. At the attached corner Φk differs by 5-9 %.
- The integrated loss changes by 0.27 % (springs) and 0.16 % (meshed layer) at the last joint refinement.
- At the eight fixed points in the active zone, the microplastic strain, Φc and Φk change by at most 1.15 % at the last refinement, and the equivalent stress by at most 0.29 %.
- Φc and Φk stay in [0, 1) and on their entropy maps at traced points and loaded faces under sharp fields. The polynomial extrapolation used before 6.3 does not (a strict xfail shows it).

**Physically conditional**: true if the law, its parameters and the attachment describe a real beam, which nothing here establishes:
- Microplasticity gives about 96 % of this beam's loss at σ_y^μ = 155 MPa, and its loss falls from 97 mJ at σ_y^μ = 50 MPa to 1.1 mJ at 200 MPa and nothing at 240 MPa.
- It persists over three cycles at 100, 155 and 200 MPa, and is intermittent at 220 MPa.
- The loss depends on the attachment: 20 to 40 mm of steel raises it by 11 % with the meshed layer.
- The microplastic zone, Φc and Φk lie in the outer fibres within about 80 mm of the attachment.
- The parameters are the illustrative values of Table 3, not a calibration of any steel.

**Not verified, and needing experiment**:
- The loss factor or decay of a real attached beam.
- Any value of σ_y^μ.
- The location and size of the microplastic zone, and the entropy and TSI distributions.
- The C40/C80 comparisons, which this study does not attempt.
- The field-level validity of the UMT momentum equation and of Φc in the transmitted impulse.

**Not verified numerically either**:
- Convergence of the maxima, which are 1-2 % (stress) and 3.7-4.6 % (Φk, microplastic strain) below their estimated limits, and of the front of the active zone, which still moves by 12-16 %.
- The asymptotic order of the integrated loss: its last changes are small, but fit no clean order.
- The microplastic loss at 220 MPa, just below the threshold. At 200 MPa its last change is 2.4 %.

## 9. Changed routines

`isotropic_stiffness`, `_where_points`, `MeshedLayer` (new); `layer_base` (new), `support_dofs`, `Problem.__init__` (the layer's points, the specimen, `gauss_material`), `build` (the layer's stations), `ask_layer` (the prompt), `convergence_studies` (a meshed layer's elements double with those along); `Run.__init__` (the layer's peak stress, the least heat, no traced point in the layer); `Run._tangent`, `Run._refine`, `Run._trial`, `Run._rounding` and the release use `gauss_material`; `Run._commit`, `Run._record`, `Run._mean`; `MaterialPoints` and `Probe.read` (each point's heat, Eq. (64) defects and least heat); `assess` (the new check); `mechanism_report`, `model_validity`, `_domain_lines` and the summary (over the specimen). With no meshed layer the specimen is the whole body, and every result of 6.3 is unchanged.

## 10. Reproducing

```bash
shasum -a 256 umt_beam.py
python -m pytest evals -q
python benchmarks/umt_beam/run_review10.py 4
```

The benchmark script reads the finished runs from `runs/<first 16 characters of the SHA-256>/` and only rebuilds `results_review10.txt`. Delete that folder to run everything again: about two hours on four cores of an 8 GB laptop, with the 32 × 16 runs taking about 35 minutes each. `plot_review10.py` redraws the three figures from the same runs. Each of the 13 test files can also be run by itself, in under two minutes, where a run has a time limit. To check the springs alone, `python umt_beam.py` asks for every input: choose "attached" supports and, for the layer, "elements of its own".

## Still open

- The maxima at the attached corner and the front of the active zone are not converged to 1 %. The next level, 64 × 32 at 2560 steps, costs at least eight times the 32 × 16 runs: about five hours or more here for each support.
- The microplastic loss at 220 MPa is not converged.
- The thermoelectric coupling is absent and is not yet in the program's printed list of absent mechanisms.
