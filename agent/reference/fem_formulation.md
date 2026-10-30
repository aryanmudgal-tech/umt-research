# Galilean-Invariant UMT Finite-Element Formulation

Rederivation with Unweighted Physical Kinetic Energy and Separate Dissipative
Virtual Work. Converted from FEA.pdf (10 pages) for the agent to read. '[p. N]'
marks where page N begins. Equations are LaTeX with the document's own numbers and
were checked against the page images. Equations the document does not number stand
without a number. [1], [2] and [3] are the document's own references, listed in its
last section; it names no author.

[p. 1]

## fem-0 Opening

Yes. We can rederive the finite-element equations with **unweighted physical kinetic energy** and a **separate, thermodynamically defined dissipative virtual-work term**. This gives a Galilean-invariant mechanical formulation, provided the dissipative constitutive laws depend on strain rates, relative velocities, and thermodynamic state—not on absolute translational velocity.

For your present small-strain structural model, the resulting equation is

$$\mathbf{M}\ddot{\mathbf{d}} + \mathbf{f}_{\text{elastic}}(\mathbf{d}, \Phi_k) + \mathbf{f}_{\text{diss}}(\dot{\mathbf{d}}, \Phi_c, \text{state}) = \mathbf{f}_{\text{ext}}.$$

The physical mass matrix $\mathbf{M}$ is not multiplied by $1 - \Phi_c$. Consequently, there is no TSI-induced term $\dot{\mathbf{M}}_c\dot{\mathbf{d}}$.

One important distinction: we must not merely move the old term $-\rho_0\dot{\Phi}_c\dot{\mathbf{u}}$ to the other side of the equation. That would retain its dependence on absolute velocity. Instead, we replace that representation of dissipation with force transmission and mechanical-power loss described by a separate constitutive law.

Below is the proposed rederivation. It retains the small-strain reference-domain setting of your FEA manuscript and adopts the separation of conservative action and dissipative virtual work already used in your fluid formulation. This is a modification of the previous FEA model, not an algebraically equivalent rearrangement of its weighted kinetic energy. [1, Sec. 1] [2, p. 3]

## fem-1 Kinematics and constitutive setting

Let $\Omega_0$ be the fixed material reference domain, with material coordinates $\mathbf{X}$ and time-independent reference density $\rho_0(\mathbf{X})$.

The displacement and physical velocity are

$$\mathbf{u} = \mathbf{u}(\mathbf{X}, t), \qquad \mathbf{v} = \dot{\mathbf{u}} = \left.\frac{\partial\mathbf{u}}{\partial t}\right|_{\mathbf{X}}.$$

Define the infinitesimal strain and its material rate by

$$\boldsymbol{\epsilon} = \frac{1}{2}\left[\nabla_0\mathbf{u} + (\nabla_0\mathbf{u})^T\right],$$

$$\dot{\boldsymbol{\epsilon}} = \frac{1}{2}\left[\nabla_0\mathbf{v} + (\nabla_0\mathbf{v})^T\right].$$

All spatial derivatives below are with respect to $\mathbf{X}$.

Retain the TSI factors

$$g_k = 1 - \Phi_k, \qquad g_c = 1 - \Phi_c,$$

with $0 \le \Phi_k, \Phi_c < 1$.

For the pristine, small-strain linear-elastic response, take

$$W_0(\boldsymbol{\epsilon}) = \frac{1}{2}\boldsymbol{\epsilon} : \mathbf{C}_0 : \boldsymbol{\epsilon},$$

[p. 2]

$$\boldsymbol{\sigma}_0 = \frac{\partial W_0}{\partial\boldsymbol{\epsilon}} = \mathbf{C}_0 : \boldsymbol{\epsilon}.$$

Here $W_0$ is stored mechanical energy per reference volume, and $\boldsymbol{\sigma}_0$ is the pristine elastic stress, before applying the structural TSI multiplier. This preserves the elastic scope of the revised FEA source. [1, Sec. 1]

## fem-2 The modified conservative Lagrangian

Use ordinary physical kinetic energy:

$$\mathcal{K} = \frac{1}{2}\rho_0\mathbf{v}\cdot\mathbf{v}.$$

Retain the UMT-dependent stored mechanical energy:

