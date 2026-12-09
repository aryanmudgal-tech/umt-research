# Response to the implementation review of `umt_beam.py`

**Review:** "Computational mechanics implementation review: accuracy of the UMT beam implementation", 7 December 2026.
**Code now:** `umt_beam.py` at commit `62a0390`, github.com/aryanmudgal-tech/umt-research.
**Equation numbers** refer to the UMT FE Final Specification, as in the review.

I checked every point against the code and the specification. The review is right on each factual point. I made the changes below, one commit per point. Each fix has a regression test that reproduces the review's own failing case, in `evals/test_umt_beam_*.py`. Where possible I confirmed that the new test fails on the old code. All 65 beam tests pass, and so does the whole repository suite (1,475 tests).

## Summary

| Review point | Response | Status |
|---|---|---|
| Inertia already contains the product rule, so no extra −π₀Φ̇c force | Agree. The code was already right | No change |
| Reference load needs g_c at each loaded point | Agree | Done |
| Reference load lags one step behind the state | Agree | Done |
| Consistent tangent: include −∂f_ext/∂d | Agree it is missing; it affects only convergence speed | Not done (reason below) |
| Impulse audit of Eq. (16) incomplete | Agree | Done |
| Endpoint viscous stress | Agree. The code was already right | No change |
| A rate reversal within a step gives zero viscous heat | Agree | Done |
| Mean-rate rule exact only for β = 1/4 | Agree | Not yet done (reason below) |
| Microplastic return uses the start-of-step active fraction | Agree | Done |
| Slow Snoek relaxation loses its heat to cancellation | Agree | Done |
| Local work error across evolving active sets | Partly addressed | Admissibility checked every step; no local error estimate |
| Released specimen depends on the vibration step | Agree | Done |
| Removed preload vs persistent gravity | Agree | Done |
| No thermal field, so no thermoelastic loss | Agree | Done (spec Section 10 built) |
| Printed Φ means are element-weighted | Agree | Done |
| Energy defect shown on one scale only | Agree | Done |
| Qualification for the experiment | Agree | Stated in the output; calibration is outside the code |

The default example is unchanged by all of this: tip −1.61834 mm, reaction +10 kN, largest energy defect 0.2097 mJ at 10 steps, the same as the review's table. The only exception is the mean Φc, which is now volume-weighted.

## 1. Momentum balance and transmission of a reference load

**Product rule (Eqs. 1, 2, 15).** I agree that M d̈ already carries both product-rule terms of d(g_c π₀)/dt. I added no nodal force from −π₀Φ̇c.

**Reference load at the transmitting point (Eqs. 3, 13, 24, 25).** g_c now sits inside the face integral, f_Γ = ∫ Nᵀ g_c t̄_ref dA:
- For a face load, g_c is evaluated at each of the 3 × 3 quadrature points of every section cell. It is extrapolated tri-quadratically from the 27 Gauss values of the element behind the face, using the Lagrange weights at ζ = ±1.
- For a line load, g_c is evaluated at each Gauss point inside the body integral.

On the review's unit cube (g_c = 0.4 + 0.2x + 0.2y, 100 N/m² axial reference traction on x = 1), the face now carries **Fx = 60 N and Mz = −5/3 N m**. Before it carried 50 N and no moment. Physical loads, gravity included, still use their physical values.

**Time lag.** The reference load is now recomputed from the trial state at every Newton iteration, in both static and dynamic steps. The test is a deliberately amplified evolving state in which Φc passes 0.1 within four steps. The converged external force equals the load that the converged state transmits to 1e-9, and the support reaction balances it to 1e-7.

**Consistent tangent (−∂f_ext/∂d).** Not added. The convergence test uses the complete residual, with the trial-state load. The converged displacement is therefore the specification's whether or not the tangent carries this derivative: leaving it out only costs Newton iterations. The solver uses a modified Newton iteration with Anderson acceleration, and it converged in the amplified case above. I will add the derivative if a case fails to converge without it.

## 2. The impulse audit (Eq. 16)

Both halves of the audit are now computed after every dynamic step. The results go into `history.csv` and the summary.

- **Nodes.** Δ(M ḋ) on the free dofs is compared with the Newmark quadrature h[(1 − γ)F_n + γF_{n+1}] of F = f_ext − f_int. The difference is reported relative to the step's impulse. Support reactions balance the constrained dofs.
- **Points.** π₀,q = ρ₀ N_q ḋ / g_c,q is reconstructed at both ends of the step. Two checks follow:
  - the product identity Δ(g_c π₀) = mean(g_c) Δπ₀ − mean(π₀) ΔΦc;
  - ∫ g_c π₀ dV₀ against the nodal momentum M ḋ.

For a struck free bar with the benchmark material and Φc,0 = 0.2, the largest values over the run are:

