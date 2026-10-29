# Note: Galilean-Invariant Derivation of the Finite Element Weak Form based on Unified Mechanics Theory

Prof. Cemal Basaran's standalone note (FEAGemini.docx), converted for the agent to
read. Section 4.7 of Chapter 4 is a shorter, later version of the same derivation;
where the two differ, both are his. Equations are LaTeX; the note has no equation
numbers and no page numbers, so cite its section titles.

## note-1 Kinematics and the Conservative Lagrangian

Let $\Omega_{0}$ be the fixed material reference domain, with material coordinates $\mathbf{X}$ and time-independent reference density $\rho_{0}(\mathbf{X})$. The displacement and physical velocity are defined as:

``` math
\mathbf{u} = \mathbf{u}(\mathbf{X},t),\quad\quad\mathbf{v} = \dot{\mathbf{u}} = \left. \ \frac{\partial\mathbf{u}}{\partial t} \right|_{\mathbf{X}}
```

The infinitesimal strain and its material rate are given by

``` math
\mathbf{\epsilon} = \frac{1}{2}\lbrack\nabla_{0}\mathbf{u} + (\nabla_{0}\mathbf{u})^{T}\rbrack,\quad\quad\dot{\mathbf{\epsilon}} = \frac{1}{2}\lbrack\nabla_{0}\mathbf{v} + (\nabla_{0}\mathbf{v})^{T}\rbrack
```

For the pristine, small-strain linear-elastic response, the stored mechanical energy per reference volume $W_{0}$ and the pristine elastic stress $\mathbf{\sigma}_{0}$ are given by,

``` math
W_{0}(\mathbf{\epsilon}) = \frac{1}{2}\mathbf{\epsilon}:C_{0}:\mathbf{\epsilon},\quad\quad\mathbf{\sigma}_{0} = \frac{\partial W_{0}}{\partial\mathbf{\epsilon}} = C_{0}:\mathbf{\epsilon}
```

Where $C_{0}$ is the pristine—or undegraded—elastic constitutive tensor.

To ensure Galilean invariance, we utilize the ordinary, pristine physical kinetic energy without a thermodynamic dissipation TSI term, kineic energy is given by

$\mathcal{K =}\frac{1}{2}\rho_{0}\mathbf{v} \cdot \mathbf{v}$

Remember that according to the second law of UMT, the input impulse, not the momentum, degrades along the TSI axis. Degrading kinetic energy by TSI does not yield a Galilean-invariant formulation. Therefore, we introduce the dissipation in the kinetic energy as a separate term in the dissipative virtual work

The stored mechanical energy is given by,

$\mathcal{V = (}1 - \Phi_{k})W_{0}(\mathbf{\epsilon})$

The mechanical conservative Lagrangian density is therefore,

``` math
\mathcal{L}_{cons} = \frac{1}{2}\rho_{0}|\dot{\mathbf{u}}|^{2} - (1 - \Phi_{k})W_{0}(\mathbf{\epsilon})
```

For the fixed-thermodynamic-state index, mechanical derivatives are given by

``` math
\frac{\partial\mathcal{L}_{cons}}{\partial{\dot{u}}_{i}} = \rho_{0}{\dot{u}}_{i},\quad\quad\frac{\partial\mathcal{L}_{cons}}{\partial u_{i,j}} = - (1 - \Phi_{k})\sigma_{0,ij}
```

## note-2 Dissipative Virtual Work and the Lagrange-d’Alembert Principle

Irreversible mechanical work is represented separately from the conservative action. Let

``` math
\mathbf{\sigma}_{v,0}(\dot{\mathbf{\epsilon}};\mathbf{\epsilon},T,A_{i})
```

be a symmetric reference dissipative stress obtained from entropy generation mechanism-specific microscopic calculations, where $A_{i}$ are the internal state variables.

The physical dissipative stress, ($\mathbf{\sigma}_{v}$), is obtained by

``` math
\mathbf{\sigma}_{v} = (1 - \Phi_{c})\mathbf{\sigma}_{v,0}
```