$$\mathcal{V} = g_k W_0(\boldsymbol{\epsilon}).$$

The mechanical conservative Lagrangian density is therefore

$$\mathcal{L}_{\text{cons}} = \frac{1}{2}\rho_0 |\dot{\mathbf{u}}|^2 - (1 - \Phi_k) W_0(\boldsymbol{\epsilon}).$$ (1)

The corresponding action is

$$\mathcal{A} = \int_{t_1}^{t_2}\int_{\Omega_0} \mathcal{L}_{\text{cons}}\, dV_0\, dt.$$

The fixed-thermodynamic-state mechanical derivatives are now

$$\frac{\partial\mathcal{L}_{\text{cons}}}{\partial\dot{u}_i} = \rho_0\dot{u}_i, \qquad \frac{\partial\mathcal{L}_{\text{cons}}}{\partial u_{i,j}} = -g_k\sigma_{0,ij}.$$

Thus, the inertial momentum is the ordinary physical momentum. Although

$$\frac{\partial\mathcal{L}_{\text{cons}}}{\partial\Phi_k} = W_0,$$

there is no kinetic contribution involving $\Phi_c$:

$$\frac{\partial\mathcal{L}_{\text{cons}}}{\partial\Phi_c} = 0.$$

### Mechanical variation versus actual thermodynamic evolution

Following your fluid formulation, perform the mechanical variation with

$$\delta\Phi_k|_{\delta\mathbf{u}} = 0, \qquad \delta\Phi_c|_{\delta\mathbf{u}} = 0,$$

while allowing both indices to evolve during the actual process. This is the same distinction already stated in the fluid manuscript. [2, p. 3]

The old generalized force obtained by differentiating the weighted kinetic energy is therefore not carried into the new formulation. The replacement is the dissipative virtual work defined next.

[p. 3]

## fem-3 Represent irreversible mechanical work separately

Let

$$\boldsymbol{\sigma}_{v,0} = \boldsymbol{\sigma}_{v,0}\left(\dot{\boldsymbol{\epsilon}}; \boldsymbol{\epsilon}, T, \text{material state}\right)$$

be a symmetric reference dissipative stress obtained from the mechanism-specific microscopic calculation.

Adopt the same reference-to-physical convention as in the fluid paper:

$$\boldsymbol{\sigma}_v = g_c\boldsymbol{\sigma}_{v,0}.$$ (2)

The reference response must be evaluated at the relevant current thermodynamic conditions. It is not an already degraded physical stress to which the multiplier is applied again. Your fluid manuscript expressly uses this reference-response convention. [2, p. 5]

For a virtual displacement $\boldsymbol{\eta} = \delta\mathbf{u}$, define

$$\boldsymbol{\epsilon}(\boldsymbol{\eta}) = \frac{1}{2}\left[\nabla_0\boldsymbol{\eta} + (\nabla_0\boldsymbol{\eta})^T\right].$$

The dissipative internal virtual work is

$$\delta\mathcal{W}_{\text{diss}} = -\int_{\Omega_0} \boldsymbol{\sigma}_v : \boldsymbol{\epsilon}(\boldsymbol{\eta})\, dV_0.$$ (3)

The negative sign expresses the resisting character of the internal force in the virtual-work formulation. Its actual dissipative character is established by the constitutive power condition

$$\boldsymbol{\sigma}_v : \dot{\boldsymbol{\epsilon}} \ge 0.$$ (4)

Let $\mathbf{b}_0$ denote applied force per reference volume and $\bar{\mathbf{t}}$ prescribed physical traction. Then

$$\delta\mathcal{W}_{\text{ext}} = \int_{\Omega_0} \mathbf{b}_0\cdot\boldsymbol{\eta}\, dV_0 + \int_{\Gamma_t} \bar{\mathbf{t}}\cdot\boldsymbol{\eta}\, dA_0.$$

No empirical Rayleigh damping coefficients are needed for this construction. The tensor $\boldsymbol{\sigma}_{v,0}$ must still be calculated or specified by the microscopic mechanism. Introducing a separate virtual-work term does not, by itself, calculate its magnitude.

A dissipation potential may be used to represent that microscopic response when justified, but it is **not inserted into the conservative action**. This separation is consistent with the broader variational treatment of irreversible systems. [3]

