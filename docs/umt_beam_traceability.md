# Equation-to-code traceability of `umt_beam.py`

Compared with the author-edited JMPS paper of 17 December 2026 and the specification of 4 December 2026:

| Document | File | SHA-256 |
|---|---|---|
| JMPS manuscript, 17 December 2026 (60 pages) | `Paper175-New.pdf` | `811f5210ffff522d80b9f083bbec45c287148a0e70128ed2d7f67b4ac26ab8d3` |
| UMT FE Final Specification, 4 December 2026 | `UMT_FE_Final_Specification.tex` | `b869be1435ed7f38472d8a77f4a360def3172bd2c1d5f99699fbf3007a99b916` |

Versions up to 6.2 were compared with `JMPS_TFE_Eq27_Revision.tex` of 10 December 2026. In the new paper Eqs. (4), (8)-(10), (14)-(28), (35)-(38), (57) and (59)-(64) read as the program solves them, with the same numbers, so no constitutive routine changed for 6.3. It adds Eqs. (67)-(68), the entropy accounting of separate mechanisms, which 6.3 implements for a beam. Version 6.4 changes no equation either: it adds an attachment layer meshed in elements of its own, to check the springs, and a check that no source admits a negative heat in any accepted update (Eq. 8).

**Not reproduced from the new paper**: Section 11 and Figures 12-15 (uniaxial damping of AISI 1020, C40 and C80 at prescribed stress amplitude, the source contributions of Figures 13-14 and the microscopic-yield sweep of Figure 15). They are material-point calculations with their own calibrated parameters. The beam benchmarks use the illustrative values of Table 3, and a beam's loss is not a specific damping capacity at one stress. Part C below lists where the beam study differs from them.

**Status of each equation**

- **Implemented**: the program solves or evaluates the equation as printed.
- **Reduced surrogate**: the program has a simplified law in place of the resolved physics, with coefficients the user enters. The manuscript says the same of these.
- **Externally supplied**: the value is an input; the program does not compute it.
- **Not implemented**: absent. The program prints the absent mechanisms with every result.
- **Context**: a definition, a cited result or an identity that gives the program nothing to compute.

Functions are in `umt_beam.py`; tests are in `evals/test_umt_beam_*.py`. Every equation number of both documents appears once, and a test checks that every function and test named here exists. "Implemented" refers to the equations. It does not say that the parameters describe a real A36 steel.

## A. JMPS manuscript

### Sections 1-3: the UMT laws and the entropy balance

| Eq. | Content | Status | Code | Test |
|---|---|---|---|---|
| 1 | Entropy production of Lu and Hanagud | Context | | |
| 2 | Second law, (1 - Φc) F dt = m dv | Implemented for loads declared as a reference impulse; a physical load is applied as it is | `LoadSet.vector`, `LoadSet.at`, `FacePoints` | `test_reference_impulse_is_transmitted_through_gc`, `test_a_sharp_field_on_a_loaded_face_is_transmitted_by_the_faces_own_histories` |
| 3 | Third law, recoverable force of a spring | Implemented in its continuum form, Eq. 20 | `SteelPoint.update` | `test_elastic_stress_and_tangent` |
| 4 | Φa = 1 - exp(-Ms sa / R) | Implemented at every Gauss point, traced point and point of a loaded face; checked at every Gauss point at the end of a run | `SteelPoint.initial_state`, `SteelPoint.update`, `ledger_identities` | `test_a_reacting_point_without_strain_moves_phi_k_by_its_own_heat`, `test_a_localized_field_keeps_every_point_bounded_and_on_its_entropy_map` |
| 5 | Local entropy balance | Implemented, checked for the whole body | `Run._record` | `test_the_first_law_and_the_entropy_balance_close_over_oscillatory_bending` |
| 6 | Local first law with p_chem and p_em | Implemented for the whole body with p_chem = G χ̇; p_em is not implemented | `Run._record` | `test_reaction_load_flow_and_heat_close_one_ledger` |
| 7 | Dissipation inequality | Implemented: each source is nonnegative by its own law | `SteelPoint.update`, `ThermalField.conduction_entropy` | `test_a_rate_reversal_within_a_step_still_heats` |
| 8 | Σphys, all sources | Implemented for the sources the program has, each once. 𝒟eddy is the reduced viscosity of Eq. 40, and 𝒟χ the structural reaction alone. Each source's heat must be non-negative in every accepted update, at every Gauss, traced and face point, or the run is not accepted | `SteelPoint.update`, `Run._trial`, `mechanism_report`, `assess` | `test_every_source_is_counted_once_and_drives_the_histories_it_should`, `test_a_source_counted_twice_fails_the_ledger`, `test_a_negative_heat_admitted_anywhere_fails_the_run`, `test_a_sharp_phi_k_by_a_loaded_face_is_bounded_on_its_map_and_its_heat_is_admitted` |
| 9 | Σphys written out branch by branch | Implemented and reported branch by branch, but for J · E, which is not (no current field) | `SteelPoint.update`, `source_names` | `test_every_source_is_counted_once_and_drives_the_histories_it_should`, `test_a_reversing_nonproportional_path_converges_under_substeps` |
| 10 | Histories sc, sk and the rates of Φc, Φk | Implemented; I_vib is declared by the user (see Eq. 41) | `SteelPoint.update`, `Run._attribute`, `source_drives` | `test_microplastic_return_lands_on_the_yield_surface_and_drives_both_indices`, `test_every_source_is_counted_once_and_drives_the_histories_it_should` |
| 11 | Impulse P = ∫(1 - Φc) p dV | Implemented as an audit of every dynamic step | `Run._impulse_audit` | `test_impulse_audit_of_spec_eq_16` |
| 12-13 | Partial and total derivative of P | Implemented as an audit of every dynamic step | `Run._impulse_audit` | `test_impulse_audit_of_spec_eq_16` |