For a virtual displacement $\mathbf{\eta} = \delta\mathbf{u}$, the dissipative internal virtual work is given by,

``` math
\delta\mathcal{W}_{diss} = - \int_{\Omega_{0}}^{}{\lbrack(}1 - \Phi_{c})\mathbf{\sigma}_{v,0}\rbrack:\mathbf{\epsilon}(\mathbf{\eta})\, dV_{0}
```

The external virtual work, given an applied reference volumetric body force $\mathbf{b}_{0}$ and prescribed physical surface traction $\bar{\mathbf{t}}$, is given by

``` math
\delta\mathcal{W}_{ext} = \int_{\Omega_{0}}^{}\mathbf{b}_{0} \cdot \mathbf{\eta}\, dV_{0} + \int_{\Gamma_{t}}^{}\bar{\mathbf{t}} \cdot \mathbf{\eta}\, dA_{0}
```

We apply the modified **Lagrange-d’Alembert principle**, which states that for a system of particles, the virtual work done by the difference between the applied forces and the inertial forces is zero for any admissible virtual displacement. The modified principle directly appends the virtual work done by non-conservative forces to the variation of the Lagrangian:

``` math
\delta\int_{t_{1}}^{t_{2}}{\int_{\Omega_{0}}^{}\mathcal{L}_{cons}}\, dV_{0}\, dt + \int_{t_{1}}^{t_{2}}(\delta\mathcal{W}_{ext} + \delta\mathcal{W}_{diss})\, dt = 0
```

Taking the mechanical action variation, integrating by parts in time

$\int\rho_{0}\dot{\mathbf{u}} \cdot \dot{\mathbf{\eta}}dt = - \int\rho_{0}\ddot{\mathbf{u}} \cdot \mathbf{\eta}dt$,

and requiring $\mathbf{\eta} = \mathbf{0}$ at $t_{1},t_{2}$

yields the Galilean-invariant UMT solid mechanics **weak form**

``` math
\begin{aligned}
\int_{\Omega_{0}}^{}\rho_{0}\mathbf{\eta} \cdot \ddot{\mathbf{u}}\, dV_{0} & + \int_{\Omega_{0}}^{}\mathbf{\epsilon}(\mathbf{\eta}):\left\lbrack (1 - \Phi_{k})\mathbf{\sigma}_{0} \right\rbrack\, dV_{0} + \int_{\Omega_{0}}^{}\mathbf{\epsilon}(\mathbf{\eta}):\left\lbrack (1 - \Phi_{c})\mathbf{\sigma}_{v,0} \right\rbrack\, dV_{0} \\
 & = \int_{\Omega_{0}}^{}\mathbf{\eta} \cdot \mathbf{b}_{0}\, dV_{0} + \int_{\Gamma_{t}}^{}\mathbf{\eta} \cdot \bar{\mathbf{t}}\, dA_{0}
\end{aligned}
```

## note-3 The Corresponding Differential Equation

If we define the total stress in this small-strain reference description as

``` math
\mathbf{\sigma}_{tot} = \left( 1 - \Phi_{k} \right)\ \mathbf{\sigma}_{0} + \left( 1 - \Phi_{c} \right)\ \mathbf{\sigma}_{v,0}
```

Spatial integration by parts gives

``` math
\rho_{0}\ddot{\mathbf{u}} = {Div}_{0}\mathbf{\sigma}_{tot} + \mathbf{b}_{0}
```

The natural boundary condition is

``` math
\mathbf{\sigma}_{tot}\mathbf{n}_{0} = \bar{\mathbf{t}}\quad\text{on }\Gamma_{t}
```

The traction now includes both elastic and dissipative stress**.** It is not generally just

$\left( 1 - \Phi_{k} \right)\mathbf{\sigma}_{0}\mathbf{n}_{0}$.

In components, the corresponding differential equation for a general solid mechanics problem in UMT is given by