## fem-4 Apply the Lagrange–d'Alembert principle

The modified principle is

$$\delta\mathcal{A} + \int_{t_1}^{t_2}\left(\delta\mathcal{W}_{\text{ext}} + \delta\mathcal{W}_{\text{diss}}\right) dt = 0.$$ (5)

Take $\boldsymbol{\eta} = \mathbf{0}$ at $t_1$, $t_2$, and on the prescribed-displacement boundary $\Gamma_u$.

The mechanical action variation is

$$\delta\mathcal{A} = \int_{t_1}^{t_2}\int_{\Omega_0} \left[\rho_0\dot{\mathbf{u}}\cdot\dot{\boldsymbol{\eta}} - g_k\boldsymbol{\sigma}_0 : \boldsymbol{\epsilon}(\boldsymbol{\eta})\right] dV_0\, dt.$$

Integration by parts in time gives

$$\int_{t_1}^{t_2} \rho_0\dot{\mathbf{u}}\cdot\dot{\boldsymbol{\eta}}\, dt = -\int_{t_1}^{t_2} \rho_0\ddot{\mathbf{u}}\cdot\boldsymbol{\eta}\, dt.$$

Combining the terms yields the weak form directly.

[p. 4]

### Modified UMT structural weak form

Find $\mathbf{u}$ satisfying the essential boundary conditions such that, for all admissible $\boldsymbol{\eta}$,

$$\int_{\Omega_0} \rho_0\boldsymbol{\eta}\cdot\ddot{\mathbf{u}}\, dV_0 + \int_{\Omega_0} \boldsymbol{\epsilon}(\boldsymbol{\eta}) : (1 - \Phi_k)\boldsymbol{\sigma}_0\, dV_0 + \int_{\Omega_0} \boldsymbol{\epsilon}(\boldsymbol{\eta}) : (1 - \Phi_c)\boldsymbol{\sigma}_{v,0}\, dV_0 = \int_{\Omega_0} \boldsymbol{\eta}\cdot\mathbf{b}_0\, dV_0 + \int_{\Gamma_t} \boldsymbol{\eta}\cdot\bar{\mathbf{t}}\, dA_0.$$ (6)

**This is the central replacement for the previous weak form.**

The dissipative contribution is now a stress-work integral involving the **virtual strain**, rather than an unspecified force generated by differentiating a TSI-weighted translational kinetic energy.

## fem-5 The corresponding strong form and traction

Define the total stress in this small-strain reference description as

$$\boldsymbol{\sigma}_{\text{tot}} = g_k\boldsymbol{\sigma}_0 + g_c\boldsymbol{\sigma}_{v,0}.$$

Spatial integration by parts gives

$$\rho_0 \ddot{\mathbf{u}} = \mathrm{Div}_0\, \boldsymbol{\sigma}_{\text{tot}} + \mathbf{b}_0.$$ (7)

The natural boundary condition is

$$\boldsymbol{\sigma}_{\text{tot}}\mathbf{n}_0 = \bar{\mathbf{t}} \quad \text{on } \Gamma_t.$$ (8)

**The traction now includes both elastic and dissipative stress.** It is not generally just $g_k\boldsymbol{\sigma}_0\mathbf{n}_0$.

In components,

$$\rho_0\ddot{u}_i = g_k\,\partial_j\sigma_{0,ij} - \sigma_{0,ij}\partial_j\Phi_k + g_c\,\partial_j\sigma_{v,0,ij} - \sigma_{v,0,ij}\partial_j\Phi_c + b_{0,i}.$$

Thus, the TSI-gradient contributions remain present. They are already contained in the divergence and in weak form (6); they must not be added a second time as separate finite-element forces.

## fem-6 Finite-element discretization

Use time-independent shape functions on the fixed reference mesh:

$$\mathbf{u} = \mathbf{N}\mathbf{d}, \qquad \dot{\mathbf{u}} = \mathbf{N}\dot{\mathbf{d}}, \qquad \ddot{\mathbf{u}} = \mathbf{N}\ddot{\mathbf{d}}.$$

In a work-conjugate strain–stress vector notation,

$$\boldsymbol{e} = \mathbf{B}\mathbf{d}, \qquad \dot{\boldsymbol{e}} = \mathbf{B}\dot{\mathbf{d}}.$$