| Check | Largest value | What sets it |
|---|---|---|
| Nodal impulse | 8.7e-9 | the Newton tolerance |
| Product identity | 1.8e-16 | rounding |
| Point vs nodal momentum | 1.4e-15 | rounding |

One caveat: the point identity is exact algebra, so it checks the bookkeeping rather than the physics. I added it because Eq. (16) asks for it.

## 3. Viscous work, physical heat and the steel histories

**Endpoint stress.** I agree with the review; no change.

**Velocity reversal.** Φc, s_c and the physical entropy now take the heat along the step's declared linear rate path, Q = 2 g_k η h (|ė₀|² + ė₀:ė₁ + |ė₁|²)/3 per mechanism for the deviatoric rate ė, which is the review's ηh(r₀² + r₀r₁ + r₁²)/3 in engineering shear. The energy balance keeps the integrator's own work, so it still closes. The difference between the two is reported separately as "viscous heat beyond the work", in the history and in the summary.

- On the review's case (r₀ = +0.001 s⁻¹, r₁ = −0.001 s⁻¹, h = 0.1 s, η = 1 GPa s), the step now gives **33.3333 J/m³ and Δs_c = 1.4245e-5 J/(kg K)**. Before it gave zero for both.
- On a struck cantilever with lattice viscosity, the difference falls as h², while the balance closes to rounding throughout:

| Steps | Heat beyond the work (share of lattice heat) | Energy defect / work |
|---|---|---|
| 20 | 3.38e-2 | 7.8e-14 |
| 40 | 8.51e-3 | 2.1e-14 |
| 80 | 2.13e-3 | 1.8e-15 |

A static step has a constant rate path, so it heats exactly as much as its own work, as before.

**Mean-rate rule and β.** Not yet changed. The work term in the balance is η times the square of the mean endpoint rate. As the review notes, that equals the integrator's viscous work (mean stress times strain increment) only when β = 1/4, which is the default. With another β and γ = 1/2, the reported difference and the balance carry an O(h²) error. That error is of the same order as average-acceleration Newmark's own energy error for β ≠ 1/4. The histories are not affected, because they use the path heat. The fix is to form the work as the mean rate times Δe/h, which is identical at β = 1/4. I can add it.

**Microplastic return.** The return is now solved at the end-of-step active fraction f(Φk,n+1), by fixed-point iteration on Φk.
- One step lands on the yield surface: the end-of-step |X| / (√(2/3) σ_y) is 1.000000. On my strong-reaction test case the old code left it at 2.15; the review's case gave 1.891.
- Admissibility is recorded at every step, and the summary prints the largest ratio of the run.
- Because each step lands on the surface, no substepping is needed for admissibility. I did not add a local work-error estimate. The step-refinement comparison and the energy balance check the dissipation globally.
- Pinning friction: I agree with the review's result; no change.

**Slow Snoek relaxation.** The step integral is rewritten without cancellation, using a series below h/τ = 0.05. At h/τ = 1e-8, a ramp from equilibrium now dissipates the analytic 2μ|v|²h³/(3τ)(1 − 3h/(4τ)) to 1e-9.

While doing this I found that the old closed form was also slightly inaccurate at ordinary h/τ. One existing hold test passed only because of that error. I corrected the test so it uses the true loaded branch state.

## 4. Free vibration, thermal scope and reported state

**Release preparation.** The preload now has its own physical clock:
- a ramp time and a hold time, both asked by the interface (defaults 1 s and 0 s), each taken in ten steps;
- the material evolves during the preload, and the run continues from the full preloaded state.

The vibration step no longer touches it. On the review's cube with the default ramp, the released specimen is 3.29178 mm and 321.822 J at both dt = 0.001 s and 0.01 s. The regression test uses a 0.05 s ramp and a 0.02 s hold, and gets identical displacement and stored energy at both steps.

**Removed preload vs persistent load.** Only the applied loads are removed at release; the beam's own weight stays on. A beam released under self-weight alone does not move (to 1e-6). The transient-from-rest route is unchanged.

**Thermal field (Eq. 27, Section 10).** I first deferred this and have now built it. It is a switch in the material table, off by default. When it is on, the program asks for:
- the specific heat at fixed strain, the conductivity and the thermal expansion;
- whether the outer surfaces are insulated or convect, with h, to surroundings at the initial temperature.

The manuscript prints no thermal values, so the defaults are textbook carbon steel: 470 J/(kg K), 50 W/(m K) and 12e-6 1/K.

What it solves:
- The nodal temperature rise u = T − T₀ is an unknown on the same 20-node mesh. The weak form of Eq. (27) is integrated in time with Crank–Nicolson.
- The heat source has two parts:
  - every mechanical loss: relaxation, pinning, microplastic, lattice, eddy and stiffness release;
  - the reversible thermoelastic source −3α g_k K₀ T₀ tr ε̇ + 3T₀ K₀ α θ Φ̇k, linearised about T₀ as the specification says.