``` math
\begin{aligned}
\rho_{0}{\ddot{u}}_{i} = & \left( 1 - \Phi_{k} \right)\,\partial_{j}\sigma_{0,ij} - \sigma_{0,ij}\partial_{j}\Phi_{k} \\
 & + \left( 1 - \Phi_{c} \right)\,\partial_{j}\sigma_{v,0,ij} - \sigma_{v,0,ij}\partial_{j}\Phi_{c} + b_{0,i}.
\end{aligned}
```

## note-4 Finite Element Discretization

Using time-independent shape functions on the fixed reference mesh

``` math
\mathbf{u} = \mathbf{Nd},\quad\quad\dot{\mathbf{u}} = \mathbf{N}\dot{\mathbf{d}},\quad\quad\ddot{\mathbf{u}} = \mathbf{N}\ddot{\mathbf{d}}.
```

In a work-conjugate strain–stress vector notation,

``` math
\mathbf{e} = \mathbf{Bd},\quad\quad\dot{\mathbf{e}} = \mathbf{B}\dot{\mathbf{d}}.
```

- $\mathbf{u}$ is the displacement field.

- $\mathbf{B}$ is the strain-displacement matrix.

- $\mathbf{d}$ is the nodal displacement vector.

- $\mathbf{e}$ is the vector form of the infinitesimal strain tensor, $\mathbf{\varepsilon}$

The continuous weak form generates the spatial finite-element method matrix equations.

The **physical mass matrix** remains strictly invariant:

``` math
\mathbf{M} = \int_{\Omega_{0}}^{}\rho_{0}\mathbf{N}^{T}\mathbf{N}\, dV_{0}
```

The TSI naturally modifies the **elastic stiffness** matrix

``` math
\mathbf{f}_{elastic}(\mathbf{d},\Phi_{k}) = \left\lbrack \int_{\Omega_{0}}^{}\mathbf{B}^{T}\left\lbrack \left( 1 - \Phi_{k} \right)\ \mathbf{C}_{0} \right\rbrack\mathbf{B\ }dV_{0} \right\rbrack\mathbf{d}\quad \Longrightarrow \quad\mathbf{f}_{elastic} = \mathbf{K}_{k}\mathbf{d}
```

Where, $\mathbf{C}_{0}$ is the pristine constitutive material stiffness matrix at a point

**dissipative force vector is given by,**

``` math
\mathbf{f}_{diss}(\dot{\mathbf{d}},\Phi_{c},A_{i}) = \int_{\Omega_{0}}^{}\mathbf{B}^{T}(1 - \Phi_{c})\mathbf{s}_{v,0}(\mathbf{B}\dot{\mathbf{d}};A_{i})\, dV_{0}
```

$\mathbf{s}_{v,0}$ is the vector representation of the reference dissipative stress tensor ($\sigma_{v,0}$). $\mathbf{s}_{v,0}$ represents the internal dissipative resistance (vibration damping) of the pristine material *before* applying the kinetic degradation multiplier $\left( 1 - \Phi_{c} \right)$. $A_{i}$ represents the internal state variables

Specifically:

- $\mathbf{\sigma}_{v,0}\left( \dot{\mathbf{\epsilon}};\mathbf{\epsilon},T,A_{i} \right)$ is the symmetric reference dissipative stress obtained from the atomic-scale constitutive calculations evaluated at the current internal state.

- 

- For the special case where the atomic-scale constitutive calculation establishes a **linear strain-rate response** ($\mathbf{\sigma}_{v,0} = \mathbb{H}_{0}:\dot{\mathbf{\epsilon}}$). This dissipative force exactly factorizes into a damping matrix. Its vector form becomes $\mathbf{s}_{v,0} = \mathbf{H}_{0}\mathbf{B}\dot{\mathbf{d}}$, which directly leads to the damping matrix $\mathbf{C}_{c}$.

``` math
\mathbf{f}_{diss} = \mathbf{C}_{c}\dot{\mathbf{d}},\quad\quad\text{where}\quad\mathbf{C}_{c} = \int_{\Omega_{0}}^{}\mathbf{B}^{T}(1 - \Phi_{c})\mathbb{H}_{0}\mathbf{B}\, dV_{0}
```