The strain-vector convention and its stress-vector counterpart must preserve tensor power; for example, engineering shear strains must be paired with the corresponding shear stresses consistently.

[p. 5]

### Physical mass matrix

$$\mathbf{M} = \int_{\Omega_0} \rho_0 \mathbf{N}^T \mathbf{N}\, dV_0.$$ (9)

For the fixed mesh and fixed reference mass,

$$\dot{\mathbf{M}} = \mathbf{0}.$$

This differs from the old FEA source, where the matrix contained $1 - \Phi_c$. [1, Sec. 4]

### Elastic force vector

$$\mathbf{f}_{\text{elastic}} = \int_{\Omega_0} \mathbf{B}^T g_k \boldsymbol{s}_0\, dV_0,$$ (10)

where $\boldsymbol{s}_0$ is the vector representation of $\boldsymbol{\sigma}_0$.

For the stated linear-elastic reference law,

$$\boldsymbol{s}_0 = \mathbf{C}_0\mathbf{B}\mathbf{d},$$

so

$$\mathbf{f}_{\text{elastic}} = \mathbf{K}_k\mathbf{d}, \qquad \mathbf{K}_k = \int_{\Omega_0} \mathbf{B}^T g_k \mathbf{C}_0 \mathbf{B}\, dV_0.$$ (11)

### Dissipative force vector

$$\mathbf{f}_{\text{diss}} = \int_{\Omega_0} \mathbf{B}^T g_c \boldsymbol{s}_{v,0}\left(\mathbf{B}\dot{\mathbf{d}}; \text{state}\right) dV_0.$$ (12)

### External force vector

$$\mathbf{f}_{\text{ext}} = \int_{\Omega_0} \mathbf{N}^T \mathbf{b}_0\, dV_0 + \int_{\Gamma_t} \mathbf{N}^T \bar{\mathbf{t}}\, dA_0.$$ (13)

Substitution into the weak form gives

$$\mathbf{M}\ddot{\mathbf{d}} + \mathbf{f}_{\text{elastic}} + \mathbf{f}_{\text{diss}} = \mathbf{f}_{\text{ext}}.$$ (14)

There is **no**

$$\dot{\mathbf{M}}_c\dot{\mathbf{d}},$$

because the TSI no longer modifies physical inertia.

There is also no inherited kinetic chain-rule residual from the old Lagrangian. The thermodynamic coupling is now carried by the constitutive stresses, their TSI factors, and the separate evolution equations.

[p. 6]

## fem-7 When this produces an actual damping matrix

If the microscopic constitutive calculation establishes a linear strain-rate response,

$$\boldsymbol{\sigma}_{v,0} = \mathbb{H}_0 : \dot{\boldsymbol{\epsilon}},$$ (15)

where $\mathbb{H}_0$ has units of Pa s, then

$$\mathbf{f}_{\text{diss}} = \mathbf{C}_c\dot{\mathbf{d}}, \qquad \mathbf{C}_c = \int_{\Omega_0} \mathbf{B}^T g_c \mathbf{H}_0 \mathbf{B}\, dV_0.$$ (16)

The structural equation becomes

$$\mathbf{M}\ddot{\mathbf{d}} + \mathbf{C}_c\dot{\mathbf{d}} + \mathbf{K}_k\mathbf{d} = \mathbf{f}_{\text{ext}}.$$ (17)

This has the familiar matrix structure, but the interpretation is specific:

$\mathbf{M}$ is the physical mass matrix.

$\mathbf{K}_k$ contains the UMT structural weighting.

$\mathbf{C}_c$ comes from the specified microscopic strain-rate response and its UMT weighting—not from an assumed relation such as $\mathbf{C} = \alpha\mathbf{M} + \beta\mathbf{K}$.

For a symmetric positive-semidefinite $\mathbb{H}_0$,

$$\dot{\mathbf{d}}^T\mathbf{C}_c\dot{\mathbf{d}} = \int_{\Omega_0} g_c\dot{\boldsymbol{\epsilon}} : \mathbb{H}_0 : \dot{\boldsymbol{\epsilon}}\, dV_0 \ge 0.$$

This establishes nonnegative viscous mechanical power for that constitutive choice.