### Section 4: potential, accommodation, storage and release

| Eq. | Content | Status | Code | Test |
|---|---|---|---|---|
| 14 | Deviatoric and volumetric mechanical strain, K0, μ0 | Implemented | `Run._mech`, `deviator`, `SteelParameters.mu0` | `test_elastic_stress_and_tangent`, `test_a_bar_pulled_fast_cools_by_the_kelvin_amount` |
| 15 | Modulus partition, μb > 0 | Implemented | `SteelParameters.mu_b`, `SteelParameters.validate` | `test_inadmissible_parameters_are_refused` |
| 16 | Active fraction f(Φk), fixed or seeded | Implemented; the seeded form is the manuscript's hypothesis | `SteelParameters.active_fraction` | `test_seeded_activation_releases_stored_energy` |
| 17 | Accommodation b, H_acc, σμ | Reduced surrogate (Kröner-Eshelby type) | `SteelParameters.eshelby`, `SteelParameters.h_acc` | `test_microplastic_return_lands_on_the_yield_surface_and_drives_both_indices` |
| 18 | p̄ = f p | Implemented | `SteelPoint.update` | `test_microplastic_return_lands_on_the_yield_surface_and_drives_both_indices` |
| 19 | Stored energy Ψ0 | Implemented | `SteelPoint._free_energy` | `test_the_release_force_is_the_derivative_of_the_stored_energy` |
| 20 | Recoverable stress; gk on every branch, gc on none | Implemented | `SteelPoint.update` | `test_impulse_index_changes_no_stress` |
| 21 | Driving stress X_inc and its bound | Implemented | `SteelPoint.update` | `test_substeps_bring_the_microplastic_return_to_the_end_of_step_yield_surface` |
| 22 | Positivity bound | Implemented; inadmissible input is refused, and its margin is reported with the validity of a run | `SteelParameters.validate`, `model_validity` | `test_inadmissible_parameters_are_refused`, `test_convergence_and_validity_are_separate_flags` |
| 23-24 | ∂Ψ0/∂f and the release force Yk | Implemented | `SteelPoint.update` | `test_the_release_force_is_the_derivative_of_the_stored_energy` |
| 25 | Microplastic dissipation | Implemented | `SteelPoint.update` | `test_the_manuscripts_substep_table_is_reproduced` |
| 26 | Rate of Φk from Dμ + Dχ; release excluded | Implemented | `SteelPoint.update` | `test_a_reacting_point_without_strain_moves_phi_k_by_its_own_heat` |

### Section 5: the four principal families