$\mathbf{C}_{c}$ comes from the specified atomic-scale entropy generation mechanisms and its TSI modification—not from an assumed Rayleigh damping relation such as C=αM+βK.

**The external force vector** is given by

``` math
\mathbf{f}_{ext} = \int_{\Omega_{0}}^{}\mathbf{N}^{T}\mathbf{b}_{0}\, dV_{0} + \int_{\Gamma_{t}}^{}\mathbf{N}^{T}\bar{\mathbf{t}}\, dA_{0}
```

Assembling the terms yields the final UMT finite element method matrix equilibrium equation:

``` math
\mathbf{M}\ddot{\mathbf{d}} + \mathbf{f}_{diss} + \mathbf{f}_{elastic} = \mathbf{f}_{ext}
```

If the kinetic energy dissipative relation is linear, the matrix structure becomes explicit

$\mathbf{M}\ddot{\mathbf{d}} + \mathbf{C}_{c}\dot{\mathbf{d}} + \mathbf{K}_{k}\mathbf{d} = \mathbf{f}_{ext}$

This physically derived internal damping $\mathbf{C}_{c}$ directly replaces empirical Rayleigh damping coefficients without sacrificing Galilean invariance.

## note-5 Thermodynamic Consistency and Galilean Invariance

The framework presented here guarantees Galilean invariance. Under a constant-velocity ($\mathbf{V}$) change of inertial observer yields

$\mathbf{x}^{*} = \mathbf{x} - \mathbf{V}t$

choosing the reference instant consistently,

``` math
\mathbf{u}^{*} = \mathbf{u} - \mathbf{V}t,\quad\quad\mathbf{v}^{*} = \mathbf{v} - \mathbf{V},\quad\quad{\ddot{\mathbf{u}}}^{\,*} = \ddot{\mathbf{u}}.
```

Since velocity $\mathbf{V}$ is spatially uniform,

``` math
\nabla_{0}\mathbf{u}^{*} = \nabla_{0}\mathbf{u},\quad\quad\nabla_{0}\mathbf{v}^{*} = \nabla_{0}\mathbf{v}.
```

the transformation yields

``` math
\mathbf{\epsilon}^{*} = \mathbf{\epsilon},\quad\quad{\dot{\mathbf{\epsilon}}}^{\,*} = \dot{\mathbf{\epsilon}}.
```

For the same physical thermodynamic state,

``` math
\Phi_{k}^{*} = \Phi_{k},\quad\Phi_{c}^{*} = \Phi_{c},\quad T^{*} = T.
```

If the constitutive equations use these invariant quantities,

``` math
\mathbf{\sigma}_{0}^{*} = \mathbf{\sigma}_{0},\quad\quad\mathbf{\sigma}_{v,0}^{*} = \mathbf{\sigma}_{v,0}.
```

Thus, every term in

``` math
\rho_{0}\ddot{\mathbf{u}} = {Div}_{0}\left( \left( 1 - \Phi_{k} \right)\mathbf{\sigma}_{0} + \left( 1 - \Phi_{c} \right)\mathbf{\sigma}_{v,0} \right) + \mathbf{b}_{0}
```

transforms consistently during a Galilean boost. The action gives the same result. Its boost difference is

``` math
\mathcal{L}_{cons}^{*} - \mathcal{L}_{cons} = - \rho_{0}\mathbf{V} \cdot \dot{\mathbf{u}} + \frac{1}{2}\rho_{0}|\mathbf{V}|^{2},
```

which is

``` math
\frac{\partial}{\partial t}\left\lbrack - \rho_{0}\mathbf{V} \cdot \mathbf{u} + \frac{1}{2}\rho_{0}|\mathbf{V}|^{2}t \right\rbrack
```

This is a boundary term in time. It does not change the mechanical Euler–Lagrange equation.

## note-6 The finite-element test

Let $\mathbf{r}_{\mathbf{V}}$ assign the same velocity $\mathbf{V}$ to every node. For shape functions that reproduce constant translations,