For a nonlinear microscopic response, retain $\mathbf{f}_{\text{diss}}$. Its velocity tangent is useful numerically, but is not automatically an exact damping-matrix factorization.

Although $\mathbf{K}_k$ and $\mathbf{C}_c$ can evolve, **no terms $\dot{\mathbf{K}}_k\mathbf{d}$ or $\dot{\mathbf{C}}_c\dot{\mathbf{d}}$ arise merely because those matrices change with time.** Their time derivatives can enter energy rates or numerical sensitivities; they are not extra terms in the instantaneous force balance.

## fem-8 Galilean invariance of the new formulation

Consider a constant-velocity change of inertial observer,

$$\mathbf{x}^* = \mathbf{x} - \mathbf{V}t.$$

Using the same material labels and choosing the reference instant consistently,

$$\mathbf{u}^* = \mathbf{u} - \mathbf{V}t, \qquad \mathbf{v}^* = \mathbf{v} - \mathbf{V}, \qquad \ddot{\mathbf{u}}^* = \ddot{\mathbf{u}}.$$

Since $\mathbf{V}$ is spatially uniform,

$$\nabla_0\mathbf{u}^* = \nabla_0\mathbf{u}, \qquad \nabla_0\mathbf{v}^* = \nabla_0\mathbf{v}.$$

Therefore,

$$\boldsymbol{\epsilon}^* = \boldsymbol{\epsilon}, \qquad \dot{\boldsymbol{\epsilon}}^* = \dot{\boldsymbol{\epsilon}}.$$

For the same physical thermodynamic state,

$$\Phi_k^* = \Phi_k, \qquad \Phi_c^* = \Phi_c, \qquad T^* = T.$$

[p. 7]

If the constitutive equations use these invariant quantities,

$$\boldsymbol{\sigma}_0^* = \boldsymbol{\sigma}_0, \qquad \boldsymbol{\sigma}_{v,0}^* = \boldsymbol{\sigma}_{v,0}.$$

Thus every term in

$$\rho_0\ddot{\mathbf{u}} = \mathrm{Div}_0\left(g_k\boldsymbol{\sigma}_0 + g_c\boldsymbol{\sigma}_{v,0}\right) + \mathbf{b}_0$$

transforms consistently. **No term proportional to $\dot{\Phi}_c\mathbf{V}$ appears.**

The action gives the same result. Its boost difference is

$$\mathcal{L}^*_{\text{cons}} - \mathcal{L}_{\text{cons}} = -\rho_0\mathbf{V}\cdot\dot{\mathbf{u}} + \frac{1}{2}\rho_0|\mathbf{V}|^2,$$

which is

$$\frac{\partial}{\partial t}\left[-\rho_0\mathbf{V}\cdot\mathbf{u} + \frac{1}{2}\rho_0|\mathbf{V}|^2 t\right].$$

This is a boundary term in time. It does not change the mechanical Euler–Lagrange equation.

### The finite-element test

Let $\mathbf{r}_{\mathbf{V}}$ assign the same velocity $\mathbf{V}$ to every node. For shape functions that reproduce constant translations,

$$\mathbf{N}\mathbf{r}_{\mathbf{V}} = \mathbf{V}, \qquad \mathbf{B}\mathbf{r}_{\mathbf{V}} = \mathbf{0}.$$

Under the discrete boost,

$$\mathbf{d}^* = \mathbf{d} - t\mathbf{r}_{\mathbf{V}}, \qquad \dot{\mathbf{d}}^* = \dot{\mathbf{d}} - \mathbf{r}_{\mathbf{V}},$$

the strains and strain rates are unchanged. Hence the internal force vectors are unchanged. In the linear case,

$$\mathbf{K}_k\mathbf{r}_{\mathbf{V}} = \mathbf{0}, \qquad \mathbf{C}_c\mathbf{r}_{\mathbf{V}} = \mathbf{0}.$$

This is an especially useful implementation check: **internal material damping must not resist uniform rigid translation.**

Prescribed displacement histories, external fields, and environmental velocities must also be transformed. A boundary fixed in one observer's coordinates is generally moving in the boosted coordinates.

## fem-9 Mechanical energy loss and entropy generation

For the mechanical model above, define