| Eq. | Content | Status | Code | Test |
|---|---|---|---|---|
| 27 | Snoek kinetics, τj(T) with no gk | Reduced surrogate (one time per species), as printed. An input that asks for a gk exponent is refused | `SteelParameters.relaxation_times` | `test_relaxation_time_follows_arrhenius_and_not_the_stiffness`, `test_an_input_with_a_relaxation_exponent_is_refused_unless_it_is_zero` |
| 28 | Snoek dissipation | Implemented for that branch | `SteelPoint.update` | `test_relaxation_hold_dissipates_the_branch_energy` |
| 29 | Debye loss per cycle | Context (analytical); used as a test | | `test_debye_loss_per_cycle` |
| 30-31 | Line-resolved dislocation segments | Not implemented | | |
| 32 | Dislocation drag, one time | Reduced surrogate: a relaxation branch, coefficients externally supplied | `SteelPoint.update` | `test_relaxation_hold_dissipates_the_branch_energy` |
| 33-34 | Breakaway and repinning | Reduced surrogate, with the optional r = r0 gk^q | `SteelPoint._pinning` | `test_pinning_slides_at_its_threshold_and_saturates`, `test_pinning_loop_area_equals_its_loss` |
| 35-37 | Microplastic return with f_n held | Implemented | `SteelPoint.update` | `test_the_manuscripts_substep_table_is_reproduced` |
| 38 | Magnetic wall hysteresis | Reduced surrogate: a pinning branch, coefficients externally supplied | `SteelPoint._pinning` | `test_the_saturated_pinning_update_is_the_constrained_minimum` |
| 39 | Joule loss of the current field | Not implemented (no Maxwell equations) | | |
| 40 | Eddy-current viscosity | Reduced surrogate; η externally supplied | `SteelPoint.update` | `test_a_rate_reversal_within_a_step_still_heats` |
| 41 | Fourier flux and entropy production | Implemented on the solved temperature field. Its share in Φc is not computed: "unresolved" unless the user declares it vibration-generated | `ThermalField.step`, `ThermalField.conduction_entropy`, `Run._attribute` | `test_the_fourier_entropy_of_free_diffusion_converges_at_second_order`, `test_an_initial_gradient_with_vibration_on_top_stays_unresolved` |
| 42 | Zener's reduced thermoelastic loss | Context (analytical); used as a test of the resolved field | | `test_bending_loses_zeners_thermoelastic_damping` |

### Section 6: conditional mechanisms