``` math
\mathbf{N}\mathbf{r}_{\mathbf{V}} = \mathbf{V},\quad\quad\mathbf{B}\mathbf{r}_{\mathbf{V}} = \mathbf{0}
```

Under the discrete Galilean boost,

``` math
\mathbf{d}^{*} = \mathbf{d} - t\mathbf{r}_{\mathbf{V}},\quad\quad{\dot{\mathbf{d}}}^{\,*} = \dot{\mathbf{d}} - \mathbf{r}_{\mathbf{V}},
```

the strains and strain rates are unchanged. Because the internal forces $f_{elastic},\ and\ f_{diss}$ depend exclusively on strain and strain rate, a uniform rigid body translation $\mathbf{(r}_{\mathbf{V}})$ yields zero internal resistance; hence, the internal force vectors are unchanged. In the linear case,

``` math
\mathbf{K}_{k}\mathbf{r}_{\mathbf{V}} = \mathbf{0},\quad\quad\mathbf{C}_{c}\mathbf{r}_{\mathbf{V}} = \mathbf{0}
```

This is an especially useful implementation check: **internal material damping must not resist uniform rigid translation.**

Prescribed displacement histories, external fields, and environmental velocities must also be transformed. A boundary fixed in one observer’s coordinates is generally moving in the Galilean-boosted coordinates.

## note-7 Mechanical energy loss and entropy generation

For the mechanical model above, define total mechanical energy as follows,

``` math
E_{mech} = \int_{\Omega_{0}}^{}\left\lbrack \frac{1}{2}\rho_{0}|\mathbf{v}|^{2} + \left( 1 - \Phi_{k} \right)\ W_{0}(\mathbf{\epsilon}) \right\rbrack dV_{0}.
```

With time-independent pristine elastic properties and stationary prescribed-displacement boundaries, testing the weak form with $\mathbf{v}$ gives

``` math
\frac{dE_{mech}}{dt} = \mathcal{P}_{ext} - \int_{\Omega_{0}}^{}\left\lbrack \mathbf{\sigma}_{v}:\dot{\mathbf{\epsilon}} + W_{0}{\dot{\Phi}}_{k} \right\rbrack dV_{0}
```

Thus, the modeled mechanical-energy loss is accounted for by the dissipative stress power and the energy-release contribution. To include thermal bookkeeping, one simple compatible extension is

``` math
\begin{aligned}
U_{0}(\mathbf{\epsilon},s,\Phi_{k}) & = U_{th,0}(s) + \left( 1 - \Phi_{k} \right)\ W_{0}(\mathbf{\epsilon}), \\
\rho_{0}T & = \frac{\partial U_{th,0}}{\partial s}.
\end{aligned}
```

Where $U_{0}(\mathbf{\epsilon},s,\Phi_{k})$ is the total internal energy per unit reference volume, $U_{th,0}(s)$ is the thermal part of the internal energy per unit reference volume. More general thermoelastic energy must be used consistently, always.

Applying the local first law gives

``` math
\rho_{0}T\dot{s} = \mathbf{\sigma}_{v}:\dot{\mathbf{\epsilon}} + W_{0}{\dot{\Phi}}_{k} - {Div}_{0}\mathbf{Q}_{0} + \rho_{0}r_{0}
```

Here $\mathbf{Q}_{0}$ is the reference heat flux and $r_{0}$ is heat supply per unit mass. The reference-volume entropy-production density is then

``` math
\Sigma_{0} = \frac{\mathbf{\sigma}_{v}:\dot{\mathbf{\epsilon}}}{T} + \frac{W_{0}{\dot{\Phi}}_{k}}{T} - \frac{\mathbf{Q}_{0} \cdot \nabla_{0}T}{T^{2}} \geq 0
```

For positive temperature, nonnegative microscopic dissipation,

$W_{0}{\dot{\Phi}}_{k} \geq 0$, and an admissible heat-flux law, $\Sigma_{0} \geq 0$.

## note-8 Microscopic matching and TSI evolution