$$E_{\text{mech}} = \int_{\Omega_0} \left[\frac{1}{2}\rho_0|\mathbf{v}|^2 + g_k W_0(\boldsymbol{\epsilon})\right] dV_0.$$

With time-independent pristine elastic properties and stationary prescribed-displacement boundaries, testing the weak form with $\mathbf{v}$ gives

$$\frac{dE_{\text{mech}}}{dt} = \mathcal{P}_{\text{ext}} - \int_{\Omega_0} \left[\boldsymbol{\sigma}_v : \dot{\boldsymbol{\epsilon}} + W_0\dot{\Phi}_k\right] dV_0.$$ (18)

Thus the modeled mechanical-energy loss is accounted for by the dissipative stress power and the structural energy-release contribution. **There is no term involving absolute translational kinetic energy multiplied by $\dot{\Phi}_c$.**

[p. 8]

To include thermal bookkeeping, one simple compatible extension is

$$U_0(\boldsymbol{\epsilon}, s, \Phi_k) = U_{\text{th},0}(s) + g_k W_0(\boldsymbol{\epsilon}),$$

$$\rho_0 T = \frac{\partial U_{\text{th},0}}{\partial s}.$$

This separable thermal energy is an **additional modeling choice for the rederived structural model**, not a claim that the original mechanical $W_0(\boldsymbol{\epsilon})$ already contained thermal storage. More general thermoelastic energies can be used consistently.

Applying the local first law gives

$$\rho_0 T\dot{s} = \boldsymbol{\sigma}_v : \dot{\boldsymbol{\epsilon}} + W_0\dot{\Phi}_k - \mathrm{Div}_0\,\mathbf{Q}_0 + \rho_0 r_0.$$ (19)

Here $\mathbf{Q}_0$ is reference heat flux and $r_0$ is heat supply per unit mass.

The reference-volume entropy-production density is then

$$\Sigma_0 = \frac{\boldsymbol{\sigma}_v : \dot{\boldsymbol{\epsilon}}}{T} + \frac{W_0\dot{\Phi}_k}{T} - \frac{\mathbf{Q}_0\cdot\nabla_0 T}{T^2}.$$ (20)

For positive temperature, nonnegative microscopic dissipation, $W_0\dot{\Phi}_k \ge 0$, and an admissible heat-flux law, $\Sigma_0 \ge 0$.

There is no $1/J$ here because every density is expressed **per reference volume**. The corresponding current-volume production is obtained by the appropriate volume conversion.

### Microscopic matching and TSI evolution

For the dissipative channel, require

$$\boldsymbol{\sigma}_{v,0} : \dot{\boldsymbol{\epsilon}} = T\Sigma^{\text{ref}}_{\text{micro},0},$$

so that

$$\Sigma_c = g_c\Sigma^{\text{ref}}_{\text{micro},0}.$$

This is the structural counterpart of the fluid paper's matching condition. It does not determine the full microscopic stress tensor from one scalar value; that tensor must come from the compatible microscopic calculation. [2, p. 5]

Using the accumulated-generated-entropy mapping already adopted in your manuscript,

$$\Phi_c = 1 - \exp\left(-\alpha s_{\text{gen},c}\right), \qquad \alpha = \frac{m_s}{R},$$

$$\dot{s}_{\text{gen},c} = \frac{\Sigma_c}{\rho_0},$$

gives

$$\dot{\Phi}_c = \frac{\alpha}{\rho_0}(1 - \Phi_c)^2 \Sigma^{\text{ref}}_{\text{micro},0}.$$ (21)

The square arises from the evolution chain rule and the physical-production weighting; it does not square the constitutive stress multiplier. Initial history and the structural source driving $\Phi_k$ must be supplied consistently, as in the fluid manuscript. [2, p. 6]

Because the production is based on strain rates and thermodynamic state, this evolution is also invariant under a uniform Galilean boost.

[p. 9]

## fem-10 A two-node element demonstrates the result

For a uniform one-dimensional bar element of length $L$, area $A$, density $\rho_0$, pristine modulus $E_0$, and microscopically determined linear rate coefficient $h_0$,

$$\sigma_{v,0} = h_0\dot{\epsilon}.$$

Assuming uniform TSI values within the element,