- The structural reaction power D_χ heats nothing, because it is externally driven. This is a modelling choice and I state it as such.
- The thermal strain α(T − T₀)I of manuscript Eq. (14) is taken off the strain. Each Gauss point uses its own temperature in the Arrhenius times and in Q/T.
- The Fourier entropy k|∇T|²/T² advances Φc and the physical entropy. With no external heating, every gradient comes from the deformation, so I attribute all of it to vibration (Σ_q,vib = Σ_q).
- Within each step, the heat equation and the displacement are solved in turn until the temperature settles.
- The run records:
  - a heat balance;
  - the thermoelastic exchange ∫ 3α g_k K₀ θ Ṫ, which enters the energy balance;
  - the conduction loss;
  - the temperature range;
  - nodal temperatures in the VTK files, and a temperature plot.

Verification:

| Check | Result |
|---|---|
| Kelvin cooling: a bar pulled fast, adiabatic, at mid-length | ΔT = −αT₀σ / (ρc + 9α² g_k K₀ T₀) to 1e-5 |
| Heat balance: 1ᵀC ΔT = ∫ heat dV − ∫∫ h(T − T₀) dA dt, with convection | to 1e-11 (rounding; the field is solved for the rise so 298 K does not swamp it) |
| Energy balance with the thermoelastic exchange (lattice viscosity) | below 1e-8 of the work |
| Isothermal limit: α = 0 with an elastic material | identical displacement history to the isothermal run |
| Zener: slow sinusoidal tip load on a cantilever 40 times as long as deep, near-cubic elements | Q⁻¹ within 3% of Zener's series at ωτ = 1 and ωτ = 3 |

**Element shape matters for the thermoelastic loss.** My first Zener comparison came out 21% high, and refining across the section did not move it. The cause is element aspect. Hex20 elements much longer than the section cells carry a spurious oscillation of tr ε along the length in bending. It barely changes the stored energy, but it enters the coupling through (tr ε)². The relaxation strength in bending converges to Zener's as the elements shorten:

| Element length / section cell | 49 | 24 | 12 | 6 | 3 |
|---|---|---|---|---|---|
| Relaxation strength / Zener's Δ | 1.19 | 1.10 | 1.05 | 1.024 | 1.013 |

Pulled along its axis (uniform stress, no gradient), the same bar gives Δ to about 2% even on long elements. The summary now warns when the elements are more than 6 times longer than the section cells. The default I-beam is at about 4.7.

Two smaller effects show up in these checks:
- **The clamp.** The fully clamped root is not in uniaxial stress. It adds about 1% at L/h = 40 and about 4% at L/h = 20.
- **Ring-down.** In a dynamic ring-down on elements of aspect 6, the decay of the total energy is 1.03 times Zener at ωτ = 1. At ωτ = 0.33 it reads 1.16 times, because the second mode (about 2.5% of the released energy) loses energy about 8 times faster than the first there, by Zener's formula.

**Volume-weighted means.** The printed means of Φc and Φk are now Σ w_q Φ_q / Σ w_q, with the Jacobian-weighted quadrature volumes over the whole mesh. The review's two-element example gives 0.72; it used to give 0.40.

**Energy defect on two scales.** The summary now prints the largest imbalance both as a share of the energy in play and as a share of the energy dissipated. In the default run these are 2.58e-5 and 4.47%, matching the review.

## 5. Qualification for the intended experiment

I agree with the review. The code cannot calibrate the material; the summary says the starting values are the manuscript's illustrative benchmark (Table 3), not a fitted A36 card. The thermal defaults are textbook values, and the professor should enter his specimen's. For ring-down studies, the release is now independent of the vibration step, so spatial and temporal refinements start from identical release data. The physical and reference load conventions are unchanged: a calibrated hammer force is entered as a physical load.

## 6. A change the review did not ask for

**Newton convergence on slender, flexible models.** A 1 mm square cantilever, 0.195 m long and released from a 1 mN tip load, stopped with "Newton did not converge". This had nothing to do with the thermal work. Rounding error in the direct solve, of order eps·|K|·|d|, held the residual near 1e-9 N. That is above 1e-8 of the 1e-4 N forces, while the Newton correction had already fallen to 1e-17 m on displacements of 1e-3 m. A step now also counts as converged when its correction is below 1e-12 of the displacement. The default run is unchanged (37 Newton iterations).

## 7. Still open

1. **The −∂f_ext/∂d term in the tangent.** It affects only convergence speed (Section 1).
2. **The viscous work term for β ≠ 1/4.** It is O(h²) and not on the default path (Section 3).
3. **A local work-error estimate for nonlinear steps.** Admissibility is enforced and checked every step instead (Section 3).
4. **Calibration of the material to the test specimen,** thermal values included. This is outside the code.