| Eq. | Content | Status | Code | Test |
|---|---|---|---|---|
| 43 | Snoek-Köster relaxation | Reduced surrogate: a relaxation branch with τ(T). The dependence of τSK on Φk is not implemented | `SteelParameters.relaxation_times` | `test_debye_loss_per_cycle` |
| 44 | Dislocation kinks | Reduced surrogate: a relaxation branch | `SteelParameters.relaxation_times` | `test_relaxation_time_follows_arrhenius_and_not_the_stiffness` |
| 45 | Grain-boundary accommodation | Reduced surrogate: a relaxation branch | `SteelPoint.update` | `test_debye_loss_per_cycle` |
| 46 | Intercrystalline thermoelastic relaxation | Reduced surrogate: a relaxation branch. The program does not check that it is not counted twice with the solved field | `SteelPoint.update` | `test_debye_loss_per_cycle` |
| 47 | Phonon and electron viscosity | Reduced surrogate; η externally supplied | `SteelPoint.update` | `test_kelvin_shear_rates_from_the_spec_table` |
| 48-51 | Vacancy configurational and vibrational entropy, free energy, chemical potential | Not implemented: there is no vacancy concentration | | |
| 52 | Vacancy creation kinetics and reservoir power | Not implemented | | |
| 53 | Vacancy diffusion | Not implemented | | |
| 54 | Coupled heat and vacancy flux | Not implemented (nor in the manuscript's own code) | | |
| 55 | Structural reaction: affinity, kinetics, dissipation | Implemented, forward and irreversible only. G, H and L are externally supplied constants. Recovery, healing and reverse transformation are not implemented | `Reaction.step`, `Reaction.stored` | `test_the_closed_form_is_the_solution_of_the_kinetics` |
| 56 | Its closed form and heat Q_r, with χ ≤ 1 | Implemented | `Reaction.step` | `test_the_closed_form_is_the_solution_of_the_kinetics` |
| 57 | Allocation of Qo, Qμ, Qχ, Qrelease | Implemented, at T_mid of each substep. The sources are summed apart and checked once against sphys, sc and sk at the end of every run | `SteelPoint.update`, `SteelPoint.integrate`, `ledger_identities` | `test_every_source_is_counted_once_and_drives_the_histories_it_should`, `test_a_reacting_point_without_strain_moves_phi_k_by_its_own_heat`, `test_the_entropy_of_a_heating_step_uses_the_temperature_of_each_substeps_middle` |

A separate input, the prescribed reaction power Dχ (W/m³), is **externally supplied**. It has no chemical state behind it, and the results say "PRESCRIBED" whenever it is used.

### Sections 7-10

| Eq. | Content | Status | Code | Test |
|---|---|---|---|---|
| 58 | The six terms of Lee and Basaran (2022) | Context | | |
| 59 | Exact relaxation along a linear strain path | Implemented | `SteelPoint.update` | `test_very_slow_relaxation_keeps_its_heat` |
| 60 | Pinning minimisation | Implemented | `SteelPoint._pinning` | `test_the_saturated_pinning_update_is_the_constrained_minimum` |
| 61 | Exponential update of Φk | Implemented | `SteelPoint.update` | `test_a_reacting_point_without_strain_moves_phi_k_by_its_own_heat` |
| 62 | Release energy at the midpoint | Implemented | `SteelPoint.update` | `test_seeded_activation_releases_stored_energy` |
| 63 | Frozen-source substep | Implemented, at T_mid of each substep | `SteelPoint.update`, `SteelPoint.integrate` | `test_a_reacting_point_without_strain_moves_phi_k_by_its_own_heat`, `test_the_entropy_of_a_heating_step_uses_the_temperature_of_each_substeps_middle` |
| 64 | Work defect | Implemented as Section 8.4 states it: an update is accepted at a point only when its absolute substep defects are within the tolerance of the update's loss and n and 2n substeps agree. Summed over the run, the defect is also checked against the mechanical loss. Neither sees the error of the trapezoid work of a step's end stresses, which the equilibrium uses: the mechanical energy check (spec Eq. 18) measures that, and only the time step reduces it. The global step is not adapted automatically. The same acceptance holds at the Gauss points, the traced points and the points of loaded faces | `SteelPoint.integrate`, `update_disagreement`, `MaterialPoints.refine`, `assess` | `test_a_front_that_crosses_a_point_is_resolved_in_its_internal_variables`, `test_the_manuscripts_substep_table_is_reproduced`, `test_every_accepted_update_meets_the_work_defect_of_eq_64_at_every_point`, `test_a_reversal_inside_a_step_is_missed_by_the_trapezoid_work_not_by_the_loss`, `test_a_large_chemical_ledger_cannot_hide_a_mechanical_error` |
| 65-66 | Circular-rod screening and calibration | Not implemented: calibration of parameters is outside the beam solver | | |
| 67 | Q_vib from the separate mechanisms, ρ0 T Δsc = Q_vib | Implemented for a beam, integrated over the body and over each cycle | `mechanism_report` | `test_an_attached_beam_dissipates_by_microplasticity_below_its_macroscopic_yield`, `test_every_source_is_counted_once_and_drives_the_histories_it_should` |
| 68 | ρ0 T Δsphys = Q_vib + Q_release; specific damping capacity | The ledger is implemented. The capacity at one stress amplitude is not: the report gives a cycle's loss over the energy stored at its start, for the whole beam | `mechanism_report` | `test_every_source_is_counted_once_and_drives_the_histories_it_should` |

The conversions of Section 8.5 and the experiments of Sections 10 and 11 are not in the program.

**Outside the equations.** Interior points named by position are material points of their own: the law is integrated at each along the strain the displacement field gives there, so 0 ≤ Φc, Φk < 1 and Φ = 1 − exp(−α s) hold exactly (`Probe`; `test_a_point_is_a_material_point_of_its_own`, `test_a_localized_field_keeps_every_point_bounded_and_on_its_entropy_map`). The law describes a body below its macroscopic yield stress, which the user enters (250 MPa by default, A36's minimum): the summary reports where the von Mises stress passes it, and the loss within one section size of a support, where an idealized clamp's edge makes the stress singular (`_domain_lines`; `test_the_summary_says_where_the_stress_passes_the_macroscopic_yield_and_where_the_loss_lies`).

## B. UMT FE Final Specification

| Eq. | Content | Status | Code | Test |
|---|---|---|---|---|
| 1-2 | m0 = gc π0 = ρ0 v and its rate | Implemented: the unknown is the physical velocity, and π0 = ρ0 v / gc is formed for the audit | `Run._impulse_audit` | `test_impulse_audit_of_spec_eq_16` |
| 3 | Transmitted impulse of a reference channel | Implemented; on a section, with gc of the face's own material points | `LoadSet.at`, `FacePoints.gc` | `test_reference_impulse_is_transmitted_through_gc`, `test_reference_traction_carries_the_local_gc_inside_the_face_integral` |
| 4-5 | Momentum balance and boundary conditions | Implemented in the weak form, Eq. 6. The supports hold displacements at zero, or hold an end through an elastic attachment layer: its springs, or the layer meshed in elastic, lossless elements of its own held at its base; a moving support is not implemented | `support_dofs`, `layer_stiffness`, `layer_base`, `Model.section_stiffness`, `MeshedLayer` | `test_the_layer_gives_way_by_its_springs_and_carries_the_load`, `test_a_meshed_layer_is_elastic_lossless_and_held_at_its_base`, `test_the_springs_and_the_meshed_layer_agree_for_a_thin_layer`, `test_physical_loads_give_the_same_motion_whatever_phi_c` |
| 6 | Virtual work | Implemented | `Model.internal_force`, `LoadSet.vector` | `test_patch_test_reproduces_a_uniform_strain` |
| 7 | σrev = ∂Ψ/∂ε and σtot | Implemented | `SteelPoint.update` | `test_elastic_stress_and_tangent` |
| 8 | Lattice viscosity | Reduced surrogate; η externally supplied | `SteelPoint.update` | `test_kelvin_shear_rates_from_the_spec_table` |
| 9 | Relaxation branch | Reduced surrogate | `SteelPoint.update` | `test_relaxation_hold_dissipates_the_branch_energy` |
| 10 | Exponential update of both indices | Implemented | `SteelPoint.update` | `test_a_reacting_point_without_strain_moves_phi_k_by_its_own_heat` |
| 11 | Sources of sc, sk and Σphys | Implemented; Σq,vib is declared by the user, as for JMPS Eq. 41 | `SteelPoint.update`, `Run._trial` | `test_conduction_without_vibration_produces_entropy_but_never_phi_c` |
| 12 | ṁ0 with the source of Φc put in | Context: Eq. 2 with Eqs. 10-11. No separate damping force is added | | `test_physical_loads_give_the_same_motion_whatever_phi_c` |
| 13 | Element force vectors | Implemented (hex20, 27 points) | `Model.internal_force`, `Model.section_force`, `Model.body_force` | `test_patch_test_reproduces_a_uniform_strain` |
| 14 | ḣ + fint = fext | Implemented in the equivalent form of Eq. 15 | `Run.dynamic` | `test_impulse_audit_of_spec_eq_16` |
| 15 | Consistent mass; M d̈ + fint = fext | Implemented | `Model.mass`, `Run.dynamic` | `test_mass_matrix_carries_the_physical_mass` |
| 16 | Discrete impulse identity | Implemented as an audit | `Run._impulse_audit` | `test_impulse_audit_of_spec_eq_16` |
| 17-18 | Mechanical work identity and energy balance | Implemented; the largest imbalance is an acceptance check against the mechanical loss, apart from the first law of the whole body | `Run._record`, `assess` | `test_energy_balance_of_a_released_cantilever`, `test_a_large_chemical_ledger_cannot_hide_a_mechanical_error` |
| 19 | Change of observer | Implemented by the form of the equations, and tested | `Run.dynamic` | `test_a_moving_observer_sees_the_same_material` |
| 20-21 | Two-node element and its fixed-strain example | Context: the program uses 20-node solids. The branch hold is tested at a point | | `test_relaxation_hold_dissipates_the_branch_energy` |
| 22 | Impulse example: 30, 71/3 and 21 N s | Implemented; the printed numbers are reproduced | `LoadSet.at` | `test_the_specifications_impulse_example` |
| 23 | Newmark update | Implemented | `Run.dynamic` | `test_endpoint_rate_keeps_second_order_accuracy` |
| 24 | Residual and Newton correction | Implemented | `Run._newton` | `test_a_tiny_step_is_solved_to_its_force_tolerance` |
| 25 | Effective tangent | Implemented as a numerical derivative, reused between iterations. The derivative of a reference load is left out of the tangent; its value is in the residual, so only the iteration count is affected | `SteelPoint.tangent`, `Model.stiffness` | `test_finite_difference_tangent_matches_the_relaxation_closed_form`, `test_reference_load_uses_the_converged_state_not_the_last_committed_one` |
| 26 | Unsymmetric part of the tangent | Implemented: the factorisation keeps an unsymmetric matrix. The printed 4.52e-5 and ΔΦk = 1.20924e-5 are reproduced | `SteelPoint.tangent`, `Run._factor` | `test_the_specifications_unsymmetric_tangent` |
| 27 | Heat equation | Implemented with constant ρ0 c, insulated or convecting surfaces, and the source at the step's mean T. **Not implemented:** a supplied heat ρ0 r, a prescribed surface temperature, a heat capacity that varies with the state | `ThermalField.step`, `Run._heat` | `test_the_heat_held_is_the_heat_generated_less_the_heat_given_off`, `test_the_first_law_and_the_entropy_balance_close_over_oscillatory_bending` |

## C. The beam study against Section 11 and Figures 13-15

The beam benchmark (`benchmarks/umt_beam/attached_beam.json`) is a structural calculation. It does not reproduce the material-point calculations of Section 11.1.2 (Figure 13), Section 11.1.3 (Figure 14) or Section 11.5 (Figure 15), and it is not compared with the C40 and C80 measurements of Audenino and Calderale. The table says where it differs.

| Item | Manuscript, Figures 13-15 | Beam study |
|---|---|---|
| Body | One homogeneous material point | A 0.4 m beam of 20 x 20 mm section, hex20 elements with 27 points each; the stress varies through the depth and along the length, and every loss is integrated over the body |
| Stress state | Figure 13: uniaxial strain with Poisson-compatible transverse strains. Figures 14-15: uniaxial stress, σxx only | Bending with shear, three-dimensional; the largest von Mises stress at a Gauss point is about 0.91 of the macroscopic yield stress |
| Loading | Figure 13: strain amplitude 1e-3 (Wref = 1e5 J/m³), third cycle. Figures 14-15: mean stress 90 MPa with 80 MPa amplitude (C40), 130 MPa with 100 MPa (C80); a one-period ramp, a 160 s hold, four cycles, the fourth evaluated | Zero mean stress: released at rest from a distributed load of 4 kN/m (240 MPa nominal at the attachment) after a 1 s static ramp, then free vibration that decays; the first cycle evaluated, and three cycles in one study |
| Frequency | 162 Hz (C40), 160 Hz (C80) | About 94 Hz, the first bending mode of the attached beam (104 Hz on an ideal fixed face) |
| Time steps | 72 increments a cycle | About 140 to 570 steps a cycle (160 to 640 steps over 12 ms), and the Eq. (64) substeps at each point |
| Support | None | An elastic attachment layer of the same steel, 20 mm thick, on a rigid base: springs E/t and G/t, or meshed in elements of its own |
| Microstructure and parameters | The AISI 1020 calibration of Section 10, transferred to C40 and C80 unchanged | The illustrative values of Table 3 (`benchmark_material`): two Snoek branches of 12 MPa, a cyclic relaxation branch of 100 MPa, magnetic-wall and dislocation pinning, σ_y^μ = 155 MPa, H = 1 GPa, f_max = 0.10, a0 = 0.20. Not a calibration of C40, C80 or A36 |
| Microyield values | 50, 75, 100, 120, 155, 179, 190 and 220 MPa | 50, 75, 100, 120 and 155 MPa (version 6.3); 50, 100, 150, 200, 220 and 240 MPa (version 6.4) |
| Result | SDC (%) = 100 ΔW_vib / W_s at one stress amplitude | The loss of the whole beam in joules, per source and per cycle, with its entropy; not a specific damping capacity |

What the beam study shares with Section 11 is the bookkeeping of Eqs. (67)-(68): the five sources apart (two Snoek branches, magnetic and dislocation pinning, microplasticity, and here the cyclic relaxation branch as a sixth), their sum the mechanical loss, ρ0 T Δsc their sum, ρ0 T Δsk the microplastic heat alone, and Δsphys their sum plus the stiffness release, counted once.