$$\mathbf{M}_e = \frac{\rho_0 AL}{6}\begin{bmatrix} 2 & 1 \\ 1 & 2 \end{bmatrix},$$

$$\mathbf{K}_{k,e} = \frac{g_k E_0 A}{L}\begin{bmatrix} 1 & -1 \\ -1 & 1 \end{bmatrix},$$

$$\mathbf{C}_{c,e} = \frac{g_c h_0 A}{L}\begin{bmatrix} 1 & -1 \\ -1 & 1 \end{bmatrix}.$$

The element equation is

$$\mathbf{M}_e\ddot{\mathbf{d}}_e + \mathbf{C}_{c,e}\dot{\mathbf{d}}_e + \mathbf{K}_{k,e}\mathbf{d}_e = \mathbf{f}_e.$$

Its dissipated power is

$$\dot{\mathbf{d}}_e^T\mathbf{C}_{c,e}\dot{\mathbf{d}}_e = \frac{g_c h_0 A}{L}(\dot{d}_2 - \dot{d}_1)^2.$$

It depends on the **difference in nodal velocities**, not on their common translational velocity. Adding the same constant velocity to both nodes leaves this power and the internal damping force unchanged.

This provides a direct element-level check of both nonnegative dissipation and Galilean invariance.

## fem-11 Friction against an external support requires relative velocity

The bulk formulation above describes internal material dissipation. A sliding block, contact interface, or body moving through an environment also requires the corresponding interaction force.

For an environment with velocity $\mathbf{v}_{\text{env}}$, use

$$\mathbf{w} = \mathbf{v} - \mathbf{v}_{\text{env}},$$

and a resisting force or traction determined by $\mathbf{w}$, with nonnegative interface dissipation.

Under a Galilean boost,

$$\mathbf{v}^* = \mathbf{v} - \mathbf{V}, \qquad \mathbf{v}^*_{\text{env}} = \mathbf{v}_{\text{env}} - \mathbf{V},$$

so

$$\mathbf{w}^* = \mathbf{w}.$$

Such a force can slow the body's center-of-mass motion while remaining Galilean invariant, because momentum is exchanged with the environment. Internal stress alone redistributes momentum; it cannot supply a net drag on an isolated body undergoing uniform translation.

[p. 10]

## fem-final Final result

The proposed replacement is

$$\mathcal{L}_{\text{cons}} = \frac{1}{2}\rho_0|\dot{\mathbf{u}}|^2 - (1 - \Phi_k)W_0(\boldsymbol{\epsilon}),$$

together with

$$\delta\mathcal{W}_{\text{diss}} = -\int_{\Omega_0} (1 - \Phi_c)\boldsymbol{\sigma}_{v,0} : \boldsymbol{\epsilon}(\delta\mathbf{u})\, dV_0.$$

These give

$$\mathbf{M}\ddot{\mathbf{d}} + \mathbf{f}_{\text{elastic}} + \mathbf{f}_{\text{diss}} = \mathbf{f}_{\text{ext}},$$

or, when the microscopic reference response is linear in strain rate,

$$\mathbf{M}\ddot{\mathbf{d}} + \mathbf{C}_c\dot{\mathbf{d}} + \mathbf{K}_k\mathbf{d} = \mathbf{f}_{\text{ext}}.$$

**This formulation is Galilean invariant for the stated small-strain constitutive class, with consistently transformed boundary conditions and external interactions.** It preserves the TSI-dependent energy and dissipative response while removing degradation of physical translational inertia. The remaining material-specific task is to calculate the reference dissipative stress and thermodynamic evolution—not to fit an artificial mass-proportional damping term.

## fem-refs References

[1] User-provided LaTeX manuscript, *Derivation of the Finite Element Weak Form based on Unified Mechanics Theory Laws from the Dynamic Euler–Lagrange Equation*, file FEA.txt. Revised small-strain structural formulation, Sections 1–4.

[2] User-provided manuscript, *Rigorous Lagrangian Derivation of the UMT Fluid Momentum and Thermodynamic Evolution Equations*, file Paper174-Cemal(20260930-192438).pdf. In particular, pp. 3–6: dissipative virtual work, energy balance, microscopic matching, and TSI evolution.

[3] External methodological source cited in the original response: arXiv preprint 1510.00792. https://arxiv.org/abs/1510.00792.