Coupled with the atomic-scale-to continuum-scale matching condition ($\mathbf{\sigma}_{v}:\dot{\mathbf{\epsilon}} = T\Sigma_{c}$), the framework natively ensures the system obeys the Clausius-Duhem inequality, providing a strictly consistent foundation for computational implementation.

For the dissipative channel, require

``` math
\boxed{\mathbf{\sigma}_{v,0}:\dot{\mathbf{\epsilon}} = T\Sigma_{micro,0}^{ref},}
```

so that

``` math
\Sigma_{c} = {(1 - \Phi}_{c})\ \Sigma_{micro,0}^{ref}.
```

It does not determine the full microscopic stress tensor from a single scalar value; that tensor must come from a compatible microscopic calculation using the thermodynamic fundamental equation

Using the accumulated-generated-entropy mapping ,

``` math
\Phi_{c} = 1 - exp\left( - \alpha s_{gen,c} \right),\quad\quad\alpha = \frac{m_{s}}{R},
```

``` math
{\dot{s}}_{gen,c} = \frac{\Sigma_{c}}{\rho_{0}},
```

Gives

``` math
{\dot{\Phi}}_{c} = \frac{\alpha}{\rho_{0}}(1 - \Phi_{c})^{2}\Sigma_{micro,0}^{ref}
```

The square arises from the evolution chain rule and the physical-production weighting; it does not square the constitutive stress multiplier. Initial history and the entropy generation source driving $\Phi_{k}$ must be supplied consistently. 

Because the entropy production is based on strain rates and thermodynamic state, this evolution is also invariant under a uniform Galilean boost.

## note-9 A two-node element demonstrates the result

For a uniform one-dimensional bar element of length $L$, area $A$, density $\rho_{0}$, pristine modulus $E_{0}$, and microscopically determined linear rate coefficient $h_{0}$,

``` math
\sigma_{v,0} = h_{0}\dot{\epsilon}
```

$h_{0}$ **is the undegraded reference axial dissipative constitutive stiffness**: it relates the axial strain rate to the reference dissipative stress. It is a scalar coefficient for the one-dimensional example’s assumed **linear strain-rate response**.

Here, $\sigma_{v,0}$ is the reference dissipative stress, and $\dot{\epsilon}$ is the axial strain rate. The subscript 0 identifies the **undegraded reference response**, before applying the TSI multiplier.

Assuming uniform TSI values within the element,

``` math
\mathbf{M}_{e} = \frac{\rho_{0}AL}{6}\begin{bmatrix}
2 & 1 \\
1 & 2
\end{bmatrix}
```

``` math
\mathbf{K}_{k,e} = \frac{{(1 - \Phi_{k})E}_{0}A}{L}\begin{bmatrix}
1 & - 1 \\
 - 1 & 1
\end{bmatrix}
```

``` math
\mathbf{C}_{c,e} = \frac{{\left( 1 - \Phi_{c} \right)h}_{0}A}{L}\begin{bmatrix}
1 & - 1 \\
 - 1 & 1
\end{bmatrix}
```

The element equation is

``` math
\mathbf{M}_{e}{\ddot{\mathbf{d}}}_{e} + \mathbf{C}_{c,e}{\dot{\mathbf{d}}}_{e} + \mathbf{K}_{k,e}\mathbf{d}_{e} = \mathbf{f}_{e}
```

Its dissipated power is

``` math
{\dot{\mathbf{d}}}_{e}^{T}\mathbf{C}_{c,e}{\dot{\mathbf{d}}}_{e} = \frac{(1 - \Phi_{c})h_{0}A}{L}({\dot{d}}_{2} - {\dot{d}}_{1})^{2}
```

It depends on the **difference in nodal velocities**, not on their common translational velocity. Adding the same constant velocity to both nodes leaves this power and the internal damping force unchanged.

This provides a direct element-level check of both nonnegative dissipation and Galilean invariance.

This formulation is Galilean invariant for the stated small-strain constitutive class, with consistently transformed boundary conditions and external interactions.
