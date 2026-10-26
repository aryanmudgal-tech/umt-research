# Chapter 4: Unified Mechanics Theory

Prof. Cemal Basaran's book on unified mechanics theory, Chapter 4 (3rd edition),
converted from his manuscript for the agent to read. Equations are LaTeX, with the
book's equation numbers. Figures are replaced by written descriptions, marked as
such: they describe what each figure shows and are not the author's words.

## 4.0 Introduction
[p. 1]

The term unified is used to describe the unification of the universal laws of motion of Newton and the laws of thermodynamics ab-initio level. As we discussed in earlier chapters, Newton’s laws do not account for energy loss or degradation. They govern only what happens to a system at the initial moment a load is applied to a brand-new structure. However, the laws of thermodynamics control what happens after the initial moment over time. Historically, continuum mechanics has been based solely on the laws of Newton, and phenomenological test data are fit to empirical models that are intended to satisfy the laws of thermodynamics, thereby introducing energy loss, dissipation, and degradation. In the next section, we will discuss earlier work on the use of thermodynamics in continuum mechanics.

## 4.1 Literature Review of Use of Thermodynamics in Continuum Mechanics

Efforts to unify Newtonian mechanics and thermodynamics have been attempted since the first formulation of the laws of thermodynamics. Because Newton’s laws do not account for energy dissipation and degradation, researchers have used various methods to incorporate energy dissipation into mechanics formulations to predict degradation, fracture, fatigue, and lifespan. Most of these efforts have been based on phenomenological curve-fitting methods, in which an empirical potential is used to curve-fit dissipation, failure, or degradation test data. There is no unifying theme among these models other than fitting a function to test data and using it alongside Newton’s laws. For the sake of completeness, we will summarize some of them. While we do not claim to include every effort, we will summarize the most well-known work in the field.

Lagrangian mechanics (1788) \[long before thermodynamic laws were written\] can be considered the first attempt to include non-conservative forces into Newton’s laws. Quoting from Haddad’s (2017) seminal work on the literature review of thermodynamics, “In an attempt to generalize classical thermodynamics to non-equilibrium thermodynamics, Onsager \[1931, 1932\] developed reciprocity theorems for irreversible processes based on the concept of a local equilibrium that can be described in terms of state variables that are predicated on linear approximations of thermodynamic equilibrium variables. Onsager’s theorem pertains to the thermodynamics of linear systems, wherein a symmetric reciprocal relation applies between forces and fluxes.

In particular, the force exerted by the thermal gradient causes a flow or flux of matter in thermo-diffusion. Conversely, a concentration gradient causes a heat flow, an effect that has been experimentally verified for linear transport processes involving thermo-diffusion, thermo-electric, and thermo-magnetic effects. Classical irreversible thermodynamics, as originally developed by Onsager, characterizes the rate of entropy production in irreversible processes as the sum of the products of fluxes and their associated forces, postulating a linear relationship between fluxes and forces. The thermodynamic fluxes in the Onsager formulation include the effects of heat conduction, the flow of matter (i.e., diffusion), mechanical dissipation (i.e., viscosity), and chemical reactions. This thermodynamic theory, however, is only correct for near thermodynamic equilibrium processes wherein a local and linear instantaneous relation between the fluxes and forces holds.”

Building on Onsager’s classical irreversible thermodynamic theory, Prigogine (1955, 1961, 1968) developed a thermodynamic theory of dissipative non-equilibrium structures. This theory involves kinetics that describe the behavior of systems far from thermodynamic equilibrium. Prigogine’s thermodynamics lacks the thermodynamic fundamental equation function of the system, and hence, his concept of entropy for a system away from \[thermodynamic\] equilibrium does not have a total differential. Furthermore, Prigogine’s characterization of dissipative structures is predicated on a linear expansion of the entropy function about a particular \[thermodynamic\] equilibrium, and hence, is limited to the neighborhood of the \[thermodynamic\] equilibrium. This is a severe restriction on the applicability of this theory. In addition, his entropy cannot be calculated nor determined, Prigogine (1971, 1977).” Haddad (2017)

[p. 2]
“Prigogine’s work (1954, 1955, 1957, 1961, 1971, 1971, 1977) on dissipative structures and their role in thermodynamic systems far from equilibrium won him the Nobel Prize in Chemistry in 1977. In engineering mechanics, it is assumed that most of our problems are near thermodynamic equilibrium. Therefore, Prigogine’s work is important to understand. Quoting from Prigogine’s own Wikipedia webpage, “Prigogine proved that dissipation of energy in chemical systems results in the emergence of new structures due to internal self-organization. \[In the previous sentence, if we replace “chemical” with “mechanical”, it still holds. Prigogine (1955) drew connections between dissipative structures and the Rayleigh-Bénard instability and the [Turing mechanism](https://en.wikipedia.org/wiki/Turing_pattern). Turing's (1952) mechanism describes how patterns in nature, such as stripes and spots, can arise naturally from a homogeneous, uniform state. Rayleigh-Bénard instability is a type of natural convection, occurring in a plane horizontal layer of fluid heated from below, in which the fluid develops a regular pattern of convection cells known as Bénard cells, Getling (1998), Koschmieder (1993).

“Prigogine’s dissipative structure theory led to pioneering research in self-organizing systems, as well as philosophical inquiries into the formation of complexity on biological entities and the quest for a creative and irreversible role of time in the natural sciences. Prigogine's formal concept of self-organization was also used as a "complementary bridge" between General Systems Theory and thermodynamics, conciliating the cloudiness of some important systems theory concepts with scientific rigor. “Definitions of self-organization and general systems theory are described as “self-organization,”, also called (in the social sciences) spontaneous order, is a process where some form of overall order arises from local interactions between parts of an initially “disordered” system. The term “disorder” here defines the initial state. The process can be spontaneous when sufficient energy is available, and does not need control by any external agent. It is often triggered by random fluctuations, amplified by positive feedback. The resulting organization is wholly decentralized, distributed across all the components of the system \[e.g., cooling molten metal yields a solid polycrystal metal\]. As such, the organization is typically robust and able to survive or self-repair substantial perturbations. Chaos theory describes self-organization as islands of predictability in a sea of chaotic unpredictability. General systems theory is the interdisciplinary study of systems. A system is a cohesive conglomeration of interrelated and interdependent parts, whether natural or fabricated. Every system is delineated by its spatial and temporal boundaries, surrounded and influenced by its environment, described by its structure, purpose, or nature, and expressed in its functioning. In terms of its effects, a system can be more than the sum of its parts if it expresses synergy or emergent behavior. Changing one part of the system usually affects other parts and the system as a whole, with predictable patterns of behavior. For self-learning, self-adaptive systems, growth and adaptation depend on how well the system is adjusted to its environment. Some systems function primarily to support other systems by aiding their maintenance and preventing failure. The goal of systems theory is systematically discovering a system's dynamics, constraints, and conditions and elucidating principles (purpose, measure, methods, tools, etc.) that can be discerned and applied to systems at every level of nesting, and in every field for achieving optimized equifinality, Beven, (2006)”. Again, quoting from Wikipedia to define, “equifinality” which is the principle that in open systems a given end state can be reached by many potential means. Also means that a goal can be reached in many ways. The same final state may be achieved via many different loading paths. However, in closed systems, a direct cause-and-effect relationship exists between the initial condition and the final state. Biological and social systems are open systems; however, they operate quite differently”. Simply, the idea of equifinality implies that the same results may be achieved with different initial conditions and in many ways.

[p. 3]
Entropy has also been used beyond the positive sciences. The seminal paper on the topic was published by Jaynes (1957), who proved that statistical mechanics, based on Boltzmann’s entropy formulation, could be generalized to information theory, independent of experimental verification. Jaynes (1957), using von-Neumann –Shannon's definition of entropy as a measure of uncertainty represented by a probability distribution, showed that entropy becomes a primitive concept more fundamental than energy. Jaynes (1957) also proved that thermodynamic entropy is identical to the information-theory entropy of the probability distribution except for the presence of Boltzmann’s constant.

Valanis (1971) established the irreversibility and the existence of entropy as a state function in the Newtonian mechanics formulation. Valanis (1971) proved this for reversible and irreversible systems and processes, regardless of the constitutive equations of the system. He postulated that, in the case of a reversible system, entropy is a function of the deformation gradients (strains) and temperature; in the case of an irreversible system, it is also a function of *n* internal variables that describe the system's irreversibility. Valanis (1971) based his proof of the existence of entropy as a consequence of the integrability of the differential form of the first law using an extended form of the Caratheodory conjecture, to the effect that in the neighborhood of a thermodynamic state, there exist other states, which are not accessible by processes, which are reversible and adiabatic. Valanis (1971) proposed the endochronic plasticity theory, which addresses the plastic response of materials using memory integrals expressed in terms of memory kernels. The formulation of this theory is based on thermodynamic concepts and provides a unified point of view for describing the elastic-plastic behavior of materials, since it places no requirement for a yield surface or a “loading function” to distinguish between loading and unloading. A key ingredient of the theory is that the deformation history is defined with respect to a deformation memory scale called intrinsic time. In the original version of the endochronic theory, proposed by Valanis (1971), the intrinsic time was defined as the path length in the total strain space. The so-called endochronic theory violates the second law of thermodynamics and leads to constitutive relations, which characterize inherently unstable materials Rivlin, (1981). Aiming to correct this deficiency, a new version of the endochronic theory was developed by Valanis and Komkov (1980) in which the intrinsic time was defined as the path length in the plastic strain space.

Rice (1971) used an internal-variable thermodynamic formalism to describe microstructural rearrangements and characterize metal plasticity. Rice (1971) postulated that the theoretical foundations of constitutive relations at finite strain for metals exhibiting inelasticity arise from specific microscale structural rearrangements, such as dislocation motion in plastically deforming metals. Rice (1971) is a generalization of his earlier work by Kestin and Rice (1970), where it is assumed that each microstructural arrangement proceeds at a rate governed by its associated thermodynamic force. This work established the framework for time-dependent inelastic behavior in terms of a flow potential and reduced to statements about the normality of the plastic strain increment with respect to the yield surface in the time-independent case. Rice's (1971) formulation assumes inelastic deformation under macroscopically homogeneous strain and temperature as a sequence of constrained equilibrium states. Using equilibrium thermodynamic formalism and thermodynamic potentials, Rice (1971) relates changes in the local structural rearrangements to corresponding changes in the macroscopic stress or strain states. However, Rice (1971) assumes that a discrete set of scalar internal variables characterizes the state of internal rearrangement. Each internal variable characterizes a specific structural rearrangement. Unfortunately, this classification does not satisfy the second law of thermodynamics. According to the second law of thermodynamics, not the individual internal variables like stress or strain, but only the fundamental relation \[entropy generation rate\] determines the new structural rearrangement. Rice (1971) also assumes that if various equilibrium states are considered, each corresponding to the same set of values for the thermodynamic internal variables, then neighboring states are related by the usual laws of thermo-elasticity. This latter assumption also violates the second law of thermodynamics, because even thermoelastic deformation leads to irreversible entropy generation. The easiest way to explain this is fatigue under elastic loading or molecular dynamics simulations under elastic loading. According to the traditional thermo-elasticity assumption, if there is no inelastic deformation, thermodynamic internal state variables do not change. As a result, materials could never fatigue under elastic loading. Of course, this violates the second law of thermodynamics, because there is no reversible thermodynamic process in metals or nature in general.

[p. 4]
Rice (1971) postulates that “if neighboring constrained equilibrium states corresponding to different sets of internal variables are considered, we must write, \[using his variables without adopting our notation\]

$V^{0}S:\delta E - f_{\alpha}\delta\xi_{\alpha} + \theta\delta(V^{0}\eta$) =$\ \delta(V^{0}u)$ (4.1)

In the formulation, V<sup>0</sup> denotes volume at some reference state at a temperature $\theta_{0}$, S is Kirchhoff stress (symmetric), δE is the increment of macroscopic Lagrange (or material) strain tensor, $f_{\alpha}$ defines thermodynamic forces ($f_{1},\ f_{2},\ \ldots.f_{n}$ acting on internal variables, $\delta\xi_{\alpha}$ set of (total number is unspecified as $n$) thermodynamic internal state variables that characterize the state of internal rearrangement, $\theta$ is temperature, $\delta(V^{0}\eta$) is the increment of entropy and $\delta(V^{0}u)$ is the increment of internal energy. This is the most important equation in Rice's (1971) theoretical framework. The rest of the theoretical framework is based on this equation. This equation ultimately leads to the definition of a yield surface as a potential, the most important ingredient in the theory of incremental plasticity. Unfortunately, in this equation given by Rice (1971), there is no relation between entropy and thermodynamic forces ($f_{1},\ f_{2},\ \ldots.f_{n}$ ) acting on internal variables in the formulation. Derivatives of these forces with respect to entropy are considered zero. As a result, in practice, defining these thermodynamic forces and internal variables becomes a trial-and-error process (or even art). This point was also emphasized in Chapter 3 when we discussed thermodynamic potential. Because of this problem, the yield surface is an empirical function with different coefficients for different materials, loading paths, temperatures, strain rates, and length scales or geometries. Of course, it is possible to come up with a different yield surface for the same material, using different constants. Therefore, it would be more accurate to call these thermodynamic forces pseudo-thermodynamic forces. Since they are empirical, many are not directly related to the laws of thermodynamics. While Rice (1971) interprets, $f_{\alpha}\delta\xi_{\alpha}$ as the work of increments of internal variables, in practice when we obtain a yield surface from experiments many of our exponents, or “material constants” have no physical meaning to justify as an internal thermodynamic variable. Because two different scientists can have significantly different numbers of constants to define a yield surface for the same material. Our argument becomes clearer in the following formulation by Rice (1971)

Free energy $\phi$ and its Legendre transform $\psi$ (complementary energy) are given by the following relations

``` math
\phi = \phi(E,\theta,\ \xi) = u - \theta\eta
```

$\psi = \psi(S,\theta,\xi) = E:\frac{\partial\phi}{\partial E} - \phi = E:\frac{\partial\phi}{\partial E} - u + \theta\eta$ (4.2)

[p. 5]
Based on definitions given in Eq. (4.2) and assuming that entropy is constant, the variation of complementary energy can be written as,

$\delta\psi = E:\delta S + \frac{1}{V^{0}}f_{\alpha}\delta\xi_{\alpha} + \eta\delta\theta$ (4.3)

Of course, in real life, when a variation is applied, in addition to stress $\delta S$ internal variables $\delta\xi_{\alpha}$ and temperature $\delta\theta$ , and entropy will, of course, change. Nevertheless, here the entropy change is assumed to be zero, $\theta\delta\eta = 0$. If the internal variables $\delta\xi_{\alpha} = 0$ are also constant, Rice (1971) derives the thermo-elastic constitutive equation based on Newtonian Mechanics, where it is assumed that no elastic deformation can generate entropy and all derivatives with respect to entropy are zero

> $E = \frac{\partial\psi(S,\ \theta,\ \xi)}{\partial S}$ And $S = \frac{\partial\phi(E,\ \theta,\ \xi)}{\partial E}$ (4.4)

The thermodynamic forces associated with internal variables are defined by

> $f_{\alpha} = V^{0}\frac{\partial\psi(S,\theta,\xi)}{\partial{\xi_{\alpha}}_{}} = - V^{0}\frac{\partial\phi(E,\theta,\xi)}{\partial\xi_{\alpha}}$ (4.5)

Using Maxwell's relations, which are a set of equations derivable from the symmetry of second derivatives of potentials. Rice (1971) arrives at

> $\frac{\partial E(S,\theta,\xi)}{\partial\xi_{\alpha}} = \frac{1}{V^{0}}\frac{\partial f_{\alpha}(S,\theta,\xi)}{\partial S}$ (4.6)

Equation (4.6) serves as the central equation in the rest of Rice (1971) in the development of the theoretical foundations of inelastic constitutive theory. A flow potential for the inelastic strain rate is proposed by postulating that at any given temperature and pattern of internal rearrangement within the material, the rate at which any specific structural rearrangement occurs is fully determined by the thermodynamic forces. The concept, used by Rice (1971), is identical to the basis of the unified mechanics theory, in which pseudo-dynamic forces are replaced by the material's thermodynamic fundamental equation. It is assumed that any specific microstructural configuration can be fully determined by the thermodynamic force associated with that microstructural rearrangement, as follows

${\dot{\xi}}_{\beta}is\ \ a\ function\ of\ f_{\beta},\ \theta,\ \xi\ (for\ \beta = 1,2,\ldots,\ n)$ (4.7)

Rice (1971) further postulates that the current temperature and pattern of internal microstructural rearrangement may enter the kinetic equations as parameters, but the influence of the macroscopic stress state on a given microstructural rearrangement appears only through the dependence of the associated force on stress. The author acknowledges that this is not the most general class of kinetic equations; however, it does represent conventional metal plasticity behavior, in which the associated shear stress governs slip on a crystallographic plane or at a discrete dislocation. Based on Newtonian mechanics, it is assumed that the force on a given segment of the dislocation line governs its motion. Rice (1971) recast the kinematic equations in an integral form as follows,

${\dot{\xi}}_{\beta} = \frac{\partial}{\partial f_{\beta}}\int_{0}^{f}{{\dot{\xi}}_{\alpha}(f,\theta,\xi)\ df_{\alpha}}$ (4.8)

[p. 6]
Where the integral is carried out at fixed values of $\theta$ and $\xi$ and defines a point function since each term in the integrand is an exact differential. Rice (1971) further postulates that thermodynamic forces may be viewed as functions of the macroscopic stress,$S$, temperature $\theta,\$and internal variables $\xi$ and then defines a function

$\Omega(S,\ \theta,\xi) = \frac{1}{V^{0}}\int_{0}^{f}{{\dot{\xi}}_{\alpha}(f,\theta,\xi)\ df_{\alpha}}$ (4.9)

The stress derivative of this function is given by

$\frac{\partial\Omega(S,\ \theta,\xi)}{\partial S} = \frac{1}{V^{0}}{\dot{\xi}}_{\alpha}(f,\theta,\xi)\frac{\partial f_{\alpha}(S,\theta,\ \xi)}{\partial S}$ (4.10)

Rice (1971) elegantly shows that the right-hand side of this equation is equal to the inelastic strain rate in the following way,

Let $\delta E$ be the difference (variation) in strain between the neighboring constrained equilibrium states, differing by $\delta S,\ \ \delta\theta,\ \ \delta\xi.\ \$It is assumed that the variations in the internal variables correspond to variations in the macroscopic strain. An inelastic or plastic portion $(\delta E)^{p}$ of the strain difference is defined as that part which would result from the change in internal variables if stress and temperature were held fixed:

$(\delta E)^{p} = \frac{\partial E(S,\theta,\xi)}{\partial\xi_{\alpha}}\delta\xi_{\alpha} = \frac{1}{V^{0}}\frac{\partial f_{\alpha}(S,\theta,\xi)}{\partial S}\delta\xi_{\alpha}$ (4.11)

Similarly, an elastic (or thermo-elastic) portion $(\delta E)^{e}$is defined as that which would result from the change in stress and temperature, if the other internal variables were held fixed. As a result, the following relations can be written

$\delta E = (\delta E)^{e} + (\delta E)^{p}$ (4.12)

From the complementary energy, we can write

$(\delta E)^{e} = \frac{\partial^{2}\psi}{\partial S\partial S}:\delta S + \frac{\partial^{2}\psi}{\partial S\partial\theta}\delta\theta$ (4.13)

Based on the viewpoint of the classical theory of irreversible processes, e.g., De Groot and Mazur (1962), Rice (1971) assumes that macroscopically homogeneous deformation processes may be suitably approximated as the sequence of constrained thermodynamic equilibrium states, each fully characterized by values for $E,\ \theta,\ \xi$ at the corresponding instant. As a result, Rice (1971) assumes that all the preceding relations are valid during this process. Thus, the following relations can be written:

$\dot{E} = \left( \dot{E} \right)^{e} + \left( \dot{E} \right)^{p}$ (4.14)

$\left( \dot{E} \right)^{p} = \frac{1}{V^{0}}\frac{\partial f_{\alpha}(S,\theta,\xi)}{\partial S}\delta{\dot{\xi}}_{\alpha}$ (4.15)

An analogous expression for the elastic portion can be written from Eq. (4.13).

[p. 7]
Therefore, $\Omega$ is called a flow potential (or more commonly known as a yield surface). According to the normality rule, the inelastic portion of the strain-rate vector is normal to the surface of constant flow potential in stress space.

$\left( \dot{E} \right)^{p} = \frac{\partial\Omega(S,\ \theta,\xi)}{\partial S}\ \ \ \$(4.16)

Rice (1971) defines thermodynamic restrictions on the formulation in the following way. Following the earlier stated assumption that material is taken from one constrained thermodynamic equilibrium state to another by an irreversible process extending from time t<sup>1</sup> to t<sup>2</sup>. Then the first and second laws of thermodynamics in classical form dealing exclusively with the comparison of constrained equilibrium states, are given by

$\int_{t^{1}}^{t^{2}}{\left\{ \int_{A}^{}{T \bullet \dot{z}\ dA + \int_{A}^{}{qdA}} \right\} dt = V^{0}\left\lbrack u^{2} - u^{1} \right\rbrack}$ (4.17)

$\int_{t^{1}}^{t^{2}}{\left\{ \int_{A}^{}{(q/\theta)dA} \right\} dt \leq V^{0}\left\lbrack \eta^{2} - \eta^{1} \right\rbrack}$ (4.18)

Where T is the surface stress vector (traction), q is the heat supplied to the surface per unit area (positive inward), $\dot{z}$ is the deformation rate, $u$ is the internal energy and $\eta$ is the entropy. The time integral from t<sup>1</sup> to t<sup>2</sup> follows the irreversible process. It is important to note that elastic deformation here is considered a reversible process; hence, fatigue under elastic stresses is not possible. Alternatively, it is assumed that during a molecular dynamics simulation under elastic loading, atoms return to their original lattice site. Building on earlier work by Kestin and Rice (1970), and following the classical approach to irreversible processes for a macroscopically homogeneous system with internal variables, Rice (1971) views all actual processes as sequences of constrained equilibrium states. The work of surface stresses can be written in terms of internal stresses and strains as $V^{0}S:\dot{E}$ for the constrained equilibrium states, and the temperature is assumed uniform in the material. Then the first and second laws of equilibrium thermodynamics can be generalized for any actual homogeneous process as follows

$S:\dot{\dot{E} + Q = \dot{u}}$

$Q = \frac{1}{V^{0}}\int_{A}^{}{q\ dA \leq \theta\dot{\eta}\ }$ (4.19)

Where Q is the total heat supply rate per unit reference volume. Rice (1971) further defines entropy generation rate due to internal variables and conjugate thermodynamic forces as

$\sigma = \frac{1}{\theta V^{0}}f_{\alpha}{\dot{\xi}}_{\alpha} \geq 0$ (4.20)

Then, Rice (1971) defines the total change in entropy as the summation of $Q$, the total heat supply rate per unit reference volume plus the entropy generation due to internal variables and thermodynamic forces as

$Q + \theta\sigma = \theta\dot{\eta}$ (4.21)

[p. 8]
$Q$ is defined as positive inward, in Rice's (1971) formulation, which we are quoting without modification. It is assumed that heat entering from outside does not increase the irreversible entropy generation. On the other hand, heat generated in the system and dissipating outward leads to irreversible entropy generation.

The second law requires that the non-negative work rate of associated forces on internal variables is given by

${\dot{\xi}}_{\alpha}\frac{\partial\phi(E,\theta,\ \xi)}{\partial\xi_{\alpha}}\  \geq 0$ (4.22)

Remember in Eq. (5) $f_{\alpha}$ was defined as

$f_{\alpha} = - V^{0}\frac{\partial\phi(E,\theta,\xi)}{\partial\xi_{\alpha}}$ (4.23)

Rice (1971) concludes “That is, the rates of internal arrangement occurring during a process must be such that the free energy would decrease if strain and temperature were held fixed at current values.”

In Newtonian mechanics, Eqs. (4.22), and (4.23) are primarily used to require that the flow potential must be convex and have a smooth surface, but are not included in Newton’s universal laws to degrade the energy or material. Degradation is imposed by an empirical formulation that uses damage potential derived from experimental data. Dissipation is imposed by an empirical constant, like damping, or by an empirical function.

Later Rice (1977) derived thermodynamic restrictions on the quasi-static growth or healing of Griffith cracks. However, as presented, they were nothing beyond global restrictions on the detailed molecular kinetics of crack growth. Therefore, there was no attempt to integrate these restrictions into Newton’s universal laws of motion. Other work by Rice (1977) on the use of thermodynamics in the theory of plasticity and fracture mechanics was based on or a derivative of his work discussed here.

Bazant (1972) used thermodynamics to model the mechanics of interfaces in concrete structures, proposing a thermodynamically consistent formulation of interacting continua with surfaces based on surface thermodynamics. Creep, shrinkage, delayed thermal dilation, and their interactions with adsorbed water layers confined between two solid adsorbent surfaces were accounted for in the formulation.

Kijalbaev and Chudnovsky (1970), and Chudnovsky (1973, 1984) proposed a probabilistic model of the fracture process, unifying the phenomenological study of long-term strength degradation of materials, fracture mechanics, and a statistical approach to fracture mechanics. Chudnovsky (1984) used irreversible thermodynamics to model the deterministic side of the failure phenomenon and stochastic calculus to account for the failure mechanisms controlled by “chance”, particularly the random roughness of fracture surfaces. Kijalbaev and Chudnovsky (1970), and Chudnovsky (1973, 1984) derived the entropy production for an elastic medium with damage. Citing Swalin (1972) on the invariance of the entropy jump during a phase transition with respect to stresses and temperature, Chudnovsky (1973) hypothesized that the entropy jump invariance can be used to predict the local failure. The author proposed pairing of a phenomenological critical damage parameter and entropy jump, ∆S, requirement as a local failure criterion. It is important to point out that Chudnovsky proposed calculating entropy generation in a fracture mechanics problem for all mechanisms, damage, translation, rotation isotropic expansion, and distortion of the active crack zone.

Klamecki (1980a, b, 1984) proposed an entropy-based model of plastic deformation energy dissipation in sliding. In the entropy production rate, the author included both microstructural changes and internal heat generation. This is the first paper in the literature we could find where a partial derivative of entropy was taken with respect to internal energy, microstructure-generated entropy, surface area, and mass. As a result, Klamecki (1980a, 1984) postulated that the temperature component of internal energy, $U$, microstructural energy, $G$, surface energy, and chemical potential are represented in entropy calculations, and defined entropy $S$ by

$S = S(U,\ G,\ A,\ M)$ (4.24)

$dS = \frac{\partial S}{\partial U}dU + \frac{\partial S}{\partial G}dG + \frac{\partial S}{\partial A}dA + \frac{\partial S}{\partial M}dM$ (4.25)

And

$T\ dS = dU + \phi dG + \gamma dA + \mu dM$ (4.26)

[p. 9]
\[Note: In the derivation of Eq. (4.26) Klamecki assumes $U = ST$\]. Where the temperature, internal energy, microstructural energy, surface energy, and chemical potential are represented by $T,\ U,\ \phi,\ \gamma,\ and\ \mu\$ respectively. Klamecki (1980, 1984) defined the conservation of energy by

$dU = \delta Q + \delta W$ (4.27)

Where $Q$ represents heat and $W$ represents mechanical work. $\delta$ Is used to imply the equation is for a process \[variation\]. Work, $W$, is assumed to be due to plastic deformation only, and then taken as stress multiplied by plastic strain. The heat, $Q$, has two components, one is assumed to be due to internal heat generation, $R$, in the system, and the other one heat flows into the system due to the temperature gradient. As a result, internal energy can be written as

$dU = K_{i}(\nabla T)_{i} + R + M\rho^{- 1}\tau_{ij}d\varepsilon_{ij}$ (4.28)

Where $K$ is the thermal conductivity, $\rho\$ is the mass density. Substituting internal energy given by Eq. (4.28) in Eq. (4.26) leads to

$TdS = K_{i}(\nabla T)_{i} + R + M\rho^{- 1}\tau_{ij}\ d\varepsilon_{ij} + \phi\ dG + \gamma\ dA + \mu\ dM$ (4.29)

As Klamecki (1984) points out, this definition of entropy is very valuable since it contains, or may be further generalized to contain, all the energy dissipation mechanisms in sliding bodies. Of course, there is nothing in the equation that limits it to siding bodies only. Klamecki (1984) speculated that there are three regimes of system behavior that are of interest when the intent is to describe changes in the system using entropy generation. At thermodynamic equilibrium, the system entropy is at maximum, and the change in entropy with time is zero. When the system is not in equilibrium due to a continual supply of energy, it can be near or far from equilibrium. Klamecki (1984) asserted that the processes occurring in nonequilibrium states could be analyzed by studying entropy production in the system. The entropy created in the system is given by

$TdS = R + M\rho^{- 1}\tau_{ij}d\varepsilon_{ij} + \phi dG + \gamma dA + \mu dM$ (4.30)

These terms have the general form of a thermodynamic force $F$, multiplied by a corresponding flux, $J$. Then, entropy production can be expressed using the Onsager relation

$S = \ \sum_{i = 1}^{n}{F_{i}{\ J}_{i}}$ (4.31)

[p. 10]
Where$\ n$ is the number of internal entropy generation mechanisms. Entropy production rate is defined by,

$\dot{S} = \frac{dS}{dt} = \sum_{i = 1}^{n}\left( F_{i}\frac{dJ_{i}}{dt} + J_{i}\frac{dF_{i}}{dt} \right)$ (4.32)

Here, Klamecki \[1984\] postulates that the first term in the summation represents the entropy generation rate far from the equilibrium state where the thermodynamic force does not change over time. The second term represents the entropy generation near equilibrium. As a result, the summation can be summarized as follows

$\dot{S} = {\dot{S}}_{J} + {\dot{S}}_{F}$ (4.33)

In near equilibrium, the entropy production rate ${\dot{S}}_{F}$ will continuously get smaller, according to the second law of thermodynamics. Thermodynamic forces change in such a way that a stationary state of the minimum rate of entropy generation results in equilibrium, as stipulated by the second law of thermodynamics.

``` math
{\dot{S}}_{F} = 0\ \ \ \ \ \ \ \ \ \ \ \ \ \ \ \ \ \ \ \ \ \ \ \ \ (4.34)
```

Klamecki (1984) attributes this principle, Eq. (4.33), to Glansdorff and Prigogine (1971). As stated by Klamecki (1984) far from the thermodynamic equilibrium, no widely accepted entropy production evolution criterion has been formulated so far. Laws of thermodynamics are valid around equilibrium points only. Since in engineering mechanics most of our problems are around equilibrium points and solved as a sequence of constrained equilibrium points, not having laws governing far from equilibrium is not a concern.

Evans et al (1993), proposed the fluctuation theorem (FT). A laboratory experiment that verified the validity of the FT was carried out in 2002. Where a plastic bead was pulled through a solution by a laser. Fluctuations in the velocity were recorded that were opposite to what the second law of thermodynamics would dictate for macroscopic systems. Wang et al (2002), Chalmers(2016), Gerstner (2002), Sears and Evans (2004).

The fluctuation theorem does not state or prove that the second law of thermodynamics is wrong or invalid. The second law of thermodynamics is valid for macroscopic systems at equilibrium or near equilibrium. Rivas and Martin-Delgado (2017) have also encountered a partial violation of the second law of thermodynamics in a quantum system known as the Hofstadter lattice. Ostoja-Starzewski (2016), Ostoja-Starzewski and Raghavan (2016) proved violations of the second law are relevant as the length and/or time scales become very small. The second law then needs to be replaced by the fluctuation theorem, and mathematically, the irreversible entropy is a sub-martingale. As indicated above, these are far from thermodynamic equilibrium states. This partial violation has no place within the framework of classical thermodynamics because it is a spontaneous event that does not affect the laws of thermodynamics at the macroscale in equilibrium or near-equilibrium states.

Klamecki (1984) summarized these concepts in a very simple figure. The author postulates that entropy production is a function of $l$ thermodynamic variables and so can be represented by a surface in $(l + 1)$ dimensional space. For ease of plotting, only two variables are used in Fig. 4.1. The thermodynamic equilibrium exists at the state of maximum entropy and zero entropy generation rate and is represented by point E in Fig. 4.1. Equilibrium point E is the global minimum at the very bottom of the bowl. At this state, the thermodynamic driving forces (Variables 1 and 2) are zero, meaning there are no net flows, and entropy generation is precisely zero. The system is entirely stable. If the system is maintained in a non-equilibrium state by supplying energy to it, two processes are usually considered. Near equilibrium, the system will evolve from its initial state A to state B at the minimum rate of entropy generation. Near-Equilibrium (Points A & B): Located just slightly up the curve, the driving forces are weak. In this regime, the system's flows (like heat or mass transfer) are typically linearly proportional to the forces. The system naturally seeks to slide down the gradient back to minimize entropy production and reach equilibrium. If the system is far from equilibrium, it may move from its initial state of C to state D, but at present, no description of this state or the process in terms of entropy production is available in the literature. The only accepted governing principle is energy conservation for systems far from equilibrium. Far-from-Equilibrium (Point D): Located high up on the surface, the system is subjected to strong, intense gradients. Entropy generation is significant, and the simple linear relationships break down. This is where systems can exhibit highly complex, non-linear dynamics, chaotic behavior, or form highly organized "dissipative structures.”

> *Figure 4.1, described in words (a description written from the figure, not the author's text; values read off the plot are approximate):* A three-dimensional sketch of a bowl-shaped (paraboloid) surface. The vertical axis is entropy generation; the two horizontal axes are thermodynamic variable 1 and thermodynamic variable 2. The bottom of the bowl, at the origin, is point E, the equilibrium state, where entropy generation is lowest. Point B lies low on the vertical axis just above E (near equilibrium) and point D lies higher up the vertical axis (far from equilibrium). Dashed curves along the bowl's surface lead from point A on the bowl wall to B, and from point C, higher on the wall, to D. A straight line tangent to the bowl at E is drawn in the horizontal plane.

[p. 11]
**Figure 4.1** Graphical representation of entropy generation associated with system states at equilibrium (state E), near equilibrium (state B), and far from equilibrium (state D) as a function of thermodynamic state variables 1 and 2. After Klamecki \[1984\]

Whaley (1983) proposed a model for fatigue crack nucleation that uses irreversible thermodynamics to quantify damage caused by plastic strain. Whaley's (1983) model is based on the hypothesis that entropy gain, resulting from dynamic irreversible plastic strain, is a material constant, and that plastic strain can be used as a parameter in an empirical curve-fit to fatigue test data to simulate the fatigue behavior of metals. Whales (1983) also postulated that structural damage by fatigue could be quantified by a single material parameter, the critical entropy threshold of fracture. Whaley (1983) postulated that the critical entropy threshold of fracture is therefore related to the irreversible part of the fracture energy. The critical entropy threshold of static fracture is a random variable, and the variability can be quantified by a confidence interval. According to Whaley (1983), the confidence interval for the entropy threshold just comes from the variance of the plastic strain. It is noteworthy that Whaley (1983) assumed that only plastic strain generates irreversible entropy; of course, that is not accurate. Using plastic strain alone as a metric violates the second law: if there is no increase in plastic strain while loading at the same stress level, there will be no entropy generation according to this model.

[p. 12]
Naderi et al. (2010) experimentally demonstrated that the total cumulative entropy generation is constant at the time of failure and independent of sample geometry, load, and loading frequency. They named this critical entropy value Fatigue Fracture Entropy (FFE). Figure 2 shows experimental fatigue fracture entropy invariance with respect to geometry and loading frequency. Total accumulated entropy of metals, undergoing repeated cyclic load as it reaches the point of fracture, is a constant value, independent of load amplitude, geometry, size of the specimen, frequency, and stress state; Naderi et al (2010) experimentally validated the invariance of fatigue fracture entropy with respect to loading path and displacement loading amplitude for Al 6061-T6 samples.

> *Figure 4.2, described in words (a description written from the figure, not the author's text; values read off the plot are approximate):* A scatter plot of fatigue fracture entropy (vertical axis, MJ m^-3 K^-1, from 0 to 5) against the number of cycles to failure (horizontal axis, logarithmic, from about 5 x 10^2 to 2 x 10^4). About thirty test points, drawn with different symbols (filled and open circles, stars, diamonds and triangles) for the different tests, all lie in a narrow band between about 3.7 and 4.3 MJ m^-3 K^-1, with no trend with the number of cycles: while the lives range from about 700 to about 12,000 cycles, the entropy at fracture stays at roughly 4 MJ m^-3 K^-1.

**Figure 4.2** Fatigue fracture entropy versus the number of cycles to failure for different bending fatigue tests of Al 6061-T6 with different specimen thickness, frequencies, and displacement amplitudes. Fatigue fracture entropy remains at roughly 4MJm<sup>-3</sup>K<sup>-1,</sup> regardless of thickness, load, and frequency. Displacement amplitude varied from 25mm to 50 mm. Filled circle, thickness =6.35 mm, f =10 Hz; filled diamond, thickness=3.00 mm, f =10 Hz; filled star, thickness=4.82 mm,f =10 Hz; unfilled circle, thickness=6.35 mm, f =6.5 Hz; unfilled triangle, thickness=4.82 mm,f =12.5 Hz; unfilled star, thickness=6.35 mm, f =6.5 Hz; unfilled diamond, thickness=6.35 mm, f =12.5 Hz. After Naderi et al \[2010\]

In Fig. 4.2, fracture fatigue entropy remains at about 4 MJm<sup>−3</sup> K<sup>−1</sup> for both tension-compression and bending fatigue. Displacement amplitude is varied from 25 mm to 50 mm. A filled square represents tension-compression; a filled circle represents bending; a filled star represents torsion data.

Amiri and Khonsari (2012) and Jang and Khonsari (2018) also conducted extensive experiments to show that fatigue fracture entropy remains constant regardless of loading conditions, loading frequency, or sample geometry. Their samples were AISI 1018 carbon steel and Al 7075-T6. Liakat and Khonsari (2015), measured fatigue fracture entropy of un-notched and V-notched specimens. They observed that fatigue fracture entropy remains constant.

Imanian and Modarres (2015, 2018) and Yun and Modarres (2019) experimentally demonstrated the use of entropy as a degradation metric. The authors discussed the entropic characterization of the corrosion-fatigue degradation mechanism. They proposed an entropy-based damage prognostics and health management technique for the integrity assessment and remaining useful life prediction of 7075-T651 aluminum specimens. Their experimental validations demonstrated that using entropy as a thermodynamic state function for damage characterization is an effective way to handle uncertainties in endurance thresholds for life prediction. The authors also derived the thermodynamic fundamental equation for corrosion fatigue.

Imanian and Modarres (2015, 2018) and Yun and Modarres (2019) also performed experiments in which multiple entropy-generation mechanisms contributed to the damage evolution of the corrosion-fatigue total entropy under different loading conditions. They measured the cumulative final value of fracture corrosion-fatigue entropy. The final entropy value is between 0.7 JMM<sup>−3</sup> K<sup>−1</sup> and 1.5 MJm<sup>−3</sup> K<sup>−1</sup>. The authors observed that there is a narrow band of distribution of entropy to failure data points \[fracture entropies\], irrespective of loading condition. They concluded that entropy could quantify the uncertainties associated with microstate variabilities. Furthermore, they stated that it reveals the independence of entropy to the loading condition (i.e., failure path). Fracture entropy’s narrow distribution band can be attributed to uncertainties, such as instrumental measurement errors, the validity of the assumptions used in the entropy evaluation, weak control over the experimental, operational, and environmental conditions, and human error.

[p. 13]
Sosnovskiy and Sherbakov (2015, 2016) postulated a generalized theory of evolution based on the concept of tribo-fatigue entropy. The essence of the proposed approach is that tribo-fatigue entropy is determined by the degradation of a system under thermodynamic-mechanical effects, causing a change in state. Sosnovskiy and Sherbakov (2016) derived a general framework for the law of increasing entropy. They also provided extensive experimental validation of the theory they called “mechanothermodynamics”. They stated, “It is shown that mechanothermodynamics—a generalized physical discipline - is possible by constructing a bridge between Newtonian mechanics and thermodynamics. The entropy is the bridge between thermodynamics to mechanics”. The first and second principles of mechanothermodynamics were presented. They formulated the foundation of the general theory of degradation evolution of mechano-thermodynamic systems for

• Energy theory of limiting states,

• Energy theory of damage,

• Foundations of the theory of electrochemical damage.

They provided the mathematical fundamentals of the theory of interaction between damage caused by loads of different natures (mechanical, thermal, etc.). The authors proposed a single function for the critical damage (limiting) state of metals and polymeric materials operating in different conditions. The analysis of 136 laboratory experiment results showed that logarithmic function is fundamental: it is valid for low, average, and high-strength pure metals, alloys, and polymers over a wide range of temperatures of medium (from helium temperature to 0.8 TS, where TS is the material melting temperature) and mechanical stresses (up to the strength limit for single static loading) while the fatigue life was of the order of 10<sup>6</sup>–10<sup>8</sup> cycles.

Mechanothermodynamics uses the same idea as the unified mechanics theory to unify Newtonian mechanics and thermodynamics. That is, using entropy as a bridge between Newtonian mechanics and thermodynamics, first published in Basaran and Yan (1998). Sosnovskiy and Sherbakov (2015, 2016) used an empirical logarithmic function to fit the experimental evolution of degradation. It is unclear why they do not use the Boltzmann equation, since their logarithmic function can be obtained directly from it. The term tribo-fatigue-entropy in their work refers to entropy generation in tribology \[which is the focus of their research\] and the fatigue process. They surmise that if an analogy between light and strain energy is justified, then the strain energy absorption law may be like Bouguer’s light absorption law. This law, which is also exponential, forms the basis for their empirical formulation of the degradation function.

[p. 14]
Haddad (2017) published probably one of the most comprehensive reviews of the history of thermodynamics from its classical to its postmodern forms. Haddad et al. (2005) and Haddad (2019) also provided a general systems theory framework for thermodynamics, which attempts to harmonize thermodynamics with classical Newtonian mechanics. The main idea used by Haddad (2109) to unify mechanics and thermodynamics is attributed to Basaran and Yan (1998). Haddad stated, “The dynamical system's notion of entropy proposed by Haddad (2005, 2019, Basaran and Yan (1998), Basaran and Nie (2004), Sosnovskiy and Sherbakov (2016), involving an analytical description of an objective property of matter, can potentially offer a conceptual advantage over the subjective quantum expressions for entropy proposed in the literature (e.g., Daróczy entropy, Hartley entropy, Rényi entropy, von Neumann entropy, infinite-norm entropy) involving a measure of information. An even more important benefit of the dynamical systems representation of thermodynamics is the potential for developing a unified classical and quantum theory that encompasses both mechanics and thermodynamics without the need for statistical (subjective or informational) probabilities.”

Cuadras et al (2015) proposed a method to characterize electrical resistor damage based on entropy measurements. They postulated that irreversible entropy and the rate at which it is generated are more convenient parameters than resistance for describing damage, because they are essentially positive under the second law of thermodynamics, whereas resistance may increase or decrease depending on the degradation mechanism. They tested commercial resistors to characterize the damage induced by power surges. Resistors were biased with constant and pulsed voltage signals, resulting in power dissipation in the range of 4–8 W, well above the nominal 0.25 W required to initiate failure. Entropy was inferred from the evolution of added power and temperature. They studied the relationship between resistance, entropy, and damage. They stated that the power surge dissipates into heat (Joule effect) and damages the resistor. They observed a correlation between the entropy generation rate and resistor failure. Cuadras et all (2015) concluded that damage could be conveniently assessed from irreversible entropy generation. Cuadras (2016) proposed a method to monitor the aging and damage of capacitors based on their irreversible entropy generation rate (Fig. 4.3). The authors overstressed several electrolytic capacitors ranging from 33 to 100 mF and monitored their entropy generation rate. A strong relationship between capacitor degradation and entropy generation rate was observed. Therefore, they proposed a threshold entropy generation rate as an indicator of capacitor time-to-failure. This magnitude is related to both capacitor parameters and a damage indicator such as entropy. They validated the model as a function of capacitance, geometry, and rated voltage. Moreover, they identified different failure modes, such as heating, electrolyte dry-up, and gasification, from the dependence of the entropy generation rate on temperature.

> *Figure 4.3, described in words (a description written from the figure, not the author's text; values read off the plot are approximate):* A plot of a capacitor's entropy generation rate, S_rate (vertical axis, W/K, from 0 to 0.100), against time t (horizontal axis, seconds, from 0 to 50) for five applied voltages: 20 V (black squares), 25 V (red circles), 30 V (green triangles), 35 V (blue inverted triangles) and 40 V (cyan diamonds). At 20 V the rate stays essentially zero throughout. At 25 V it rises from about 0.017 W/K to a peak of about 0.035 W/K near 8 s, then falls steadily to near zero by 50 s. At 30, 35 and 40 V it starts high (about 0.067, 0.079 and 0.079 W/K) and then drops to zero: at about 12 s for 35 V, about 17 s for 30 V and about 25 s for 40 V. An inset plots power P (W, from 0 to 4) against temperature T (K, from 280 to 380): the points rise slowly from about 300 K, then steeply, and loop back at the top near 370 K, with arrows labelled S_rate.

[p. 15]
**Figure 4 3**. Capacitor Entropy generation rate versus time (seconds) for different voltage levels. After Cuadras (2016)

Cuadras et al. (2017) proposed a method to assess the degradation and aging of light-emitting diodes (LEDs) based on an irreversible entropy generation rate. Researchers degraded several LEDs and monitored their entropy generation rate in accelerated tests. They compared the thermoelectric results with the evolution of optical emission during degradation. They found a strong relationship between aging and the entropy generation rate because both are related to device parameters and optical performance. They proposed a threshold for the entropy generation rate as a reliable indicator of LED end-of-life damage, thereby avoiding the need for optical measurements to assess optical aging. The method is far more physics-based and goes beyond the typical empirical statistical models found in the literature that rely on curve-fitting to test data for lifetime prediction. Cuadras et al. (2017) tested different LED colors and electrical stresses to validate the electrical LED model and analyzed the devices' degradation mechanisms.

Z. Chen and Z. Suo (2026) proposed a thermodynamic framework for fracture in polymer networks that bridges macroscopic thermodynamics and microscopic polymer chemistry to explain how soft materials—such as elastomers, hydrogels, and composites—resist tearing and fatigue. The authors reframed fracture mechanics by idealizing localized irreversibility. As a crack grows, it coevolves across three spatial regions: an elastic background that supplies the thermodynamic driving force (the energy release rate, $G$), a highly localized irreversible zone at the crack tip where bonds break and dissipate energy (reduction in free energy associated with crack growth per unit area, $G_{**}$), and a trailing wake of scars (excess free energy, $G_{*}$). Crack growth occurs when the driving force equals the crack resistance: $G = G_{*} + G_{**}$. The spatial extent of the irreversible zone is quantified by the fractocohesive length (toughness divided by the work of fracture, $G_{c/}W_{c}$ ), a fundamental material length scale that governs a material's sensitivity to pre-existing flaws

There has been significant interest in using entropy generation rate as a damage metric to predict degradation, fracture, and fatigue life prediction, such as Basaran and Chandaroy (2002); Basaran and Tang (2002); Basaran et al. (2003, 2005, 2008, 2008b); Tang and Basaran (2003); Gomez and Basaran (2005, 2006); Lin and Basaran (2005); Gomez et al. (2006); Li et al. (2008); Li and Basaran (2009); Gunel and Basaran (2010, 2011a, b); Basaran and Lin (2007a, b, 2008); Basaran and Nie (2007); Bin Jamal et al. (2020); Sherbakov and Sosnovskiy (2010); Sosnovskiy (1987, 1999, 2004, 2005, 2007, 2009); Sosnovskiy and Sherbakov (2012, 2017, 2019); Temfack and Basaran (2015); Wang and Yao (2019); Yao and Basaran (2012, 2013a, b, c); Yun and Modarres (2019); Wang and Yao (2017), Guo et al. (2018), Zhang et al. (2018), Wang et al. (2019), and Osara and Bryant (2019a, b). Young and Subbarayan (2019a, b) and Suhir (2019) used the Boltzmann-Arrhenius-Zhurkov equation to predict the time-to-failure evolution, which is essentially based on Basaran and Yan's (1998) concept. Suhir advocated using the Boltzmann equation independent of entropy and Newtonian mechanics. Unfortunately, this approach reduces to using the Boltzmann distribution merely as an evolution function for an empirical model curve fit to test data. Hsiao and Liang \[2018\] developed a sensor that monitors entropy generation in real time and provides real-time information on system aging and predictions for further estimating the failure of electrical or mechanical systems.

[p. 16]
Since, the publication of the first edition of the book, many papers have been published using the unified mechanics theory, such as Bin Jamal, N. et al \[2020, 2021a, b, c, 2022, 2025\], Lee, H. W. and Basaran, C. \[2022\], Lee et al \[2022, 2022a, b, 2023\], Pressman P. \[2026\], Tiwari R. V. \[2026\], Noushad, B. J, and Michel, A. \[2026\], Kumar et al \[2021\], Lambadi et al \[2021\]

We do not claim to have included a comprehensive survey of the literature on the topic; however, we tried to give a brief historical perspective of the effort.

## 4.2 Laws of Unified Mechanics Theory

Laws of unified mechanics theory are not new laws of nature. They are the unification of the existing laws of Newton and thermodynamics at the ab-initio level.

The first law of thermodynamics is also known as the law of conservation of energy. Newton’s first law concerns a state in which the sum of all externally applied forces is zero. Newton's first law of motion can be summarized as “An object at rest stays at rest, and an object in motion stays in motion with the same speed and the same direction unless acted upon by an unbalanced force”. Newton's first law of motion, also known as the law of inertia, is exemplified by pulling the tablecloth swiftly from the table while leaving all cups and plates in place due to their inertia.

The first law is intended for a system with no dissipative or unbalanced forces acting on the system. Therefore, we will start by enumerating the laws of unified mechanics with the second law.

## 4.2.1 Second Law of Unified Mechanics Theory

The second law of unified mechanics theory is the ab-initio level unification of the second law of Newton and the second law of thermodynamics in Boltzmann's formulation. The following laws are derived in the UMT space-time-TSI coordinate system. The following second law can be easily derived from the conservation-of-momentum equation in the UMT coordinate system.

“The change of momentum of a body is proportional to the impulse impressed on the body and happens along the straight line on which that impulse is impressed. Degradation of the input impulse takes place according to the second law of thermodynamics. The rate of degradation of impulse is directly proportional to the entropy generation rate in the system along the path chosen. The entropy generation rate of the system can be mapped onto a linearly independent non-dimensional axis called the Thermodynamic State Index (TSI), which can have coordinate values only between zero and one (Fig. 4.4). The thermodynamic state index, Φ, is the normalized non-dimensional form of the second law of thermodynamics in Boltzmann entropy formulation. As a result, unification of the second laws in the Space-Time-TSI coordinate system, in the Newtonian sense, can be given by,

$(1 - \Phi)\ F\ dt\  = \ mdv$ (4.35)

[p. 17]
The second law of the unified mechanics theory, Eq. (4.35), can also be derived from the conservation of energy equation in the Space-Time-TSI coordinate system.

Generalizing Eq. (4.35) for $n$ number of diverse sources of impulse, damping, and dissipation acting on the body \[i.e., mechanical, magnetic, electric, chemical, radiation, etc.\], including both conservative and non-conservative, then the second law of the unified mechanics theory becomes

$\sum_{i}^{n}{\int_{}^{}\left\lbrack (1 - \Phi)Fdt\  \right\rbrack_{i}} = mdv$ (4.36)

Combining the second law of Newton with the second law of thermodynamics requires modifying the Newtonian space-time coordinate system. A new axis must be added to define the thermodynamic state. As a result, the motion of any particle in the universe can be defined only in a five-dimensional space that has five linearly independent axes. None of these axes can represent the information of the other axes. As a result, derivatives with respect to the entropy axis are non-zero.

> *Figure 4.4, described in words (a description written from the figure, not the author's text; values read off the plot are approximate):* A five-axis coordinate system drawn from a common origin 0: the three spatial axes X, Y and Z, a fourth axis labelled Time, and a fifth axis labelled Thermodynamic State Index (TSI). On the Time axis two points are marked: '5 years old', near the origin, with a cartoon of a child, and '100 years old', further along, with a cartoon of an old man. On the TSI axis a point is marked 0.999 and labelled '5 years old with Stage 4 cancer', and the child's cartoon there is set equal ('=') to the old man's cartoon. The figure makes the point that the time coordinate does not locate the thermodynamic state: a five-year-old at a TSI of 0.999 is as near the end as a hundred-year-old, so the TSI needs an axis of its own.

Fig. 4.4. The five-axis coordinate system in unified mechanics theory

The thermodynamic state index is the normalized form of the second law of thermodynamics as given by the Boltzmann entropy formulation. Derivation of the $(1 - \Phi)$ term is provided in the following section. The additional axis, the Thermodynamics State Index (TSI), is necessary to locate the thermodynamic state of a particle. Space-time coordinates of a point can be defined by Newton’s universal laws of motion. However, the thermodynamic state index axis coordinate cannot be defined by a space-time coordinate system. We find it necessary to give the following example. Let us assume there is a 5-year-old boy in Istanbul and a 100-year-old man in New York. Using the space-time Cartesian coordinate system, we can define their location by $x,y,z$ coordinates and their age on the time axis. However, this does not give any information about their thermodynamic state. Let us assume that a 5-year-old boy has a terminal illness and is expected to die in a few days, and a 100-year-old is expected to die in a few days. This information cannot be represented in a space-time coordinate system. However, on the TSI axis, both persons will be at $\Phi = 0.999$ coordinate.

[p. 18]
Another example is, if a soccer ball is given an initial acceleration with a kick, $F$, it will have an initial acceleration of $a = \frac{F}{m}.$ But eventually, it will come to a stop. Let’s assume the ball was stationary initially in the terrain profile shown in Figure 4.6. Depending on the path it follows, it will come to a stop at one of the valleys. The amplitude and direction of the initial acceleration of the ball are governed by Newton's second law, and the slowing down process of the ball is governed by the laws of thermodynamics, which is represented by ($1 - \Phi$) term.

## 4.2.2 Third Law of Unified Mechanics Theory

Based on the Work-Energy Theorem and Conservative Forces, we can define the reaction as the first derivative of potential energy. Hence, we can state that

To every action, there is always an equal reaction. The initial reaction of a body in response to an action will change over time as the stiffness of the reacting system degrades according to the second law of thermodynamics and its thermodynamic fundamental equation. In the Space-Time-TSI coordinate system, the reaction will be governed by the third law of the unified mechanics theory, given by

$F_{12} = \ F_{21} = \frac{dU_{21}}{du_{21}} = \ \frac{d}{du_{21}}\ \left\lbrack {\frac{1}{2}k}_{21}\lbrack 1 - \Phi\rbrack u_{21}^{2} \right\rbrack$ (4.37)

Where, $U_{21}\$ is the strain energy of the reacting member, and $u_{21}$is the displacement in the reacting member, $k_{21}$ is the stiffness of the reacting member, and $\Phi$ is the Thermodynamic State Index of the spring stiffness.

For problems where $\frac{d\Phi}{du_{21}}\$ can be assumed to be negligible in each increment, then we can write the following simplified form of the third law

$F_{12} = F_{21} = \lbrack k_{21}(1 - \Phi)\rbrack \cdot u_{21}$ (4.38)

It is noteworthy that the third law of the unified mechanics theory includes both Hooke’s law (1678) and Newton’s third law (1687).

## 4.3 Evolution of Thermodynamic State Index $\left( \mathbf{\Phi} \right)$

Materials, under externally applied loading (i.e., mechanical, thermal, electrical, chemical, etc.), change their thermodynamic state. This process will follow the laws of thermodynamics. Simply put, the first law of thermodynamics will govern the conservation of energy, and the second law of thermodynamics will govern the entropy generation rate according to the thermodynamic fundamental equation of the system. The evolution of entropy \[disorder\] in the system is given by Boltzmann’s entropy equation. When the entropy is maximum, and the entropy generation rate is zero for a closed and isolated system, the change in thermodynamic state index will come to a stop.

While the author of this book and many others have extensively proven the validity of Boltzmann’s equation in solids over the last 30+ years, Boltzmann’s (1877) original work and its interpretation of disorder were misinterpreted until recently as being applicable only to gases. Recently, there has been a great deal of interest in translating Boltzmann’s original papers into English. One recent such paper is by Sharp and Matschinsky (2015). We find it essential to include the full translation in this section. It is important to point out that Sharp and Matschinsky (2015) also state that “**what Boltzmann wrote on these subjects is rarely quoted directly, his methods are not fully appreciated, and key concepts have been misinterpreted.”** The following section about Boltzmann’s work is a direct quotation from Sharp and Matschinsky (2015)

[p. 19]
“The translation provided here is for Boltzmann (1877). The previous work of Maxwell and Boltzmann was based on the mechanical laws of motion and the particle interactions of gases. However, Boltzmann's work is much more general. His formulation requires only that particles can exchange kinetic energy; it does not specify the mechanism. As Boltzmann predicted in the final sentences of this paper, his approach applied to not just gases, but liquids and solids of any composition. Indeed, the Boltzmann distribution has also passed almost unchanged into the quantum world.”

Boltzmann established the theoretical basis for statistical mechanics. Boltzmann used three levels of hierarchy to describe the processes. At the highest level, there is the macro-state, where the thermodynamic state variables such as temperature and pressure can be observed directly. The second level in the hierarchy is where the energy or velocity components of each molecule can be specified. He calls this \[ energy or momentum of particles\] **Komplexion**, which Sharp and Matschinky (2015) translate as complexion. Finally, there is the third level at which the number of molecules with each of its energy level, velocity, and their \[spatial\] position is specified. Here Boltzmann does not make any assumptions about the type \[or the state\] of the molecules, (Boltzmann’s $w_{0},w_{1}$, *etc.*) Boltzmann calls a particular set of $w$-values a Zustandeverteilung translated as a “state distribution” or “distribution of states.” It is important to point out, as discussed by Sharp and Matschinsky (2015), that a microstate is divided into two separate hierarchies in Boltzmann’s formulation, both complexion and state distribution. “Boltzmann then uses permutation mathematics to determine the distribution of states, which he denotes by $p$”. “Boltzmann then shows how to find the distribution of states ($w_{0}^{\max\ },w_{1}^{\max\ },\cdots$) with the largest number of complexions $p^{\max\ }$ subject to constraints on the temperature and number of molecules. Boltzmann’s postulate is that ($w_{0}^{\ \max},w_{1}^{\ \max},\ldots$) is the most probable state distribution and that this corresponds to thermal equilibrium”. Although Boltzmann introduces discrete energy levels in Section I of his paper as a convenience and considers them \[discrete energy levels\] unphysical. In Section II he shows that there is no material difference compared to using continuous energy levels.

The statistical mechanics' formulation of entropy is presented in Section V of Boltzmann (1877). “Boltzmann shows that the statistical mechanics quantity he denotes by $\Omega$ (multiplied by 2/3) is equal to the thermodynamic quantity entropy $(S)$ as defined by Clausius, with an additive constant. Boltzmann called, $\Omega$, the permutabilities translated here literally as “permutability measure”. Boltzmann defines the permutability measure $\Omega$ as follows: A state distribution is specified by the number of molecules having velocity components within some small interval $u$ and $u + du$, $v$ and $v + dv$, $w$ and $w + dw$ for every $u,v$ and $w$ velocity values in the $- \infty,\ \  + \infty$ range, and having \[spatial\] position coordinates in each small volume ($x,\ x + dx),\ (y + ,y + dy),\ (z,\ z + dz)$ ranging over the total volume $V$. For each state distribution, there are several possible complexions. \[Combination of molecules with a certain level of energy or velocity\]. One state distribution has the most complexions and, therefore, is the most probable. $\Omega$ Is given by the \[natural\] logarithm of the number of complexions for that state with the most complexions.”

“Boltzmann (1877) also clearly demonstrates that these are two distinct contributions to entropy generation, one arising from the distribution of heat (kinetic energy of atoms) and the distribution in space of atoms or molecules.” In the initial effort to understand the nature of entropy, Carnot, Clausius, Maxwell, Kelvin, and others focused almost entirely on the contribution from heat only. “Boltzmann unified the entropy due to thermal aspects with spatial distribution entropy into one statistical mechanics formulation.” Boltzmann also discovered the third fundamental contribution to entropy, namely radiation by deriving the Stefan-Boltzmann Law (1884).

[p. 20]
“Careful reading of Boltzmann (1877) is enlightening about some apparent paradoxes subsequently encountered in the development of statistical mechanics.” Unfortunately, many terms in Boltzmann’s equations and their derivation have been misinterpreted in many physics textbooks. “First, the variable, $\Omega$, is not the logarithm of a probability.” That would be obtained by dividing the number of complexions $p$ for a given state distribution, by the total number of complexions, $J$. Boltzmann gives this a different symbol, $w$ from the first letter of the German word for probability, \[wahrscheinlichkeit\], but he does not use it. Confusingly, Planck later chose to write Boltzmann’s equation for entropy as Planck (1901).

$S = k{ln\ }w + constant$ (4.39)

$k$ is Boltzmann’s constant, $w$ is the probability that the system will exist in the state it is in relative to all the possible states it could be in, Halliday & Resnick (1966). On the other hand, in most thermodynamics textbooks, Boltzmann’s equation is given by

$S = k{ln\ }\Omega$ (4.40)

Where $k$ is the Boltzmann constant and $\Omega$ is the number of microstates corresponding to a given state under the macroscopic constraints (Callen \[1985\]; De Hoff \[1993\]).

Sharp and Matschinsky (2015) point out that Boltzmann’s $Permutabilit\ddot{a}tmass$ (measure of permutability) method for counting possible microstates, there is no need for a posteriori division by $N!$ “to correct” the derivation using the “somewhat mystical arguments of Gibbs and Planck”. Ehrenfest \[1921\], van Kampen \[1984\], Jaynes \[1992\], and Swendsen \[2006\] have pointed out that the correct counting of microstates $\widetilde{a}$ la Boltzmann precludes the need for the spurious indistinguishability term $(/N!)$. “This fact has been ignored in most textbooks.”

Translation by Sharp and Matchinsky (2015) also clarifies one very important point about Boltzmann’s derivation regarding non-equilibrium states.” $\ln\Omega\$ is not the logarithm of the volume in **momentum-coordinates** phase space occupied by the system \[C.B. Please note that **Boltzmann here refers to a 5-dimensional space, the 5<sup>th</sup> axis being momentum**\]. Boltzmann notes, using Liouville’s theorem, that $dV$ \[differential volume in momentum-coordinate phase space\] remains constant in time, and so it cannot describe the entropy increase upon approach to the equilibrium that Boltzmann was so concerned with. He thus avoids, at the outset, the considerable difficulty Gibbs had in accounting for changes in entropy over time. Boltzmann gave us, for the first time, a definition of entropy applicable to every state (distribution) at equilibrium or not. “Then the entropy of the initial and final states is not defined, but one can still calculate the quantity which we have called the permutability measure.” By extension, every complexion can then be assigned an entropy, using the permutability measure of the state distribution to which that complexion belongs, Leibowitz (1993), opening the door to the statistical mechanics of non-equilibrium states and irreversible processes.“. Sharp and Matchinsky (2015)

Boltzmann’s work has historically been misinterpreted, assumed to apply only to gases, and ignored in the field of continuum mechanics. Therefore, we feel compelled to include his original paper in this book. The following section is the English translation of Boltzmann (1877) by Sharp and Matschinsky (2015) in its entirety.

[p. 21]
## 4.3.1 On the Relationship Between the Second Fundamental Theorem of The Mechanical Theory of Heat and Probability Calculations Regarding the Conditions For Thermal Equilibrium, By Ludwig Boltzmann \[1877\]

The relationship between the second fundamental theorem \[i.e., the second law of thermodynamics\] and calculations of probability became clear for the first time when I demonstrated that the theorem’s analytical proof is only possible based on probability calculations. (I refer to my publication “Analytical proof of the second fundamental theorem of the mechanical theory of heat derived from the laws of equilibrium for kinetic energy” Wien. Ber. 63, p 8 reprinted ass Wiss. Abhand. Vol I, reprint 20, pp 295 and my “Remarks about several problems in the mechanical theory of heat” 3rd paragraph, Wiss. Abhand, Vol II reprint 39.) \[Boltzmann refers to thermodynamics by the term “The mechanical theory of heat”\]. \[Wiss. Abhand refers to Boltzmann’s collected works\]. This relationship is also confirmed by demonstrating that an exact proof of the fundamental theorem of the equilibrium of heat is most easily obtained if one demonstrates that a certain quantity, which I wish to define again as E- has to decrease as a result of the exchange of kinetic energy among the gaseous molecules and therefore reaching its minimum value for the state of the equilibrium of heat. (Compare my “Additional studies about the equilibrium of heat among gaseous molecules” Wiss. Abhand, vol I, reprint 22, p 316). The relationship between the second fundamental theorem and the laws of the equilibrium of heat is made even more compelling in light of the developments in the second paragraph of my “Remarks about several problems of the mechanical theory of heat”. There, I mentioned for the first time the possibility of a unique way of calculating the equilibrium of heat using the following formulation. “It is clear that every single uniform state distribution that establishes itself after a certain time, given a defined initial state, is equally as probable as every single non-uniform state distribution. Comparable to the situation in-game of Lotto \[a board game\] where every single quintet is as improbable as the quintet 12345. The higher probability that the state distribution becomes uniform with time arises only because there are far more uniform than non-uniform state distributions. Furthermore: “It is even possible to calculate the probabilities from the relationships of the number of different state distributions. This approach would perhaps lead to an interesting method for the calculation of the equilibrium of heat”. It is thereby indicated that it is possible to calculate the state of the equilibrium of heat by finding the probability of the different possible states of the system. The initial state in most cases is bound to be highly improbable, and from it, the system will always rapidly approach a more probable state until it finally reaches the most probable state, i.e., that of the heat equilibrium. If we apply this to the second basic theorem \[i.e., the second law of thermodynamics\], we will be able to identify that quantity which is usually called entropy with the probability of the particular state. Let’s assume a system of bodies that are in a state of isolation with no interaction with other bodies e.g., one body with higher and one body with lower temperature and one so-called intermediate body which accomplishes the heat transfer between the two bodies; or choosing another example by assuming a vessel with absolutely even and rigid walls one half of which is filled with the air of low temperature and pressure whereas the other half is filled with the air of high temperature and pressure. The hypothetical system of particles is assumed to have a certain state at time zero. Through the interaction between the particles, the state is changed. According to the second fundamental theorem, this change must take place in such a way that the total entropy of the particles increases. This means according to our present interpretation that nothing changes except that the probability of the overall state for all particles will get larger and larger. The system of particles always changes from an improbable state to a probable state. It will become clear later what this means. After the publication of my last treatise regarding this topic, the same idea was taken up and developed further by Mr. Oskar Emil Meyer totally independent of me. \[Die Kinetische Theorie der Gase, Breslau 1877, Seite 262\]. He attempts to interpret, in the described manner, the equations of my continued studies concerning the equilibrium of heat particles. However, the line of reasoning of Mr. Meyer remained entirely unclear to me and I will return to my concerns with his approach on page 172 (Wiss. Abhand Vol. II).

[p. 22]
We have to take a different approach because it is our main purpose not to limit our discussion to thermal equilibrium but to explore the relationship of this probabilistic formulation to the second theorem of the mechanical theory of heat. We want first to solve the problem which I referred to above and already defined in my “Remarks on some problems of the mechanical theory of heat” \[Wiss. Abhand, reprint 39\] namely to calculate the probability of state distributions from the number of different distributions. We want first to treat as simple a case as possible, namely a gas of rigid elastic spherical molecules trapped in a container with absolutely elastic walls. (Which interact with central forces only within a certain small distance, but not otherwise, the latter assumption, which includes the former as a special case, does not change the calculations in the least). Even in this case, the application of probability theory is not easy. The number of molecules is not infinite, in a mathematical sense, yet the number of velocities each molecule is capable of is effectively infinite. Given this last condition, the calculations are very difficult; to facilitate understanding, I will, as in earlier work, consider a limiting case.

Kinetic Energy Has Discrete Values

We assume initially, that each molecule is only capable of assuming a finite number of velocities, such as

$0,\ \ \frac{1}{q},\ \ \frac{2}{q},\ \ \frac{3}{q},\ \ \cdots\frac{p}{q}$ (4.41)

Where $p$ and $q$ are arbitrary finite numbers. Upon colliding, two molecules may exchange velocities, but after the collision, both molecules still have one of the above velocities, namely,

\[The fact that Boltzmann allows the exchange of energy between molecules automatically makes his formulation general, i.e., irrespective of the state of matter gas, liquid, or solid\]

$0,\mspace{6mu} or\mspace{6mu}\frac{1}{q},\mspace{6mu} or\mspace{6mu}\frac{2}{q},\mspace{6mu} etc\mspace{6mu} till\mspace{6mu}\frac{p}{q}$ (4.42)

This assumption does not correspond to any realistic mechanical model, but it is easier to handle mathematically and the actual problem to be solved is re-established by letting $p$ and $q$ go to infinity.

Even if at first sight, this seems a very abstract way of treating the problem, it rapidly leads to the desired objective, and when you consider that in nature all infinities are \[nothing\] but limiting cases one assumes each molecule can behave in this fashion only in the limiting case where each molecule can assume more and more values of the velocity.

To continue, however, we will consider the kinetic energy, rather than the velocity of the molecules. Each molecule can have only a finite number of values for its kinetic energy. As a further simplification, we assume that the kinetic energies of each molecule form an arithmetic progression, such as the following:

$0,\ \ \epsilon,\ \ 2\epsilon,\ \ 3\epsilon,\ldots,p\epsilon$ (4.43)

[p. 23]
We call $P$ the largest possible value of the kinetic energy, $p\epsilon$. Before impact, each of the two colliding molecules shall have a kinetic energy of

$0,\ or\ \epsilon,\ \ or\ 2\epsilon,\ \ etc.\ p\epsilon$ (4.44)

This means that after the collision, each molecule still has one of the above values of kinetic energy. The number of molecules in the vessel is $n$. If we know how many of these $n$ molecules have a kinetic energy of zero, how many have a kinetic energy of $\epsilon,$ and so on, then we know the kinetic energy distribution. If at the beginning there is some state distribution among the gas molecules, this will in general be changed by the collisions. The laws governing this change have already been the subject of my previous investigations. But right way, I note that this is not my intention here, instead, I want to establish the probability of state distribution, regardless of how it is created, or more specifically, I want to find all possible combinations of the $(p + 1)$ kinetic energy values allowed to each of the $n$ molecules and then establish how many of these combinations correspond to each state distribution. \[The term “state distribution” is better translated/interpreted as the distribution of states into English. However, I am keeping the original translation. Because the term refers to what Boltzmann refers to as complexion, which is the distribution of \[discrete\] kinetic energies of molecules\]. The latter number $\lbrack(p + 1)$\] then determines the likelihood of the relevant state distribution, as I have already stated in my published “Remarks about several problems in the mechanical theory of heat” (Wiss. Abhand. Vol II, reprint 39, p 121).

As a preliminary, we will use a simpler schematic approach to the problem, instead of the exact case. Suppose we have $n$ molecules. Each of them can have kinetic energy

$0,\ \epsilon,\ \ 2\epsilon,\ \ 3\epsilon,\ldots,p\epsilon$ (4.45)

and suppose these energies are distributed in all possible ways among the $n$ molecules, such that the total energy is a constant, e.g., $\lambda\epsilon = L$. Any such distribution, in which the first molecule may have a kinetic energy of e.g., $2\epsilon$, the second may have $6\epsilon$, and so on, up to the last molecule, we call a complexion and so that each individual complexion can be easily enumerated. We write them in sequence (for convenience we divide through by $\epsilon$), specifying the kinetic energy of each molecule. We seek the number $P$ of complexions where $w_{0}$ \[number of\] molecules have kinetic energy $0,{\ w}_{1}$ molecules have kinetic energy $\epsilon$, $w_{2}$ have kinetic energy $2\epsilon$, up to the $w_{p}$ which have kinetic energy $p\varepsilon$. We said, earlier, that given how many molecules have kinetic energy 0, how many have kinetic energy $\epsilon$, *etc.* this distribution among the molecules specifies the number of $P$ of complexions for that distribution, in other words, it determines the likelihood of that state distribution. Dividing the number $P$ by the number of all possible complexions, we get the probability of the state distribution. \[Boltzmann never performs this division. It is done later by Planck (1901)\]

Since the distribution of states does not determine kinetic energies exactly, the goal is to describe the state distribution by writing as many zeros as molecules with zero kinetic energy ($w_{0}$), $w_{1}$ ones for those with kinetic energy $\epsilon$ *etc.* All these zeros, ones, *etc.* are the elements defining the state distribution. It is now immediately clear that the number $P$ for each state distribution is the same as the number of permutations of which the elements of the state distribution are capable and that is why the number $P$ is the desired measure of the permutability of the corresponding distribution of states. Once we have specified every possible complexion, we have also all possible state distributions, the latter differing from the former only by immaterial permutations of molecular labels. All those complexions which contain the same number of zeros, the same numbers of ones, *etc.*, differing from each other merely by different arrangements of elements, will result in the same state distribution, the number of complexions forming the same state distribution, and which we have denoted by $P$, must be equal to the number of permutations which the elements of the state distribution are capable of. To give a simple numerical example, take $n = 7$ ,$\lambda = 7$ $p = 7$ so $L = 7\epsilon$,$\ P = 7\epsilon$. With seven molecules, there are eight possible values for the kinetic energy $0,\epsilon,2\epsilon,3\epsilon,4\epsilon,5\epsilon,6\epsilon,7\epsilon$ to distribute in any possible way such that the total kinetic energy = $\ 7\epsilon$. There are then 15 possible state distributions. We enumerate each of them in the above manner, producing the numbers listed in the second column of the following table of state distributions. The numbers in the first column label the different state distributions.

**Table 4.1 Possible permutations for different states**

| *P*             | *P*              | *P*              |
|-----------------|------------------|------------------|
| 1\. 0000007 7   | 6\. 0000124 210  | 11\. 0001222 140 |
| 2\. 0000016 42  | 7\. 0000133 105  | 12\. 0011113 105 |
| 3\. 0000025 42  | 8\. 0000223 105  | 13\. 0011122 210 |
| 4\. 0000034 42  | 9\. 0001114 140  | 14\. 0111112 42  |
| 5\. 0000115 105 | 10\. 0001123 420 | 15\. 1111111\* 1 |

[p. 24]
<sup>\*</sup>The state distributions are so arranged that read as a number, the rows are arranged in increasing order.

In the last column, under the heading $P$ is the number of possible permutations of members for each state. The first state distribution, for example, has six molecules with zero kinetic energy and the seventh has kinetic energy $7\epsilon$. So${\ w}_{0} = 6$,${\ w}_{7} = 1,\ \ w_{2} = w_{3} = w_{4} = w_{5} = w_{6} = 0$ \[$w_{1} = 0$ is also zero. However, Boltzmann does not include it\]. It is immaterial which molecule has kinetic energy $7\epsilon$.

So, there are seven possible complexions, which represent this state distribution. Denoting the sum of all possible complexions, 1716 by $J$ then the probability of the first state distribution is $7/J$, similarly, the probability of the second state distribution is $42/J$, and the most probable state distribution is the tenth, as its elements permit the greatest number of permutations. Hereon, we call the number of permutations the relative likelihood of the state distribution; this can be defined in a different way, which we next illustrate with a specific numerical example since generalization is straightforward. Suppose we have an urn containing an infinite number of paper slips. On each slip is one of the numbers $0,\ 1,\ 2,3,4,5,6,\ 7$; each number is on the same number of slips and has the same probability of being picked. We now draw the first septet of slips and note the numbers on them. This septet provides a sample state distribution with a kinetic energy of $\epsilon$ times the number written on the first slip for molecule 1 and so forth. We return the slips to the urn and draw a second septet, which gives us a second state distribution, etc*.* After we draw a very large number of septets, we reject all those for which the total does not equal seven. This still leaves a large number of septets. Since each number has the same probability of occurrence and the same elements in a different order from different complexions, each possible complexion will occur equally often. By ordering the numbers within each septet by size, we can classify each into one of the fifteen cases tabulated above. So, the number of septets that fall into the class 0000007 relative to the 0000016 class will be 7:42. Similarly for all the other septets. The most likely state distribution is the one, which produces the most septets, namely the 10th.

(Boltzmann’s footnote: If we divide the number of septets corresponding to a particular state by the total number of septets, we obtain the probability of distribution. Instead of discarding all septets whose total is not 7, we could, after drawing a slip, remove from the urn all those other slips for which a total of 7 is now impossible, e.g., on drawing a slip with 6 on it, all other slips except those with 0 or 1 would be removed. If the first 6 slips all had zero on them, only the slips with 7 on them would be left in the urn. One more thing should be noted at this point. We construct all possible complexions. If we denote by $\bar{w_{0}}$ the arithmetic mean of all values of $w_{0}$ which belong to different complexions and form analogous expressions $\bar{w_{1}}$, $\bar{w_{2}}\cdots$ in the limit these quantities would also form the same state distribution.)

[p. 25]
\[Translators Sharp and Matschinsky’s note: Boltzmann’s comments on the results of Mr. Oskar Meyer beginning “Ich will hier einige Worte $\ddot{u}$ber die von. Hrn. Oskar Meyer…” on p 172 (Wiss. Ab.) and ending with “…Bearbeitung des allgemeinen Problems zur$\ddot{u}$ckkehren,” on p 175 (Wiss. Ab.) are of historical interest only and are omitted\].

The first task is to determine the permutation number, previously designated by $P$, for any state distribution. Denoting by $J$ the sum of the permutations $P$ for all possible state distributions, the quotient $P/J$ is the state distribution’s probability, henceforth denoted by $W$. \[Boltzmann uses $W$ for the initial of the German word, Wahrscheinlichkeit.\] We would first like to calculate the permutations $P$ for the state distribution characterized by $w_{0}$ molecules with kinetic energy $0,w_{1}$ molecules with the kinetic energy $\epsilon$, *etc.* It must be understood that

$w_{0} + w_{1} + w_{2} + \cdots + w_{p} = n$ (4.46)

$w_{1} + 2w_{2} + 3w_{3} + \cdots + pw_{p} = \lambda$ (4.47)

Because the total number of molecules is $n$, and the total kinetic energy is $\lambda\epsilon = L$. Describing the state distribution as before, a complexion has $w_{0}$ molecules with zero energy, $w_{1}$ \[is the number of molecules\] with one unit \[of energy\] and so on. The permutations, $P$ arise since of the $n$ elements $w_{0}$ are mutually identical. Similarly, with $w_{1},w_{2}$ *etc.*, elements. The total number of permutations is well known.

$P = \frac{n!}{w_{0}!w_{1}!\ .\ .\ .\ .}$ (4.48)

The most likely state distribution will be for those $w_{0},w_{1},\ldots$ values for which $P$ is a maximum or since the numerator is a constant, for which the denominator is a minimum. The values $w_{0},w_{1}$ must simultaneously satisfy the two constraints (4.46) and (4.47). Since the denominator of $P$ is a product, it is easiest to determine the minimum of its logarithm, that is the minimum of

$M = \ln\lbrack w_{0}!\rbrack + \ln\lbrack w_{1}\rbrack! + \cdots$ (4.49a)

Here $\ln{}$ is the natural logarithm[^1]

It is natural in our problem that only integer values of $w_{0},w_{1},\ldots$ are meaningful. However, to apply differential calculus, we will allow non-integer values and so find the minimum of the expression

$M_{1} = \ln\Gamma(w_{0} + 1) + \ln\Gamma(w_{1} + 1) + \cdots$………………. (4.49b)

Which is identical to (4.49a) for integer values of $w_{0},w_{1},\ldots$ We then get the non-integer values which for constraints (4.46) and (4.47) maximize $M_{1}$[^2]$.$ The solution to the problem will in any case be obtained if for $w_{0},\ \ w_{1}$, *etc.*; we select the closest set of integer values. If here and there a deviation of a few integers is required, the nearest complexion is easily found.

[p. 26]
The minimum of $M_{1}$ is found by adding to both sides of the equation for $M_{1}$ equation (4.46) multiplied by the constant $h$ and equation (4.47) multiplied by the constant $k$ and setting the partial derivatives with respect to each of the variables $w_{0},w_{1},w_{2},\ldots$ to zero. We thus obtain the following equations;

$\frac{d\ln\Gamma(w_{0} + 1)}{dw_{0}} + h = 0,$ (4.50a)

``` math
\frac{d\ln\Gamma(w_{1} + 1)}{dw_{1}} + h + k = 0,
```
(4.50b)

``` math
\frac{d\ln\Gamma(w_{2} + 1)}{dw_{2}} + h + 2k = 0
```
(4.50c)

$\vdots \quad \vdots \quad \vdots$

$\frac{d\ln\Gamma(w_{p} + 1)}{dw_{p}} + h + pk = 0,$ (4. 50d)

which leads to

$\frac{d\ln\Gamma(w_{1} + 1)}{dw_{1}} - \frac{d\ln\Gamma(w_{0} + 1)}{dw_{0}}$ (4. 50e)

$= \frac{d\ln\Gamma(w_{2} + 1)}{dw_{2}} - \frac{d\ln\Gamma(w_{1} + 1)}{dw_{1}}$ (4. 50f)

$= \frac{d\ln\Gamma(w_{3} + 1)}{dw_{3}} - \frac{d\ln\Gamma(w_{2} + 1)}{dw_{2}}$… (4. 50g)

The exact solution of the problem through evaluation of the gamma function integral is very difficult; fortunately, the general solution for arbitrary finite values of $p$ and $n$ does not interest us here, but only the solution for the limiting case of a larger and larger number of molecules. Then the numbers $w_{0},w_{1},w_{2}$ *etc.* become larger and larger, so we introduce the function

$\phi(x) = \ln\Gamma(x + 1) - x(\ln x - 1) - \frac{1}{2}\ln 2\pi$. (4.51)<sup>\*</sup>

<sup>\*</sup> Boltzmann approximates ln x! by $\lbrack xlnx - x + \frac{1}{2}\ln(2\pi)\rbrack$ rather than $\lbrack\left( x + \frac{1}{2} \right)lnx - x + \frac{1}{2}\ln{(2\pi)\rbrack}$ as is now usual. For $x \gg 30,\$the relative difference is small

Then we can write the first equation of (4.50) as follows

$\ln w_{1} + \frac{d\phi(w_{1})}{dw_{1}} - \ln w_{0} - \frac{d\phi(w_{0})}{dw_{0}} = \ln w_{2} + \frac{d\phi(w_{2})}{dw_{2}} - \ln w_{1} - \frac{d\phi(w_{1})}{dw_{1}}$ (4.52)

[p. 27]
Similarly, for the other equations of (4.50). It is also well known that

$\phi(x) = - \frac{1}{2}{ln\ }x + \frac{1}{12x} + \ldots$ (4.53a)

This series is not valid for $x = 0$, but here $x!$ and $\sqrt{2\pi}(x/e)^{x}$ should have the same value, and $\phi(x) = 0$. Therefore, the problem of finding the minimum of $w_{0}!w_{1}!w_{2}!\ldots$ is replaced by the easier problem of finding the minimum of

$\sqrt{2\pi}\left( \frac{w_{0}}{e} \right)^{w_{0}}\sqrt{2\pi}\left( \frac{w_{1}}{e} \right)^{w_{1}}\sqrt{2\pi}\left( \frac{w_{2}}{e} \right)^{w_{2}}$…………………..

Providing $w$ is not zero, even at moderately large values of $p$ and $n$ both problems have matching solutions. From equation (4.53a) it follows

$\frac{d\phi\left( w_{0} \right)}{dw_{0}} = - \frac{1}{2w_{0}} - \frac{1}{12w_{0}^{2}} - \ldots...$ (4.53b)

Which for larger and larger values of $w_{0}$ or $\ln w_{0}$ vanishes, the same also applies to the other $w's$, so Equation (4.52) can be written as follows

$\ln w_{1} - \ln w_{0} = \ln w_{2} - \ln w_{1}$ (4.54a)

Or

$\frac{w_{1}}{w_{0}} = \frac{w_{2}}{w_{1}}$ (4.54b)

Likewise, the equations for the remaining $w's$ are

$\frac{w_{2}}{w_{1}} = \frac{w_{3}}{w_{2}} = \frac{w_{4}}{w_{3}} = \ldots$ (4.54c)

One sees immediately that by neglecting the expression (4.53b) the minimum of the denominator of

$\frac{\sqrt{2\pi}\ \ \ \ (\frac{n}{e})^{n}}{\sqrt{2\pi}\ \ \ (\frac{w_{0}}{e})^{w_{0}\ }\ \sqrt{2\pi}\ \ \ (\frac{w_{1}}{e})^{w_{1}}\ldots.}$

Is found instead of the minimum of the denominator of (4.48). So, for problems involving$\ w!$, the use of a well-known approximation (See Schlömilch’s Comp. S. 438) amounts to the substitution of $\sqrt{2\pi}\ (w/e)^{w}$ for$\ w!$.

If we denote the common value of the quotient (4.54c) by, $x$ we obtain

$w_{1} = w_{0}x,\ \ w_{2} = w_{0}x^{2},\ \ \ w_{3} = w_{0}x^{3},\ \ etc.$ (4.55)

The two Equations (4.46) and (4.46) become

$w_{0}\ (1 + x + x^{2} + \ldots + x^{p}) = n$ (4.56)

$w_{0\ }\left( x + 2x^{2} + 3x^{3} + \ldots + px^{p} \right) = \lambda$ (4.57)

[p. 28]
One sees immediately that these equations differ negligibly from Equation (42) and the preceding ones from my earlier work “Study of the thermal equilibrium of gas molecules”. \[Boltzmann refers to Eq. (42) in his earlier study, not Eq. 42 in this derivation\]

We can use the last equation to write

$w_{0} \cdot \frac{x^{p + 1} - 1}{x - 1} = n$ (4.58a)

$w_{0}x \cdot \frac{d}{dx}\left\lbrack \frac{x^{p + 1} - 1}{x - 1} \right\rbrack = \lambda$ (4.58b)

Carrying out the differentiation in the last equation

$w_{0}x\frac{p{\ x}^{p + 1}\  - \ (p + 1)\ x^{p}\  + \ 1}{(x - 1)^{2}} = \lambda$ (4.59)

Dividing this equation by Equation (4.58a, b) gives

$\frac{p\ x^{p + 2\ } - \ (p + 1){\ x}^{p + 1}\  + \ x}{\left( x^{p + 1}\  - \ 1 \right)\ (x - 1)} = \frac{\lambda}{n}$ (4.60a)

Or

$(pn - \lambda){\ x}^{p + 2} - (pn + n - \lambda)\ x^{p + 1} + (n + \lambda)\ x - \lambda = 0$ (4.60b)

One can see immediately from Descartes’ theorem[^3] that this equation cannot have more than three real positive roots, of which two are$= 1$. Again, it is easy to see that neither root is a solution to Equations (4.56) and (4.57) and do not solve the problem, but that they showed up in the final equation merely because of multiplying by the factor $(x - 1)^{2}$ . \[This appears to be a typographic error. The ${(p + 2)}^{2}\$power makes mathematical sense, Sharp and Matschinsky (2015)\]. To be convinced of this, one needs only derive the final equation directly by dividing Equations (4.56) and (4.57). Following this division and having removed the variable $x$ from the denominator and collecting powers of $x$ throughout, we get the equation

$(np - 1)x^{p} + (np - n - \lambda)x^{p - 1} + (np - 2n - \lambda)x^{p - 2} + \ldots(n - \lambda)x - \lambda = 0,$ (4.61)

Which is an equation of $p^{th}$ degree, and whose roots supply the solution to the problem. Thus, Equation (4.60a, b) cannot have more positive roots than the solution requires. Negative or complex roots have no meaning for the solution to the problem. We note again that the largest allowed kinetic energy $P = p\epsilon$, is very large compared to the mean kinetic energy of a molecule

$\frac{L}{n} = \frac{\lambda\epsilon}{n}$ (4.62)

[p. 29]
From this, it follows that $p$ is very large compared to $\lambda/n$. The polynomial Eq. (4.61), which shares the same real roots with Equation (4.60a, b) is negative for $x = 0,\ \ x = 1$, however, it has the value

$n(p + 1)\left( \frac{p}{2} - \frac{\lambda}{n} \right),$ (4.63)

Which is positive and very large, since $p$ is very large compared to $n$. The only positive root occurs for $x$ between zero and one, and we obtain it from the more convenient Equation (4.60b). Since $x$ is a proper fraction, then the $p^{th}$ and $(p + 1)^{th}$ powers are smaller and can be neglected, in which case we obtain

$x = \frac{\lambda}{n + \lambda}$ (4.64)

This is the value to which $x$ tends for large $p$, and one can see the important fact that for reasonably large values of $p$ the value of $x$ depends almost exclusively on the ratio $\lambda/n$, and varies little with either $\lambda$ or $n$ providing their ratio is constant. Once one has found $x$, it follows from Equation (4.58b) that

$w_{0} = \frac{1 - x}{1 - x^{p + 1}}\ n$ (4.67)

And Eq. (4.55) gives the values of the remaining$\ w's$. It is seen from the quotients

$\frac{w_{0}}{n},\ \ \frac{w_{1}}{n},\ \ \frac{w_{2}}{n},\ \ etc.$

that the probabilities of the various kinetic energy values for larger $p$ are again dependent almost exclusively on the mean energy of the molecule. For infinitely large $p$ we obtain the following limiting values

$w_{0} = \frac{n^{2}}{n + \lambda}\ \ \ \ \ w_{1} = \frac{n^{2}\lambda}{(n + \lambda)^{2}}\ \ \ \ \ \ w_{2} = \frac{n^{2}\lambda^{2}}{(n + \lambda)^{3}}\ \ \ \ \ etc.$ (4.68)

To establish whether we have a maximum or a minimum, we need to examine the second variation of Eq. (4.49b). We note that $w_{0},w_{1},w_{2}$ *etc.* are very large, so we can use the approximation formula for $\ln\Gamma(w + 1)$

$w \cdot (\ln w - 1) - \frac{1}{2}\ln w - \frac{1}{2}\ln(2\pi) + \frac{1}{12w} + etc.$

and neglecting terms, which have second or higher powers of $w$ in the denominator, obtain

$\delta^{2}M = \frac{(\delta w_{0})^{2}}{w_{0}} + \frac{(\delta w_{1})^{2}}{w_{1}} + \ldots$ (4.69)

Therefore, we do have a minimum. I also want to remark on the size of the term previously designated $J$. One easily finds that $J$ is given by the following binomial coefficient

$J = \begin{pmatrix}
\lambda + n - 1 \\
\lambda
\end{pmatrix};$ (4.70)

[p. 30]
When you neglect terms that diminish with increasing $\lambda$ or $n$

$J = \frac{1}{\sqrt{2\pi}}\ \frac{(\lambda + n - 1)^{\lambda + n - \frac{1}{2}}}{(n - 1)^{n - \frac{1}{2}}\ \ \lambda^{\lambda + \frac{1}{2}}}$ (4.71)

Now $\lambda\epsilon/n$ is equal to the average kinetic energy $\mu$ of a molecule, therefore

$\frac{\lambda}{n} = \frac{\mu}{\epsilon}$ (4.72)

So, for large numbers one has

$(\lambda + n - 1)^{\lambda + n - \frac{1}{2}} = = \lambda^{\lambda + n - \frac{1}{2}}\left\lbrack \left( 1 + \frac{n - 1}{\lambda} \right)^{\lambda} \right\rbrack^{1 + \frac{2n - 1}{2\lambda}} = \lambda^{\lambda + n - \frac{1}{2}} \cdot e^{n - 1}$ (4.73)

\[Note: double equal is a relational operator used to compare two variable values, whether they are equal or not.\] Therefore

$J = \frac{1}{\sqrt{2\pi}}\frac{\lambda^{n - 1}{\ e}^{n - 1}}{(n - 1)^{n - \frac{1}{2}}},$ (4.74)

Therefore, neglecting diminishing terms

$\ln J = n\ln\frac{\lambda}{n} + n - \ln\lambda + \frac{1}{2}\ln n - 1 - \frac{1}{2}\ln(2\pi)$ (4.75)

It goes without saying that these formulas are not derived here solely for finite $p$ and $n$ values, because these are unlikely to be of any practical importance, but rather to obtain formulas that provide the correct limiting values when $p$ and $n$ become infinite.

Nevertheless, it may help to demonstrate, with specific examples of only moderately large values of $p$ and $n$ that these formulas are quite accurate, and though approximate, are of some value even here.

We first consider the earlier example, where $n = \lambda = 7$, *i.e.*, the number of molecules is seven, and the total kinetic energy is $7\epsilon$, and so the mean kinetic energy is $\epsilon$. Suppose first, that $p = 7$, so each molecule can only have $0,\epsilon,2\epsilon,3\epsilon,\ldots 7\epsilon$ of kinetic energy. Then Equation (4.60b) becomes

$6x^{9} - 7x^{8} + 2x - 1 = 0,$ (4.76)

From which it follows

$x = \frac{1}{2} + \frac{7}{2}x^{8} - 3x^{9}.$ (4.77)

Since $x$ is close to $\frac{1}{2}$, we can set $x = \frac{1}{2}$ in the last two very small terms on the right-hand side, and obtain

$x = \frac{1}{2} + \frac{1}{2^{9}}(7 - 3) = \frac{1}{2} + \frac{1}{2^{7}} = 0.5078125$ (4.78)

[p. 31]
You could easily substitute this value for $x$ back into the right side of Equation (4.77) and obtain a better approximation for$\ x$; since we already have an approximate value for $x$, a more rapid approach is to apply the ordinary Newton iteration method to Equation (4.76) which results in

``` math
x = 0.5088742\ldots
```

From this, one finds per Equations (4.55)

$w_{0} = 3.4535\quad w_{4} = 0.2316$ $w_{1} = 1.7574\quad w_{5} = 0.1178$ $w_{2} = 0.8943\quad w_{6} = 0.0599$ 
``` math
w_{3} = 0.4551\quad w_{7} = 0.0304
```

These numbers satisfy the condition that

``` math
\sqrt{2\pi}\ \left( \frac{w_{0}}{e} \right)^{w_{0}} \cdot \sqrt{2\pi}\ \left( \frac{w_{1}}{e} \right)^{w_{1}}\ldots etc.\ 
```

Is minimized, while the minimized variables $w$ obey the two constraints

$w_{0} + w_{1} + w_{2} + w_{3} + w_{4} + w_{5} + w_{6} + w_{7} = 7,$ (4.79a)

$w_{1} + 2w_{2} + 3w_{3} + 4w_{4} + 5w_{5} + 6w_{6} + 7w_{7} = 7,$ (4.79b)

which minimum, incidentally because of the first of Equations (4.79a) coincides with the minimum of $(w_{0})^{w_{0}}(w_{1})^{w_{1}}\ldots$ This provides only an approximate solution to our problem, which asks for so many $(w_{0})$ zeros, so many $(w_{1})$ ones *etc.* with as many permutations as the resulting complexion permits, while the $w's$ simultaneously satisfies the constraints Eq. (4.79a, 4.79b). Since $p$ and $n$ here are very small, one hardly expects any great accuracy, yet you already get the solution to the permutation problem by taking the nearest integer for each $w$, except for $w_{3}$, for which you have to assign the value of 1 instead of 0.4551. In this manner, it is apparent

``` math
w_{0} = 3,w_{1} = 2,w_{2} = w_{3} = 1,w_{4} = w_{5} = w_{6} = w_{7} = 0
```

and we saw in the previous table that the complexion of 0001123 has the most permutations. We now consider the same special case with $n = \lambda = 7$, but set $p = \infty$; that is, the molecules may have kinetic energies of $0,\ 1,\ 2,3\ldots,\infty$. We know then that the values of the variables $w$ will vary little from those of the former case. In fact, we obtain

``` math
x = \frac{1}{2};\ \ {\ w}_{0} = \frac{7}{2} = 3.5,\ \ w_{1} = \frac{w_{0}}{2} = 1.75,\ \ w_{2} = \frac{w_{1}}{2} = 0.875,etc.
```

We consider a little more complicated example. Take $n = 13,\ \ \lambda = 19$, but we only treat the simpler case where$\ p = \infty$. Then we have

$x = 19/32\ \ \ \ \ \ \ w_{4} = 0.65605$ $w_{0} = 5.28125\ \ \ \ \ w_{5} = 0.38950$ $w_{1} = 3.13574\ \ \ \ \ \ w_{6} = 0.23133\$ $w_{2} = 1.86815\ \ \ \ \ \ \ \ \ \ \ :\ \ \ \ \ \ \$ 
``` math
w_{3} = 1.10493\ \ \ \ \ \ \ \ \ \ \ :\ \ \ \ \ \ \ 
```

[p. 32]
Substituting here for the $w's$ the nearest integers, we obtain

$w_{0} = 5,{\ w}_{1} = 3,{\ w}_{2} = 2,\ \ w_{3} = 1,\ \ w_{4} = 1,\ \ w_{5} = w_{6}\ldots 0,$

Already from the fact that $w_{0} + w_{1} + \ldots$ should$\  = 13$, it is seen that again one of the $w's$ must be increased by one unit. From those $w's$ that is set to $\ \  = 0$, $w_{5}$ differs least from the next highest integer. We want therefore $w_{5} = 1$, and obtain the complexion

``` math
0000011122345
```

Whose digit sum is in fact$\  = 19$. The number of permutations this complexion is capable of is

``` math
\frac{13!}{5!3!2!} = \frac{13!}{4!3!2!} \cdot \frac{1}{5}
```

A complexion whose sum of digits is also$\  = 19$, and which one might suppose is capable of very many permutations, would be the following:

``` math
0000111222334
```

The number of permutations is

``` math
\frac{13!}{4!3!3!2!} = \frac{13!}{4!3!2!} \cdot \frac{1}{6}
```

This is less than the number of permutations of the first complexion we found from the approximate formula. Likewise, we expect that the number of permutations of the two complexions

``` math
0000111122335
```

And

``` math
0000111122344
```

Is smaller still. This is, for both complexions

``` math
\frac{13!}{4!4!2!2!} = \frac{13!}{4!3!2!} \cdot \frac{1}{8}
```

Other possible complexions are capable of still fewer permutations, and it would be quite superfluous to follow these up here. It is seen from the examples given here that the above formula, even for very small values of $p$ and $n$ gives values of $w$ within one or two units of the true values. In the mechanical theory of heat, we are always dealing with extremely large numbers of molecules, so such small differences disappear, and our approximate formula provides an exact solution to the problem. We see also that the most likely state distribution is consistent with that known from gases in thermal equilibrium. According to Equation (4.68), the probability of having a kinetic energy $s\epsilon$ is given by

$w_{s} = \frac{n^{2}}{n + \lambda} \cdot \left( \frac{\lambda}{n + \lambda} \right)^{s}$ (4.80)

[p. 33]
Since $\lambda\epsilon/n$ is equal to the average kinetic \[energy\] of a molecule $\mu$, which is finite, so $n$ is very small compared to $\lambda$. So, the following approximations

$\frac{n^{2}}{n + \lambda} = \frac{n^{2}}{\lambda} = \frac{n\epsilon}{\mu},\ \ \frac{\lambda}{n + \lambda} = 1 - \frac{n}{\lambda} = e^{- \frac{n}{\lambda}} = e^{- \frac{\epsilon}{\mu}}$ (4.81)

Hold. From which it follows that

$w_{s} = \frac{n\epsilon}{\mu}e^{- \frac{\epsilon s}{\mu}},$ (4.82)

To achieve a mechanical theory of heat, these formulas must be developed further, particularly through the introduction of differentials and some additional considerations.

Kinetic Energies Exchange in a Continuous Manner

To introduce differentials into our formula, we wish to illustrate the problem in the same manner as indicated on p. 171 (Wiss. Abhand. vol II) because this seems to be the best way to clarify the matter. Here each molecule was only able to have one of $0,\ \ \epsilon,\ \ 2\epsilon,\ldots p\epsilon$ values for kinetic energy. We generated all possible complexions, *i.e.*, all the ways of distributing $1 + p$ values of the kinetic energy among the molecules, yet subject to the constraints of the problem, using a hypothetical urn containing infinitely many paper slips. Equal numbers of paper slips have kinetic energy values $0,\ \ \epsilon,$ *etc*. written on them. To generate the first complexion, we draw a slip of paper for each molecule and note the value of the kinetic energy assigned in this way to each molecule. Very many complexions are generated in the same way; they are assigned to this or that state distribution, and then we determine the most probable one. That state distribution which has the most complexions, we consider as the most likely or corresponding to thermal equilibrium. Proceeding to the continuous kinetic energy case the most natural approach is as follows:

Taking $\epsilon$ to be some very small value, we assume that in the urn are very many slips of paper labeled with kinetic energy values between zero and $\epsilon$. In the urn are also equal numbers of paper slips labeled with kinetic energy values between $\epsilon$ and $2\epsilon$, $2\epsilon$ and $3\epsilon$ up to infinity. Since $\epsilon$ is very small, we can regard all molecules with kinetic energy between $x$ and $x + \epsilon$ as having the same kinetic energy. The rest of the calculation proceeds as in Section I above. We assume some complexion has been drawn; $w_{0}$ molecules have kinetic energy between zero and $\epsilon,\ \ w_{1}$ molecules have values between $\epsilon$ and $2\epsilon,\ \ w_{2}$ have values between $2\epsilon$ and $3\epsilon$, *etc.*

Here, because the variables $w_{0},\ \ w_{1},\ \ w_{2}$ *etc.* will be infinitely small, of the order of magnitude of $\epsilon$, we prefer to write them as

$w_{0} = \epsilon\ f(0);{\ \ \ \ \ \ w}_{1} = \epsilon\ f(\epsilon);{\ \ \ \ \ \ w}_{2} = \epsilon\ f(2\epsilon)\ etc.$ (4.83)

The probability of the state distribution in question is given, exactly as in Section I, by the number of permutations that the elements of the state distribution are capable of, e.g., by the number

$\frac{n!}{w_{0}!\ w_{1}!\ w_{2}!\ldots}$

[p. 34]
Again, the most likely state distribution, which corresponds to thermal equilibrium, is defined by the maximum of this expression, that is when the denominator is minimized. We use again the reasonable approximation of Section I, replacing $w!$ with the expression

``` math
\sqrt{2\pi}{\ \ \left( \frac{w}{e} \right)}^{w}
```

We can omit the term $\sqrt{2\pi}$ since it is a constant factor in the minimization; The key again is to replace minimization of the denominator with minimization of its logarithm; then we obtain the condition for thermal equilibrium, that

$M = w_{0}\ln w_{0} + w_{1}\ln w_{1} + w_{2}\ln w_{2} + \ldots - n$ (4.84)

Is a minimum; while again satisfying the two constraints

$n = w_{0} + w_{1} + w_{2} + \ldots$ (4.85))

$L = \epsilon w_{1} + 2\epsilon w_{2} + 3\epsilon w_{3} + \ldots$ (4.86)

Which are identical to Equations (4.46) and (4.47) of Section I. Using Equation (4.83) here, we replace the variables $w$ by the function $f$ and obtain thereby

$M = \epsilon\lbrack f(0)\ln f(0) + f(\epsilon)\ln f(\epsilon) + f(2\epsilon)\ln f(2\epsilon) + \ldots\rbrack + \epsilon\ln\epsilon\lbrack f(0) + f(\epsilon) + f(2\epsilon) + \ldots\rbrack - n$ (4.87)

and Eqs. (4.85) and (4.86) become

$n = \epsilon\ \lbrack f(0) + f(\epsilon) + f(2\epsilon) + \ldots\rbrack,$ (4.88)

$L = \epsilon\ \lbrack\epsilon\ f(\epsilon) + 2\epsilon\ f(2\epsilon) + 3\epsilon\ f(3\epsilon)\ldots\rbrack.$ (4.89)

Using Equation (4.88) the expression for $M$ can also be written as

$M = \epsilon\ \lbrack f(0){ln\ }f(0) + f(\epsilon){ln\ }f(\epsilon) + f(2\epsilon){ln\ }f(2\epsilon) + \ldots\rbrack - n + n{ln\ }\epsilon$ (4.90)

Since $n$ and $\epsilon$ are constant, (because $\epsilon$ has the same value for all possible complexions, and is constant between different state distributions), one can minimize

$M' = \epsilon\ \lbrack f(\ 0){ln\ }f(0) + f(\epsilon){ln\ }f(\epsilon) + f(2\epsilon)\ln{f(2\epsilon)} + \ldots\rbrack$ (4.91)

Instead. As $\epsilon$ is made still smaller, the allowed values of kinetic energy approach a continuum. For vanishingly small $\epsilon$, various sums in Equations (4.88, 4.89, 4.91) can be written in the form of integrals, leading to the following equations

$M' = \int_{0}^{\infty}f(x){\ ln}f(x)dx$ (4.92)

$n = \int_{0}^{\infty}f(x)dx,$ (4.93)

$L = \int_{0}^{\infty}xf(x)dx,$ (4.94)

[p. 35]
The functional form of $f(x)$ is sought which minimizes expression (4.92) subject to the constraints (4.93) and (4.94), so one proceeds as follows: To the right side of Equation (4.92) one adds Equation (4.93) multiplied by a constant $k$, and Equation (4.94) multiplied by a constant $h$. The resulting integral is

$\int_{0}^{\infty}\lbrack f(x)\ln f(x) + kf(x) + h\ xf(x)\rbrack dx$

Where $x$ is the independent variable, and $f$ is the function to be varied. This result in

$\int_{0}^{\infty}\lbrack lnf(x) + k + hx\rbrack\ \delta f(x)dx$

Setting the quantity, which has been multiplied by $\delta f(x)$ in square brackets$= 0$, and solving for the function $f(x)$, we obtain

$f(x) = Ce^{- hx}$ (4.95)

Here the constant $e^{- k - 1}$ is denoted by C for brevity. The second variation of $M'$

$\delta^{2}M' = \int_{0}^{\infty}\frac{\lbrack\delta f(x)\rbrack^{2}}{f(x)} \cdot dx,$ (4.96)

Is necessarily positive, since $f(x)$ is positive for all values of $x$ lying between zero and $\infty$. By the calculus of variations $M'$ is a minimum. From Equation (4.95), the probability that the kinetic energy of a molecule lies between $x$ and $x + dx$ at thermal equilibrium is

$f(x)dx = Ce^{- hx}dx$ (4.97)

The probability that the velocity of a molecule lies between $\omega$ and $\omega + d\omega$ would be

$Ce^{- \frac{hm\omega^{2}}{2}} \cdot m\omega d\omega$ (4.98)

Where $m$ is the mass of a molecule. Equation (4.98) gives the correct state distribution for **elastic disks** \[bold emphasized by this author\] moving in two dimensions, for elastic cylinders with parallel axis moving in space, but not for elastic spheres, which move in space. For the latter, the exponential function must be multiplied by $\omega^{2}d\omega$ not $\omega d\omega$. To get the right state distribution for the latter case we must set up the initial distribution of paper slips in our urn in a different way. To this point, we assumed that the number of paper slips labeled with kinetic energy values between 0 and $\epsilon$ is the same as those between $\epsilon$ and $2\epsilon$. As also for slips with kinetic energies between $2\epsilon$ and $3\epsilon,\ \ 3\epsilon$ and $4\epsilon$, *etc.*

Now, however, let us assume that the three velocity components along the three coordinate axes, rather than the kinetic energies, are written on the paper slips in the urn. The idea is the same: There are the same number of slips with $u$ between 0 and $\epsilon$, $v$ between 0 and $\xi$, and $w$ between 0 and $\eta$. The number of slips with $u$ between $\epsilon$ and $2\epsilon,v$ between zero and $\xi$, and $w$ between zero and $\eta$ is the same. Similarly, the number for which $u$ is between $\epsilon$ and $2\epsilon,\ v$ is between $\xi$ and $2\xi,\ \ w$ is between zero and $\eta$. Generally, the number of slips for which $u,v,w$ are between the limits $u$ and $u + \epsilon,\ \ v$ and $v + \xi,\ \ w$ and $w + \eta$ are the same. Here $u,v,w$ have any magnitude, while $\epsilon,\xi,\eta$ are infinitesimal constants. With this one modification of the problem, we end up with the actual state distribution established in gas molecules.

[p. 36]
(LB footnote: We can of course, instead of using finite quantities $\epsilon,\ \ \xi,\ \ \eta$ and then taking the limit as they go to zero, write $du,dv,dw$ from the outset, then the distribution of paper slips in the urn must be such that the number for which $u,v,w$ are between $u$ and $u + du,v$ and $v + dv,w$ and $w + dw$ are proportional to the product $dudvdw$ and independent of $u,v$, and $w$. The earlier distribution of slips in the urn is characterized by the fact that although $\epsilon$ could be replaced by $dx$, kinetic energies between zero and $dx,\ \ dx$ and $2dx,\ \ 2dx$ and $3dx,$ *etc*. occurred on the same number of slips.)

If we now define

$w_{abc} = \epsilon\ \zeta\ \eta\ f(a\epsilon,b\zeta,c\eta)$ (4.99)

As the number of molecules of any complexion for which the velocity components lie between the limits $a\epsilon$ and$(a + 1)\epsilon$, $b\zeta$ and $(b + 1)\zeta$, $c\eta$ and $(c + 1)\eta$, the number of permutations, or complexions of these elements for any state distribution, becomes

$\mathcal{P =}\frac{n!}{\prod_{a = - p}^{a = + p}{\prod_{b = - q}^{b = + q}{\prod_{c = - r}^{c = + r}{\ \ w}_{abc}}}!}$ (4.100)

Where we first assume $u$ adopts only values between $- p\epsilon$ and $+ p\epsilon,\ \ v$ between $- q\zeta$ and $+ q\zeta,\ \ w$ between $- r\eta$ and$+ r\eta$. Where again, the most likely state distribution occurs when this expression, or if you will, its logarithm, is maximum. We again substitute

``` math
n!\mspace{6mu} by\mspace{6mu}\sqrt{2\pi}\ \left( \frac{n}{e} \right)^{n}\mspace{6mu}\ and\ \mspace{6mu} w!\mspace{6mu} by\mspace{6mu}\sqrt{2\pi}{\ \ \left( \frac{w}{e} \right)}^{w}
```

Where you can again immediately omit the factors of $\sqrt{2\pi}$ as they simply contribute additive constants $- \frac{1}{2}\ln 2\pi$ to $\ln\mathcal{P}$; omitting also the constant $n\ln n$ the term, the requirement for the most probable state distribution, is that the sum

$- \sum_{a = - p}^{a = + p}{\sum_{b = - q}^{b = + q}{\sum_{c = - r}^{c = + r}w_{abc}}}\ln w_{abc}$

Is a maximum, which only differs from $\ln\mathcal{P}$ by an additive constant. The constraints that the number of molecules$\  = n$ and that the total kinetic energy$\  = L$, take the following form

$n = \sum_{a = - p}^{a = p}{\sum_{b = - q}^{b = q}{\sum_{c = - r}^{c = r\ \ }{\ w}_{abc}}}$ (4.101)

$L = \frac{m}{2} \cdot \sum_{a = - p}^{a = p}{\sum_{b = - q}^{b = q}{\sum_{c = - r}^{c = r}{\ (}}}a^{2}\epsilon^{2} + b^{2}\zeta^{2} + c^{2}\eta^{2})\ w_{abc}$ (4.102)

Substituting for $w_{abc}$ using Equation (4.99), one immediately sees that the triple sums can in the limit be expressed as definite integrals; omitting an additive constant, the quantity to be maximized becomes

$\Omega = - \int_{- \infty}^{+ \infty}{\int_{- \infty}^{+ \infty}{\int_{- \infty}^{+ \infty}f}}(u,v,w)\ln f(u,v,w)\ dudvdw,$ (4.103)

The two constraint equations become

$n = \int_{- \infty}^{+ \infty}{\int_{- \infty}^{+ \infty}{\int_{- \infty}^{+ \infty}f}}(u,v,w)\ dudvdw,$ (4.104)

$L = \frac{m}{2}\int_{- \infty}^{+ \infty}{\int_{- \infty}^{+ \infty}{\int_{- \infty}^{+ \infty}(}}u^{2} + v^{2} + w^{2})\ f(u,v,w)\ dudvdw,$ (4.105)

[p. 37]
The variable $\Omega$, which differs from the logarithm of the number of permutations only by an additive constant, is of special importance for this work and we call it the **permutability measure,** \[bold emphasized by L. B.\] I note, incidentally, that suppression of the additive constants has the advantage that the total permutability measure of two bodies is equal to the sum of the permutability measures of each body.

Thus, it is the maximum of the quantity (4.103), subject to the constraints (4.104) and (4.105), that is sought. No further explanation of this problem is needed here; it is a special case of the problem I have already discussed in my treatise “On the thermal equilibrium of gases on which external forces act”[^4] in the section which immediately precedes the appendix. There I provided evidence that this state distribution corresponds to the condition of thermal equilibrium. \[Boltzmann’s use of the term thermal equilibrium is important. In mechanics, this corresponds to the equilibrium of energy, irrespective of the state the matter is in\] Thus, one is justified in saying that the most likely state distribution corresponds with the condition of thermal equilibrium. If an urn is filled with slips of paper labeled in the manner described earlier, the most likely sampling will correspond to the state distribution for thermal equilibrium. We should not take this for granted, however, without first defining what is meant by the most likely state distribution. For example, if the urn were filled with slips labeled originally, then the statement would be incorrect.

The reasoning needed to arrive at the correct state distribution will not escape those experienced in working with such problems. The same considerations apply to the following circumstance: If we group all the molecules whose coordinates at a particular time lie between the limits

$\xi\mspace{6mu} and\mspace{6mu}\xi + d\xi,\ \ \eta\mspace{6mu} and\mspace{6mu}\eta + d\eta,\ \ \zeta\mspace{6mu} and\mspace{6mu}\zeta + d\zeta,$ (4.106)

In addition, whose velocity components lie between the limits

$u\mspace{6mu} and\mspace{6mu} u + du,\ \ v\mspace{6mu} and\mspace{6mu} v + dv,\ \ w\mspace{6mu} and\mspace{6mu} w + dw,$ (4.107)

and, let these molecules collide with other molecules under specific conditions, after a certain time their coordinates will lie between the limits

$\Xi\mspace{6mu} and\mspace{6mu}\Xi + d\Xi,\ \ H\mspace{6mu} and\mspace{6mu} H + dH,\ \ Z\mspace{6mu} and\mspace{6mu} Z + dZ,$ (4.108)

[p. 38]
and, their velocity components will lie between the limits

$U\mspace{6mu} and\mspace{6mu} U + dU,\ \ V\mspace{6mu} and\mspace{6mu} V + dV,\ \ W\mspace{6mu} and\mspace{6mu} W + dW,$ (4.109)

Then at any time

$d\xi \cdot d\eta \cdot d\zeta \cdot du \cdot dv \cdot dw = d\Xi \cdot dH \cdot dZ \cdot dU \cdot dV \cdot dW.$ (4.110)

This is a general result. If at time zero the coordinates and velocity components of arbitrary molecules (material points) lie between the limits (4.106) and (4.107) and unspecified forces act between these molecules, \[**C.B**. **the fact that Boltzmann does not make any assumption about the type of forces between the molecules, therefore, shear forces between molecules are not excluded**\]. So that at time $t$ If the coordinates and velocity components lie between the limits (4.108) and (4.109), then Equation (4.110) is still satisfied. \[Note that here Boltzmann uses a 5-axis coordinate system to locate the molecules, the 5<sup>th</sup> axis being the momentum\]

If instead of the velocity components, one uses the kinetic energy $x$ and the velocity direction defined by the two angles $\alpha$ and $\beta$, to describe the action of the forces, these variables would initially lie between the limits

$\xi\mspace{6mu} and\mspace{6mu}\xi + d\xi,\ \ \eta\mspace{6mu} and\mspace{6mu}\eta + d\eta,\ \ \zeta\mspace{6mu} and\mspace{6mu}\zeta + d\zeta,$

$x\mspace{6mu} and\mspace{6mu} x + dx,\ \ \alpha\mspace{6mu} and\mspace{6mu}\alpha + d\alpha,\ \ \beta\mspace{6mu} and\mspace{6mu}\beta + d\beta,$

And then after the action of the forces lies between the limits

$\Xi\mspace{6mu} and\mspace{6mu}\Xi + d\Xi,\ \ H\mspace{6mu} and\mspace{6mu} H + dH,\ \ Z\mspace{6mu} and\mspace{6mu} Z + dZ,$

$X\mspace{6mu} and\mspace{6mu} X + dX,\ \ A\mspace{6mu} and\mspace{6mu} A + dA,\ \ B\mspace{6mu} and\mspace{6mu} B + dB,$

And so

$d\xi \cdot d\eta \cdot d\zeta \cdot \sqrt{x} \cdot dx \cdot \varphi(\alpha,\beta)d\alpha \cdot d\beta = d\Xi \cdot dH \cdot dZ \cdot \sqrt{X} \cdot dX \cdot \varphi(A,B)dA \cdot dB$ (4.111)

So the product of the differentials $du \cdot dv \cdot dw$ becomes $dU \cdot dV \cdot dW$. Therefore, the list of slips in the urn must be labeled uniformly with velocity components lying between $u$ and $u + du$, $v$ and $v + dv$, $w$ and $\ w + dw$, whatever values $u,v,w$ have. Given a certain value of the coordinates, the velocities must be described by the corresponding “moments”. On the other hand, $\sqrt{x}\ dx$ goes over to$\sqrt{X\ \ }dX$. With the introduction of kinetic energy, slips must be labeled so that you have the same number with kinetic energy between $x$ and $x + \sqrt{x}\ dx$ where $dx$ is constant but $x$ is completely arbitrary. This last sentence is in agreement with my “Remarks on some problems of the mechanical theory of heat” (Wiss. Abhand. Vol II, reprint 39 p121), where I demonstrated that this is the only valid way to find the most likely state distribution corresponding to the actual thermal equilibrium; here we have demonstrated *a posteriori* that this leads to the correct state distribution for thermal equilibrium, that which is the most likely in our sense.

[p. 39]
Of course, it is easy to analyze those cases where other conditions exist besides the principle of conservation of kinetic energy. Suppose, for example, a very large number of molecules for whom (1) The total kinetic energy is constant; (2) the net velocity of the center of gravity in the directions of the $x$-axis; (3) $y$-axis, and (4) $z$-axes are given. The question arises, what is the most probable distribution of the velocity components among the molecules? using the term in the previous sense. We then have exactly the same problem, except with four constraints instead of one. The solution gives us the most probable state distribution

$f(u,v,w) = Ce^{- h\lbrack(u - \alpha)^{2} + (v - \beta)^{2} + (w - \gamma)^{2}\rbrack},$ (4.112)

Where $C,h,\beta,\ \gamma$ are constants. This is, in fact, the state distribution for gas at thermal equilibrium at a certain temperature, not at rest, but moving with a constant net velocity. You can treat similar problems, such as the rotation of gas in the same manner, by adding in the appropriate constraint equations, which I have discussed in my essay “On the definition and integration of the equations of molecular motion in gases.” (Wiss. Abhand. Vol II, reprint 36)

Some comment regarding the derivation of Equation (4.103) from Equation (4.100) is required here. The formula for $x!$ is

$\sqrt{2\pi x}{\ \ \left( \frac{x}{e} \right)}^{x}e^{\frac{1}{12x} + \cdots}.$

The substitution of this into Equation (4.100) gives

$\mathcal{P =}\frac{\sqrt{2\pi}n^{n + \frac{1}{2}} \cdot \ \ e^{\frac{1}{12n} + \cdots}}{(2\pi)^{p + q + r + \frac{3}{2}}{\ \ \Pi}_{a = - p}^{a = + p}\Pi_{b = - q}^{b = + q}\Pi_{c = - r}^{c = + r}\ (w_{abc})^{w_{abc} + \frac{1}{2}} \cdot \ e^{\frac{1}{12w_{abc}} + \cdot}}$ (4.113)

From which it follows

$\ln\mathcal{P} = \left( n + \frac{1}{2} \right)\ \ln n + \frac{1}{12n} + \cdots - (p + q + r + 1)\ln 2\pi -$ $- \sum_{a = - p}^{a = + p}{\sum_{b = - q}^{b = + q}{\sum_{c = - r}^{c = + r}\left\lbrack \left( w_{abc} + \frac{1}{2} \right)\ln w_{abc} + \frac{1}{12w_{abc}} + \cdots \right\rbrack}}$ (4.114)

First note, that in determining the magnitude of $\mathcal{P}$, in the limit of a very large number of molecules, $n$, (and thus also of $w_{abc}$), other small quantities such as $\epsilon,\ \ \zeta,\ \ \eta$ can be treated as infinitesimals. So, all terms which have $n$ or $w_{abc}$ in the denominator can be neglected, and the $\frac{1}{2}$ in the term $w_{abc} + \frac{1}{2}$. The terms containing $w_{abc}$ scale with the total mass of the gas, while the related $\frac{1}{2}$ terms refer only to a single molecule. So, the latter quantities can be neglected as the number of molecules increases. We then get

${ln\ }\mathcal{P} = n{ln\ }n - (p + q + r + 1){ln\ }2\pi - \sum_{a = - p}^{a = + p}{\sum_{b = - q}^{b = + q}{\sum_{c = - r}^{c = + r}{\ w_{abc}}}}{ln\ }w_{abc}.$ (4.115)

Substituting $\lbrack\epsilon\ \zeta\ \eta\ f(a\epsilon,b\zeta,c\eta)\rbrack$, for $w_{abc}$ we obtain

$\ln\mathcal{P} = n\ln n - (p + q + r + 1)\ln 2\pi - n\ln(\epsilon\zeta\eta) - \sum_{a = - p}^{a = + p}{\sum_{b = - q}^{b = + q}{\sum_{c = - r}^{c = + r}{\ \epsilon}}}\zeta\eta f(a\epsilon,b\zeta,c\eta)\ln{f(}a\epsilon,b\zeta,c\eta).$ (4.116)

[p. 40]
One sees that aside from the triple sum, the terms on the right-hand side are constant, and so can be omitted. We also let $\epsilon,\zeta,\eta$ decrease while $p,q,r$ increase infinitely, so the triple sum goes over into a triple integral over limits $- \infty$ to $+ \infty$ and from $\ln\mathcal{P}$ we arrive immediately at the expression given by Equation (4.103) for the permutability measure $\Omega$. The critical condition is that the number of molecules is very large; this means that $w_{abc}$ is large compared to $\frac{1}{2}$; also that the velocity components between the limits $a\epsilon$ and $(a + 1)\epsilon$, $b\zeta$ and $(b + 1)\zeta$, $c\eta$ and $(c + 1)\eta$ are identical to those between the limits $u$ and $u + du,v$ and $v + dv,\ \ w$ and $w + dw$. This may appear strange at first sight, since the number of gas molecules is finite albeit large, whereas $du$,$dv$, $dw$ are mathematical differentials. But, on closer deliberation this assumption is self-evident. All applications of differential calculus to the theory of gases are based on the same assumption, namely: diffusion, ***internal friction,*** \[bold emphasized by this author, C.B.\], heat conduction, *etc.* In each infinitesimal volume element $dxdydz$ there are still infinitely many gas molecules whose velocity components lie between the limits $u$ and $u + du,\ \ v$ and $v + dv,\ \ w$ and $w + dw$. The above assumption is nothing more than that very many molecules have velocity components lying within these limits for every $u,v,w$.

Consideration of Polyatomic Gas Molecules and External Forces

I will now generalize the formulas obtained so far, by first extending them to so-called polyatomic gas molecules and then including external forces and thereby finally beginning to extend the discussion to any **<u>solid</u>** and **<u>liquid</u>**. \[Bold emphasized by this author, C.B.\] In order not to consider too many examples, I will, in each case, deal with the most important case, where, aside from the equation for kinetic energy, there is no other constraint.

The first generalization can be applied to our formulas without difficulty. So far, we assumed each molecule was an elastic sphere or a material point so that its position in space was entirely defined by three variables (e.g., three orthogonal coordinates). We know that this is not the case with real gas molecules. We shall therefore assume that three coordinates are insufficient to completely specify the position of all parts of a molecule in space; rather *r* variables will be necessary

$p_{1},p_{2},p_{3}\ldots p_{r},$

The so-called generalized coordinates. Three of them, $p_{1},p_{2},p_{3}$ are the orthogonal coordinates of the center of mass of the molecule, the others can be either the coordinates of the individual atoms relative to the center of mass, the angular direction, or whatever specifies the location of every part of the molecule. We will also remove the restriction that only one type of gas molecule is present. We assume instead, that there exists a second type whose every molecule has the generalized coordinates

$\acute{p_{1}}$,$\ {\acute{p}}_{2},\ {\acute{p}}_{3},\ldots\ldots\ldots..{\acute{p}}_{r'}$

For the third type, the generalized coordinates are

$p_{1}^{\ "}\ ,\ p_{2}^{"},\ p_{3}^{"},\ \ldots\ldots.p_{r^{"}}^{"}$

If there are $v + 1$ types of molecules, the generalized coordinates of the final type are

$p_{1}^{(v)},p_{2}^{(v)},p_{3}^{(v)}\ldots p_{r^{(v)}}^{(v)}.$

[p. 41]
The first three coordinates are always the orthogonal coordinates of the center of mass. Of course, the necessary assumption is that many molecules of each type are present. Let $l$ be the total kinetic energy of the first type of gas; $\chi$ is its potential energy[^5] (so that $\chi + l$ is constant if internal forces only are acting). Furthermore

$q_{1},q_{2},q_{3}\ldots q_{r}$

Are the **momentum coordinates** corresponding to $p_{1},p_{2}\ldots p_{r}$. \[bold emphasis by C.B., Note that, here, Boltzmann defines momentum as a new additional axis in his 5-axis coordinate system.\] We can think of $l$ in terms of the coordinates $p_{1},p_{2}\ldots p_{r}$ and their derivatives with respect to time

${\dot{p}}_{1},{\dot{p}}_{2},{\dot{p}}_{3}\ldots{\dot{p}}_{r},$

and, denote the quantities $c_{1}\left( \frac{dl}{d{\dot{p}}_{1}} \right),\ \ c_{2}\left( \frac{dl}{d{\dot{p}}_{2}} \right)$ by $q_{1},q_{2}\ldots,$ where $c_{1},c_{2}\ldots$ are arbitrary constants. I would like to note here that in my essay “Remarks on some problems in the mechanical theory of heat” Section III (Wiss. Abhand. Vol II, reprint 39) the indexed variables designated $p_{i}$ referred to coordinate derivatives, while here they have been designated by $q$; this mistake would probably not have caused any misunderstanding.

We denote with the appropriate accents the analogous quantities for other types of molecules. According to the calculations of Maxwell, Watson, and myself, in a state of thermal equilibrium, the number of molecules for which the magnitudes of $p_{4};p_{5}\ldots p_{r},q_{1},q_{2},q_{3}\ldots q_{r}$ lie between the limits

$p_{4}\ and\ p_{4} + dp_{4};\ {\ p}_{5}\ and\ \ p_{5} + dp_{5}\ \ etc.\ q_{r}\ and\ \ q_{r} + dq_{r}$ (4.117)

Is given by

$Ce^{- h(\chi + l)}dp_{4}dp_{5}\ldots dq_{r}$ (4.118)

Where $C$ and $h$ are constants, independent of $p$ and$q$. Analogous expressions hold of course for the other molecular species with the same value of $h$, but different values of $C$. Exactly the same equation as (4.118) is also obtained using the methods of Sections I and II. Consider all those molecules of the first type, for which the variables $p_{4},p_{5}\ldots q_{r}$ at some time zero lies between the limits (4.117), after a lapse of sometime $t$, the values of the same variables lie between the limits

$P_{4}\ and\ P_{4} + dP_{4},\ \ P_{5}\ and\ P_{5} + dP_{5},\ \ etc.\quad Q_{r}\ and\ Q_{r} + dQ_{r}$ (4.119)

The general principle already invoked, gives the following equation

$dp_{4} \cdot dp_{5}\ldots dq_{r} = dP_{4} \cdot dP_{5}\ldots dQ_{r}$ (4.120)

There is of course also

$dp_{1} \cdot dp_{2}\ldots dp_{3} = dP_{1} \cdot dP_{2}\ldots dP_{3}$ (4.120a)

[p. 42]
So that, in fact, for the variables

``` math
p_{4,\ \ \ }p_{5},\ldots q_{r}
```

The product of their differentials does not change during a constant time interval. Therefore, we must now imagine $v + 1$ urns. In the first are slips of paper, upon which are written all possible values of the variables $p_{4},p_{5}\ldots q_{r}$; and the number of slips that have values within the limits of Equation (4.117) is such that when divided by the product $dp_{4}, \cdot dp_{5}\ldots q_{r}$ it is a constant.

Similarly, for the labeling of the slips with the variables $p_{4}',\ p_{5}'\ldots q_{r}'$ in the second urn, except that for the latter the constant can have a different value. The same applies to the other urns. We draw from the first urn for each molecule of the first type, from the second urn for molecules of the second type, *etc.* We now suppose that the values of the variables for each molecule are determined by the relevant drawings. It is of course entirely chance that determines the state distributions for the gas molecules, and we must first discard those state distributions, which do not have the prescribed value for total kinetic energy. It will then be most likely that the state distribution described by Eq. (4.118) will be drawn, *i.e.*, that one corresponding to thermal equilibrium. The proof of this is straightforward. So, the results found in the first two sections can be readily generalized to this case.

We want to generalize the problem further, assuming that the gas is composed of molecules specified exactly as before. But now so-called external forces are acting, e.g., those like gravity, which originate outside the gas. \[of course, external forces are not limited to gravity, they can be friction forces exerted by other molecules\] For details on the nature of these external forces, and how to treat them, see my treatise “On the thermal equilibrium of gases on which external forces act”[^6]. The essence of the solution to the problem remains the same. Only now, the state distribution will no longer be the same at all points of the vessel containing the gas; therefore $dp_{1} \cdot dp_{2} \cdot dp_{3} = dP_{1} \cdot dP_{2} \cdot dP_{3}$ will no longer hold. We will now understand the generalized coordinates $p_{1},p_{2}\ldots p_{r}$ more generally to determine the absolute position of the molecule in space and the relative position of its constituents.

The notion that $p_{1},p_{2},p_{3}$ are just the orthogonal coordinates of the center of gravity is dropped. The same is true for the molecules of all the other types of gas. There is one further point to notice. Previously the only necessary condition was that throughout the vessel very many molecules of each type were present; now it is required that even in a small element of space, over which the external forces do not vary significantly in either size or direction, very many molecules are present (a condition, incidentally, which must hold for any theoretical treatment of problems where external forces on gases come into play). This is because our method of sampling presupposes that the states of many molecules can be considered equivalent, in the sense that the state distribution is not changed when the states of these molecules are exchanged. The probability of a state distribution is then determined by the number of complexions of which this state distribution is capable.

This is why, for the case just considered, with $v + 1$ molecular species present, $v + 1$ urns must be constructed.

We assume first, that a complexion has been drawn where

$w_{000\ldots} = f(0,0,0,\ldots)\alpha\beta\gamma\ldots$ (4.121)

[p. 43]
molecules whose variables $p_{1},p_{2},\ldots q_{r}$ lie between limits 0 and $\alpha$, 0 and $\beta$, 0 and $\gamma,$ *etc.* Furthermore, exactly

$w_{10000\ldots} = f(\alpha,0,0,\ldots)\alpha\beta\gamma\ldots$ (4.122)

Molecules have the same variables within the limits $\alpha$ and $2\alpha$, 0 and $\beta$, 0 and $\gamma,$ etc., and generally

$w_{abc} = f(a\alpha,b\beta,c\gamma\cdots k\kappa)\alpha\beta\gamma\cdots\kappa$ (4.123)

molecules with variables $p_{1},p_{2},\ldots q_{r}$ between limits

$a\alpha\mspace{6mu} and\mspace{6mu}(a + 1)\alpha,b\beta\mspace{6mu} and\mspace{6mu}(b + 1)\beta\ldots k\kappa\mspace{6mu} and\mspace{6mu}(k + 1)\kappa,$ (4.123)

These limits are so close that we can equate all the values in between, and then it is as if the variable $p_{1}$ could only take the values $0,\ \ \alpha,\ \ 2\alpha,\ \ 3\alpha,$ *etc.*, variable $p_{2}$ could take the values $0,\ \ \beta,\ \ 2\beta,\ \ 3\beta,$ *etc.* Let $n$ be the total number of molecules of the first type. We again distinguish the variables for the other gases by the corresponding accents, so that

$\mathcal{P =}\frac{n!\ n'!\ n^{''}!\ \ldots n^{(v)}!}{\Pi w_{abc\ldots k}!\ \Pi w_{a'b'\ldots k'}'\ \Pi w_{a^{''}b^{''}\ldots k^{''}}^{''}\ \Pi w_{a^{(v)}b^{(v)}\ldots k^{(v)}}^{(v)}!}$ (4.124)

Is the possible number of permutations of the elements of this complexion, which we call the permutability. The products are to be read so that the indices $a,\ \ b\ldots,a',\ \ b'\ldots$ *etc.* run over all possible values, *i.e.*, $- \infty$ to $+ \infty$ for orthogonal coordinates, zero to $2\pi$ for angular coordinates, and so on. Consider first, the case where $p_{1}$ really can take only the values $0,\ \ \alpha,\ \ 2\alpha,\ \ 3\alpha,\ldots$, and similarly with the other variables; then expression (4.124) is just the number of complexions this state distribution could have; this number is, according to the assumptions made above a measure of the probability of the state distribution. The variables $w$ and $n$ are all very large; we can again, therefore, replace $w!$ with $\sqrt{2\pi\ }(w/e)^{w}$. We also denote the sum

``` math
n\ln n + n'\ln n' + \ldots n^{(v)}\ln n^{(v)}
```

By $N$, so we can also replace $n!$ by $\sqrt{2\pi}\ (n/e)^{n}$ and then immediately take the logarithm

$\ln\mathcal{P} = N - C\ln 2\pi - \left\lbrack \sum_{}^{}w_{ab\ldots} \cdot \ln w_{ab\ldots} + \sum_{}^{}w_{a'b'\ldots}' \cdot \ln w_{a'b'\ldots}' + \ldots \right\rbrack.$ (4.125)

The sums are to be understood in the same sense as the products above. $2C$ is the number of factorials in the denominator of Equation (4.124) minus $v + 1$. Let us now substitute the expression (4.123) for the variables $w$ into Equation (4.125) and then take the limit of infinitesimal $\alpha,\ \ \beta,\ \ \gamma\ldots$

[p. 44]
Omitting unnecessary constants, the magnitude we obtain for the permutability measure, denoted by $\Omega$, is

$\Omega = - \lbrack\int_{}^{}{\int_{}^{}\ldots}f\left( p_{1},p_{2}\ldots q_{r} \right)\ \ln f\left( p_{1},p_{2}\ldots q_{r} \right)\ dp_{1}dp_{2}\ldots dq_{r} + \int_{}^{}{\int_{}^{}{\ldots f}}\left( p_{1}',p_{2}'\ldots q_{r'}' \right)\ln f\left( p_{1}',p_{2}'\ldots q_{r'}' \right)\ d{p'}_{1}d{p'}_{2}\ldots d{q'}_{r'} + \ldots\rbrack$ (4.126)

The integration is to extend over all possible values of the variables. I have in my paper “On the thermal equilibrium of gases on which external forces act.” demonstrated that the expression in the square brackets is at a minimum for a gas in a state of thermal equilibrium; including, of course, the kinetic energy constraint equation.

On the Conditions for the Maximum of the Power-Exponent Free Product Determining the State Distribution Function

Before I go into the treatment of the second law, I want to concisely treat a problem whose importance I believe I have shown in Section I, in the discussion of the work of Mr. Oskar Emil Meyer on this subject; namely the problem of finding the maximum of the product of the probabilities of all possible states. However, I want to deal with this problem only for mono-atomic gases, and with no other constraint than the equation for the kinetic energy. We first consider the simplest case where only a discrete number of kinetic energy values, $0,\ \ \epsilon,\ \ 2\epsilon\ldots p\epsilon$ are possible, and to start we use kinetic energies, not velocity components, as variables. We again denote by $w_{0},w_{1},{\ w}_{2}\ldots w_{v}$ the number of molecules with kinetic energy $0,\ \ \epsilon,\ \ 2\epsilon\ldots p\epsilon$.

If we treat the subject in the usual way, the following relationship holds: The quantity

$B = w_{0} \cdot w_{1} \cdot w_{2}\ldots w_{p}$ (4.127)

Or, if you prefer, the quantity

$\ln B = \ln w_{0} + \ln w_{1} + \ln w_{2} + \ldots\ln w_{p}$ (4.128)

Must be a maximum, with the constraints

$n = w_{0} + w_{1} + w_{2} + w_{2}\ldots + w_{p}$ (4.129)

And

$L = \left( w_{1} + 2w_{2} + 3w_{3} + \cdots + pw_{p} \right)\epsilon.$ (4.130)

If to Equation (4.128) we add Equation (4.129) multiplied by $h$ and add Equation (4.130) multiplied by $k$, then set the partial derivatives of the sum with respect to $w_{0},w_{1},w_{2}\ldots$ equal to zero, we obtain the equations

$\frac{1}{w_{0}} + h = 0,\ \ \ \ \ \frac{1}{w_{1}} + h + k = 0,\ \ \ \ \frac{1}{w_{2}} + h + 2k = 0\ etc.$ (4.131)

[p. 45]
From which, by elimination of the constants $h$ and $k$

$\frac{1}{w_{1}} - \frac{1}{w_{0}} = \frac{1}{w_{2}} - \frac{1}{w_{1}} = \frac{1}{w_{3}} - \frac{1}{w_{2}} = \ldots$ (4.132)

Or

$\frac{1}{w_{0}} = a,\ \ \ \frac{1}{w_{1}} = a + b,\ \ \ \frac{1}{w_{2}} = a + 2b,\ \ \ \ldots\frac{1}{w_{p}} = a + pb.$ (4.133)

Substituting these values into Equations (4.129) and (4.130) the two constants $a$ and $b$ can be determined:

$n = \frac{1}{a} + \frac{1}{a + b} + \frac{1}{a + 2b} + \cdots + \frac{1}{a + pb}$ (4.134)

$L = \frac{\epsilon}{a + b} + \frac{2\epsilon}{a + 2b} + \frac{3\epsilon}{a + 3b} + \cdots + \frac{p\epsilon}{a + pb}$ (4.135)

The direct determination of the two unknowns $a$ and $b$ from these equations would be extremely lengthy. The method of *Regula falsi* would provide a more rapid solution for each special case; I have not troubled myself with such calculations but will give here only a general discussion of how the expected solutions can be easily obtained, keeping in mind that these methods can only provide an approximation solution to the problem, since only positive integers are allowed, but fractional values are not. The first point to note is that the problem ceases to have any meaning as soon as the product $p \cdot (p + 1)/2$ is greater than $L/\epsilon$. Because then it necessarily follows that one of the $w's$, and so also the product $B$, is zero.

Then there is no question of a maximum value for $B$. For the problem to make any sense, an excessive value for the kinetic energy cannot be possible. If

$p \cdot \frac{p + 1}{2} = \frac{L}{\epsilon}$ (4.136)

Then all the $w's$ from $w_{0}$ onwards must be equal to one for $B$ to be non-zero. A greater variation in values can occur only if smaller values of $p$ are chosen. Then, when $n$ is large the above equations provide usable approximations. First, $a$ will be significantly smaller than $b$, so $w_{0}$ is very large, and $w_{1}$ will be much smaller; $w_{2}$ will be close to${\ \ w}_{1}/2$, $w_{3}$ will be close to $2w_{2}/3$ *etc.* In general, the decrease in the variable $w$ with an increasing index will be fairly insignificant when the maximum of $w_{0} \cdot w_{1} \cdot w_{2}\ldots$ is sought, rather than the maximum of $w_{0}^{w_{0}}{\ \ w}_{1}^{w_{1}}{\ \ w}_{2}^{w_{2}}\ldots$. Given much smaller $p$ values, the value of $a$ is not much less than $b$, so $w_{0}$ is also not that much larger than the other $w's$; then $w_{2}$ is greater than $w_{1}/2$, $w_{3}$ is greater than $(2/3)w_{2}$ *etc.* The decrease of $w$ with increasing index, it is even less. Decreasing $p$ still further, $a$ will dominate, and there will be hardly any decrease in $w$ with increasing index. Finally, $b$ becomes negative, and the size of $w$ will even increase with increasing index. The following cases provide examples, for each of the integer values of the $w's$ which maximize $B$ are given.

$n = 30,\ \ L = 30\epsilon,\ \ p = 5,\ \ w_{0} = 17,\ \ w_{1} = 5,\ \ w_{2} = 3,\ \ w_{3} = 2,\ \ w_{4} = 2,\ \ w_{5} = 1.$ $n = 31,\ \ L = 26\epsilon,\ \ p = 4,\ \ w_{0} = 18,\ \ w_{1} = 6,\ \ w_{2} = 3,\ \ w_{3} = 2,{\ \ w}_{4} = 2.$ $n = 40,\ \ L = 40\epsilon,\ \ p = 5,\ \ w_{0} = 23,\ \ w_{1} = 7,\ \ w_{2} = 3,\ \ w_{3} = 3,\ \ w_{4} = 2,\ \ w_{5} = 2.$ $n = 40,\ \ L = 40\epsilon,\ \ p = 6,\ \ w_{0} = 24,\ \ w_{1} = 6,\ \ w_{2} = 3,{\ w}_{3} = 3,\ \ w_{4} = 2,\ \ \ w_{5} = 1,\ \ w_{6} = 1.$ $n = 18,\ \ L = 45\epsilon,\ \ p = 5,\ \ w_{0} = 3,\ \ \ {\ w}_{1} = 3,\ \ \ w_{2} = 3,\ \ w_{3} = 3,{\ \ w}_{4} = 3,\ \ w_{5} = 3.$ $n = 23,\ \ \ L = 86\epsilon,\ p = 5,\ {\ \ \ w}_{0} = 1,{\ \ \ w}_{1} = 2,\ \ w_{2} = 2,\ \ w_{3} = 3,\ \ w_{4} = 4,\ \ \ w_{5} = 11.$

(4.137)

[p. 46]
Let us now turn to the case where the value of the kinetic energy is continuous; first, consider the kinetic energy $x$ as the **independent variable \[**bold emphasized by this author\], so the problem, in our view is the following: The expression

$Q = \int_{0}^{P}{\ln f}(x)dx$ (4.138)

Becomes a maximum, while at the same time

$n = \int_{0}^{P}f(x)dx\quad and\quad L = \int_{0}^{P}xf(x)dx$ (4.139)

are constant. $P$ is also constant. I have purposefully set the upper integration limit to $P$, not $\infty$. It is then still straightforward to allow $P$ to increase more and more. Proceeding accordingly, we obtain:

$\delta\int_{0}^{P}\lbrack\ln x + h\ f(x) + kx\ f(x)\rbrack\ dx = \int_{0}^{P}\left\lbrack \frac{1}{f} + h + kx \right\rbrack\ dx\ \delta f = 0$ (4.140)

From which it follows

$f = - \frac{1}{h + kx} = \frac{1}{a + bx}$ (4.141)

If we set $h = - a;\ \ k = - b$. To determine these two constants, we use the equations

$n = \int_{0}^{P}f(x)\ dx = \frac{1}{b}{\ ln}\frac{a + bP}{a},$ (4.142)

$L = \int_{0}^{P}xf(x)\ dx = \frac{P}{b} - \frac{a}{b_{2}}\ln\frac{a + bP}{a},$ (4.143)

Which, writing $a/b$ as $\alpha$, leads to:

$L + \alpha n = \frac{P}{b},\ \ \ \ bn = \ln\left( 1 + \frac{P}{\alpha} \right)$ (4.144)

And also

$(L + \alpha n)\ln\left( 1 + \frac{P}{\alpha} \right) = Pn.$ (4.145)

From this transcendental equation, $\alpha$ must be determined, from which it is easy to obtain $a$ and $b$. Since $Pn$ is the kinetic energy that the gas would have if every molecule in it had the maximum possible kinetic energy $P$, we see immediately that $Pn$ is infinitely greater than $L$. $L/n$ is the average kinetic energy of a molecule. It is then easy to verify that $P/\alpha$ cannot be finite because then $Pn/\alpha n$ would be finite and in the expression $(L + \alpha n),\ \ \ L$ could be neglected. But then in Equation (4.145), only $P/\alpha$ terms would remain, and only vanishingly small values of this term could satisfy the equation, which is inconsistent with the original assumption. Nor can $P/\alpha$ be vanishingly small because then $L$ would again be vanishingly small compared to $\alpha n$. Furthermore

$\ln\left( 1 + \frac{P}{\alpha} \right)$ (4.146)

[p. 47]
Could be expanded in powers of $P/\alpha$, and the Equation (4.145) would yield a finite value for $P/\alpha$. There remains only the possibility that $P/\alpha$ is very large. Since

$\frac{\alpha n}{Pn}\ln\frac{Pn}{\alpha n}$

vanishes, Equation (4.145) gives

$\alpha = \frac{a}{b} = pe^{- \frac{nP}{L}},$ (4.147)

from which follows:

$b = \frac{P}{L},\ \ \ \ \ \quad a = \frac{p^{2}}{L}e^{- \frac{nP}{L}}$ (4.148)

By the approach used in this section, using the mean kinetic energy of a molecule, these equations show that in the limit of increasing $p,W,L$ the probability of dispersion in kinetic energy remains indeterminate. We now want to consider a second, more realistic problem. We take the three velocity components $u,\ \ v,\ \ w$ parallel to the three coordinate axes as the **independent variables** \[bold emphasized by this author\], and find the maximum of the expression

$Q = \int_{- \infty}^{+ \infty}{\int_{- \infty}^{+ \infty}{\int_{- \infty}^{+ \infty}{\ln f}}}(u,v,w)dudvdw,$ (4.149)

While simultaneously the two expressions

$n = \int_{- \infty}^{+ \infty}{\int_{- \infty}^{+ \infty}{\int_{- \infty}^{+ \infty}f}}(u,v,w)dudvdw,$ (4.150)

$L = \int_{- \infty}^{+ \infty}{\int_{- \infty}^{+ \infty}{\int_{- \infty}^{+ \infty}(}}u^{2} + v^{2} + w^{2})\ f(u,v,w)\ dudvdw$ (4.151)

remain constant, integrating over $u,v,w$. If the velocity magnitude is

$\omega = \sqrt{u^{2} + v^{2} + w^{2}}$ (4.152)

In addition, its direction is given by the two angles $\theta$ and $\varphi$ (length and breadth[^7]); we have as is well known

$dudvdw = \omega d\omega\sin\theta d\theta d\varphi,$ (4.153)

Hence

$Q = 4\pi\int_{0}^{P}{\ln f}(\varrho)\varrho^{2}d\varrho$ (4.154)

$n = 4\pi\int_{0}^{P}\varrho^{2}f(\varrho)\ d\varrho$ (4.155)

$L = 4\pi\int_{0}^{P}\varrho^{4}f(\varrho)\ d\varrho$ (4.156)

[p. 48]
If there are no external forces\[ **like friction or body forces, C.B.** \], then clearly $f(u,v,w)$ is independent of the direction of the velocity. Instead of integrating to infinity, we intentionally integrate to a finite value of$\ P$. Evaluating $f(\varrho)$ just as we did for $f(x)$ earlier, we obtain

$f(\varrho) = - \frac{1}{h + k\varrho^{2}} = \frac{1}{a^{2} + b^{2}\varrho^{2}}$ (4.157)

Where we set $- h = a^{2}$ and $- k = b^{2}$. The two constants $a$ and $b$ are to be determined from Equations (4.155) and (4.156) which become, given the value of $f(\varrho)$:

$n = 4\pi\int_{0}^{P}\frac{\varrho^{2}d\varrho}{a^{2} + b^{2}\varrho^{2}} = 4\pi\left( \frac{P}{b^{2}} - \frac{a}{b^{3}}arctg\frac{bP}{a} \right)$ (4.158)

$L = 4\pi\int_{0}^{P}\frac{\varrho^{4}d\varrho}{a^{2} + b^{2}\varrho^{2}} = \frac{4\pi P^{3}}{3b^{2}} - \frac{a^{2}}{b^{2}}n$ (4.159)

From the last equation, we get

$\frac{4\pi}{b^{2}} = \frac{3}{P^{3}}\left( L + \frac{a^{2}}{b^{2}}n \right).$ (4.160)

Substituting this equation into the first equation of (4.159) gives

$n = 3\left( \frac{L}{P^{2}} + \frac{a^{2}}{b^{2}P^{2}}n \right)\left( 1 - \frac{a}{Pb}arctg\frac{bP}{a} \right).$ (4.161a)

If however $b_{2}$ is negative, we put $- b_{2}$ instead of $b_{2}$ and obtain:

$f(\varrho) = \frac{1}{a^{2} - b^{2}\varrho^{2}},$

$n = 4\pi\left( - \frac{P}{b^{2}} + \frac{a}{2b^{3}}\ ln\left( \frac{a + bP}{a - Pb} \right) \right)$

$L = - \frac{4\pi P^{3}}{3b^{2}} + \frac{a^{2}}{b^{2}}n$

$n = 3\left( \frac{L}{P^{2}} - \frac{a^{2}n}{b^{2}P^{2}} \right)\left( 1 - \frac{a}{2bP}\ln\left( \frac{a + bP}{a - Pb} \right) \right)$ (4.161b)

[p. 49]
From Equations (4.161a) and (4.161b) one first has to calculate the ratio $a/b$; and by the same means by which Equation (4.145) was analyzed, we first determine whether $bP/a$ is infinitely small, finite, or infinitely large, the only difference being in Equation (4.161a) every infinitesimal variation of $L/nP^{2}$ occurs. However, I will not discuss the point further, except to note that as $n$ and $P$ grow larger; one also cannot get a result, which depends only on the average kinetic energy. Also, I will not discuss in detail those cases where there are other constraint equations besides the equation for kinetic energy, as this would lead me too far afield. \[C.B. Having other constraints would not lead to any more permutations, but actually less number of permutations\]

To provide a demonstration of how general the concept of the most probable state distribution of gas molecules is, here I supply another definition for it. Suppose again that each molecule can only have a discrete number of values for the kinetic energy, $0,\ \ \epsilon,\ \ 2\epsilon,\ \ 3\epsilon\ldots\infty$. The total kinetic energy is $L = \lambda\epsilon$. We want to determine the kinetic energy of each molecule in the following manner: We have in an urn just as many identical balls $(n)$ as molecules present. Every ball corresponds to a certain molecule. We now make $\lambda$ draws from this urn, returning the ball to the urn each time. The kinetic energy of the first molecule is now equal to the product of $\epsilon$ and the number of times the ball corresponding to this molecule is drawn. The kinetic energies of all other molecules are determined analogously. We have produced a distribution of the kinetic energy $L$ among the molecules (a complexion). We again make $\lambda$ draws from the urn and produce a second complexion, then a third, *etc.* many times $(J)$, and produce $J$ complexions. We can define the most probable state distribution in two ways: First, we find how often in all $J$ complexions a molecule has kinetic energy 0, how often the kinetic energy is $\epsilon,\ \ 2\epsilon,\ \$ *etc.,* and say that the ratios of these numbers should provide the probabilities that a molecule has kinetic energy$0,\ \ \epsilon,\ \ 2\epsilon$, *etc*. at the thermal equilibrium. Second, for each complexion, we form the corresponding state distribution. If some state distribution is composed of $\mathcal{P}$ complexions, we then denote the quotient $\mathcal{P/}J$ as the probability of the state distribution. At first glance, this definition of a state distribution seems very plausible. However, we shall presently see that this should not be used, because, under these conditions, the distribution whose probability is the greatest would not correspond to thermal equilibrium. \[C. B.: Boltzmann does not justify or explain this statement. However, later Planck does show that the highest probability is the equilibrium and uses $P/J$. \] It is easy to cast the hypothesis that concerns us into formulas. First of all, we want to discuss the first method of probability determination. We consider the first molecule, and assume that $\lambda$ draws were made; the probability that the first molecule was picked in the first draw is $1/n$; however, the probability that another ball was drawn is $(n - 1)/n$. Thus the probability that on the $1^{st},2^{nd},3^{rd}\ldots k^{th}$ draws the molecule corresponding to the first ball has been picked, and then a different ball for each of the following is given by

$\left( \frac{1}{n} \right)^{k}\left( \frac{n - 1}{n} \right)^{\lambda - k} = \left( \frac{n - 1}{n} \right)^{\lambda} \cdot \left( \frac{1}{n - 1} \right)^{k}$ (4.162)

Likewise, is the probability that the ball corresponding to the first molecule is picked on the$1^{st},2^{nd},3^{rd}\ldots(k - 1)^{th}$, and then $(k + 1)^{th}$ draws *etc.* The probability that the ball corresponding to the first molecule is picked for any arbitrary $k$ draws and not for the others is

$w_{k} = \frac{\lambda!}{(\lambda - k)!\ k!}\left( \frac{n - 1}{n} \right)^{\lambda}\left( \frac{1}{n - 1} \right)^{k}.$ (4.163)

[p. 50]
This probability, that a molecule has then kinetic energy $k\epsilon$ is exactly the same for all the other molecules. Using again the approximation formula for the factorial, we obtain

$w_{k} = \sqrt{\frac{1}{2\pi}} \cdot \left( \lambda\frac{n - 1}{n} \right)^{\lambda} \cdot \frac{1}{\sqrt{\left( 1 - \frac{k}{\lambda} \right) \cdot k}}\left\lbrack \frac{\lambda - k}{(n - 1)k} \right\rbrack^{k} \cdot (\lambda - k)^{- \lambda},$ (4.164)

This shows that the probability of the larger kinetic energies is so disproportionately important that the entire expression does not approach a clearly identifiable limit with increasing $k,\ \ \lambda,\ \ 1/\epsilon,$ and $n$. We will now proceed to the second possible definition of the most probable state distribution. We need to consider all $J$ complexions that we have formed by $J$ drawings of $\lambda$ balls from our urn. One of the various possible complexions consists of $\lambda$ drawings of the ball corresponding to the first ball. We want to express this complexion symbolically by $m_{1}^{\lambda} \cdot m_{2}^{0} \cdot m_{3}^{0}\ldots m_{n}^{0}$. A second complexion, with $\lambda - 1$ draws of the ball corresponding to the first molecule, and one draw of the ball corresponding to the second molecule we want to express as

``` math
m_{1}^{\lambda - 1} \cdot m_{2}^{1} \cdot m_{3}^{0}\ldots m_{n}^{0}
```

We see that the different possible complexions are expressed exactly by various components; the sum of these appears as the power series

$(m_{1} + m_{2} + m_{3} + \cdots + m_{n})^{\lambda}$ (A)

That is developed according to the polynomial theorem. The probability of each such complexion is thus exactly proportional to the coefficient of the corresponding power series term when you first form the product

$(m_{1}' + m_{2}' + \cdots + m_{n}')(m_{1}^{''} + m_{2}^{''} + \cdots + m_{n}^{''})\cdots(m_{1}^{(\lambda)} + m_{2}^{(\lambda)} + \cdots + m_{n}^{(\lambda)})$

Finally omit from this product the upper indexes, which then generate a term exactly proportional to the polynomial coefficient. Then the symbols $m_{1}' \cdot m_{3}^{''} \cdot m_{7}^{'''}\ldots$ we understand that the first pick corresponded to the first molecule, the second pick corresponded to the third molecule, on the third pick the ball corresponding to the seventh molecule was picked out, *etc*. All possible products of the variables $m_{1}',m_{1}^{''},m_{2}'$ *etc.* represent equi-probable complexions. We want to know how often among all the terms of the power series (A) (whose total number is$n^{\lambda}$); there occur terms whose coefficients contain any one state distribution. For example, consider the state distribution where one molecule has all the kinetic energy, and all others have zero kinetic energy. This state distribution appears to correspond to the following members of the power series (A)

``` math
m_{1}^{\lambda} \cdot m_{2}^{0} \cdot m_{3}^{0},\ldots,m_{1}^{0} \cdot m_{2}^{\lambda} \cdot m_{3}^{0},\ldots,m_{1}^{0} \cdot m_{2}^{0} \cdot m_{3}^{\lambda}\ldots\ etc.
```

With ‘undivided’$\ \lambda$. Similarly, for the state distribution in which $w_{0}$ molecules have kinetic energy zero, $w_{1}$ molecules have kinetic energy $\epsilon,{\ \ w}_{2}$ molecules have kinetic energy $2\epsilon$, *etc.* there are

``` math
\frac{\lambda!}{w_{0}!w_{1}!w_{2}!\ldots w_{\lambda}!}
```

[p. 51]
Members of the power series (A). Each of these elements has the same polynomial coefficient, and that is identical to

``` math
\frac{\lambda!}{(0!)^{w_{0}!} \cdot (1!)^{w_{1}!} \cdot (2!)^{w_{2}!}\ldots\ (\lambda!)^{w_{\lambda}!}}
```

In summary, therefore, according to the now accepted definition, the probability of this state distribution is

``` math
\frac{(\lambda!)^{2}}{n^{\lambda}} \cdot \frac{1}{w_{0}!w_{1}!w_{2}!\ldots w_{\lambda}!} \cdot \frac{1}{(0!)^{w_{0}} \cdot (1!)^{w_{1}} \cdot (2!)^{w_{2}}\ldots(\lambda!)^{w_{\lambda}!}}
```

However, the maximization of this quantity also does not lead to the state distribution corresponding to thermal equilibrium.

**Relationship of the Entropy to That Quantity Which I Have Called the Probability Distribution**

When considering this relationship, let us initially deal with the simplest and clearest case, by first investigating a monoatomic gas on which no external forces act. In this case, formula (4.103) of section II applies. To give it full generality, however, this formula must also include the $x,y,z$ coordinates of the position of the molecule.\[Note by C.B., LB considers the new axis linearly independent of space-time\]. The maximum of such a generalized expression (4.103) then yields, not only the distribution of the velocity components of the gas molecules, which was sufficient for the case considered there but also the distribution of the whole mass of gas in an enclosing vessel, where there it was taken for granted that the gas mass fills the vessel uniformly.

The generalization of (4.103) for the permutability measure can be easily obtained from Equation (4.126) by substituting $x,y,z,u,v,w$ for $p_{1},p_{2}\ldots q_{r}$ and simply omitting the terms with accented variables. It reads as follows:

$\Omega = - \int_{}^{}{\int_{}^{}{\int_{}^{}{\int_{}^{}{\int_{}^{}{\int_{}^{}f}}}}}(x,y,z,u,v,w)\ln f(x,y,z,u,v,w)dxdydzdudvdw,$ (4.165)

where $f(x,y,z,u,v,w)dxdydzdudvdw$ is the number of gas molecules present for which the six variables $x,y,z,u,v,w$ lie between the limits $x$ and $x + dx$, $y$ and $y + dy$, $z$ and $z + dz\ldots$ *etc. \[u and u + du, v and v + dv\]* $w$ and $w + dw$ and the integration limits for the velocity are between $- \infty$ and $+ \infty$, and for the coordinates over the dimensions of the vessel in which the gas exists. If the gas was not previously in thermal equilibrium, this quantity must grow. We want to compute the value this quantity has when the gas has reached the state of thermal equilibrium. Let $V$ be the total volume of the gas, $T$ be the average kinetic energy of a gas molecule, and $N$ be the total number of molecules of the gas; finally, $m$ is the mass of a gas molecule. There is then for the state of thermal equilibrium

$f(x,y,z,u,v,w) = \frac{N}{V(\frac{4\pi T}{3m})^{3/2}} \cdot e^{- \frac{3m}{4T}(u^{2} + v^{2} + w^{2})}.$ (4.166)

Substituting this value into Equation (4.165) gives

$\Omega = \frac{3N}{2} + N\ln\left\lbrack V\left( \frac{4\pi T}{3m} \right)^{\frac{3}{2}} \right\rbrack - N\ln N$ (4.167)

[p. 52]
If by $dQ$ we denote the differential heat supplied to the gas, where

$dQ = NdT + pdV$ (4.168)

And

$pV = \frac{2N}{3} \cdot T.$ (4.169)

$p$ is the pressure per unit area, the entropy of the gas is then:

$\int_{}^{}\frac{dQ}{T} = \frac{2}{3}N \cdot \ln\left( V \cdot T^{\frac{3}{2}} \right) + C.$ (4.170)

Since $N$ is regarded as a constant, with a suitable choice of constant

$\int_{}^{}\frac{dQ}{T} = \frac{2}{3}\Omega$ (4.171)

It follows that for each so-called reversible change of state, wherein in the infinitesimal limit the gas stays in equilibrium throughout the change of state, the increase in the Permutability measure $\Omega$ multiplied by $\frac{2}{3}$ is equal to $\int_{}^{}dQ/T$ taken over the state change, *i.e.*, it is equal to the entropy increment. Whereas in fact when a very small amount of heat $dQ$ is supplied to a gas, its temperature and volume increase by $dT$ and $dV$. Then it follows from Equations (4.168) and (4.169)

$dQ = NdT + \frac{2N}{3V} \cdot TdV$ (4.172)

while from Equation (4.167) it is found that:

$d\Omega = + N\frac{dV}{V} + \frac{3N}{2} \cdot \frac{dT}{T}.$ (4.173)

It is known that if in a system of bodies many reversible changes are taking place, then the total sum of the entropy of all these bodies remains constant. On the other hand, if among these processes are ones that are not reversible, then the total entropy of all the bodies must necessarily increase, as is well known from the fact that $\int_{}^{}dQ/T$ integrated over a non-reversible cyclic process is negative. According to Equation (4.171), the sum of the permutability measures of the bodies $\Sigma\Omega$ and the total permutability measure must have the same increase. Therefore, at thermal equilibrium the magnitude of the permutability measure times a constant is identical to the entropy, within an additive constant; but it also retains meaning during a non-reversible process, continually increasing.

We can establish two principles: The first refers to a collection of bodies in which various state changes have occurred, at least some of which are irreversible, e.g., where some of the bodies were not always in thermal equilibrium. If the system was in a state of thermal equilibrium before and after all these changes, then the sum of the entropies of all the bodies can be calculated before and after those state changes without further ado, and it is always equal to 2/3 times the permutability measure of all the bodies. The first principle is that the total entropy after the state changes is always greater than before it. The same is, of course, true of the permutability measure. The second principle refers to a gas that changes state without requiring that it begin and end in thermal equilibrium. Then the entropy of the initial and final states is not defined, but one can still calculate the quantity, which we have called the permutability measure; and that is to say that its value is necessarily larger after the state change than before. We shall presently see that the latter proposition can be applied without difficulty to a system of several gases, and it can be extended as well to polyatomic gas molecules, and when external forces are acting. For a system of several gases, the sum of the individual gas permutability measures must be defined to be the permutability measure of the system; if one introduces on the other hand the number of permutations itself, then the number of permutations of the system would be the product of the number of permutations of the constituents. If we assume the latter principle applies to anybody, then the two propositions just discussed are special cases of a single general theorem, which reads as follows:

[p. 53]
***We consider <u>any system</u> of bodies that undergoes some state changes, without requiring the initial and final states to be in thermal equilibrium. Then the total permutability measure for the bodies continually increases during the state changes and can remain constant only so long as all the bodies during the change of state remain infinitely close to thermal equilibrium (reversible state changes.)***

\[C.B.: It is important to point out that here Boltzmann drops the term “gas” in his theorem. Because there is nothing in his formulation that restricts it to gases. The liquid and solid states of matter will introduce additional constraints on the possible komplexions, but not less than gases. As a result, his permutability measure is an upper bound for all possibilities\]\]

To give an example, we consider a vessel divided into two halves by a very thin partition. The remaining walls of the vessel should also be very thin so that the heat they absorb can be neglected, and surrounded by a substantial mass of other gas. One-half of the vessel should be completely filled with gas, while the other is initially completely empty. Suddenly pulling away from the divider, which requires no significant work, causes that gas to spread at once throughout the vessel. Calculating the permutability measure for the gas, we find that this increases during this process, without changes in any other body. Now the gas is compressed in a reversible manner to its old volume by a piston. To achieve this manipulation, we can, if we want assume that the piston is created by a surrounding dense gas enclosed in infinitely thin walls. This gas is unchanged except that it moves down in space.

Since the permutability measure does not depend on the absolute position in space, the permutability measure of the gas driving the piston does not change. The amount of gas inside the vessel decreases to the initial value since this gas has gone through a cyclic process. However, since this was not reversible, $\int_{}^{}dQ/T$ integrated over this cycle is not equal to the difference between the initial and final values of the entropy, but it is smaller due to the uncompensated transformation in the expansion. In contrast, heat is transferred to the surrounding gas. So, for this process, the permutability measure of the surrounding gas is increased by as much as that of the enclosed gas in the vessel during the first process. Since the latter mass of gas went through a cyclic process, its entropy decreased by as much during the second process as it increased during the first, but not by $\int_{}^{}dQ/T$; and because the second process was reversible, the entropy of the surrounding gas increased as much as the enclosed gas’s decreased. The result is, as it has to be, that the sum of the permutability measures of all bodies of gas has increased. For a gas that moves at a constant speed in the direction of the $x$-axis[^8]

$f(x,y,z,u,v,w) = V\frac{N}{\sqrt{\left( \frac{4\pi T}{3m} \right)^{3}}} \cdot e^{- \frac{3m}{4T}((u - \alpha)^{2} + v^{2} + w^{2})}.$ (4.174)

[p. 54]
If we substitute this expression into Equation (4.165) we get exactly Equation (4.167) again. Thus, the translational movement of a mass of gas does not increase its permutability measure. And, the same is true for the kinetic energy arising from any other net mass movement (molar movement); because it arises from the progression of the individual volume elements and their deformations and rotations which are of a higher order, - infinitely small - and therefore entirely negligible. Here we obviously ignore the changes in the permutability measure due to internal friction or temperature changes connected with those molecular motions. The temperature $T$ of the moving gas is understood to mean half of the average value of $m\lbrack(u - \alpha)^{2} + v^{2} + w^{2}\rbrack$. So, if **frictional** \[bold emphasis by CB\] and temperature changes are not present, (e.g., if a gas, together with its enclosing vessel falls freely) a net mass movement does not affect the permutability measure until its kinetic energy is converted into heat, which is why molar motion is known as the heat of infinite temperature.

Let us now move on to a mono-atomic gas on which gravity acts. The permutability measure is represented by the same equation (4.126) but instead of the generalized coordinates, we again introduce $x,\ \ y,\ \ z,\ \ u,\ \ v,\ \ w$. Equation (4.126) thus gives us a value for $\Omega$ which is exactly the same as Equation (4.165). In the case of thermal equilibrium, one has

$f(x,y,z,u,v,w) = Ce^{- \frac{3}{2T}\left( gz + \frac{mw^{2}}{2} \right)}$ (4.175)

Where $\omega^{2} = u^{2} + v^{2} + w^{2}$. The constant $C$ is determined by the density of the gas. One has e.g., a prismatic-shaped vessel of height $h$, with a flat, horizontal bottom surface with area $= q$. Further, let $N$ be the total number of gas molecules in the vessel, and $z$ denote the height of a gas molecule from the bottom of the vessel, then

$C = \frac{N}{\left( \frac{4\pi T}{3m} \right)^{\frac{3}{2}} \cdot q\int_{0}^{h}e^{- \frac{3gz}{2T}}dz} = \frac{N}{\left( \frac{4\pi T}{3m} \right)^{\frac{3}{2}} \cdot q \cdot \frac{2T}{3g}\left( 1 - e^{- \frac{3gh}{2T}} \right)}$ (4.176)

From which it follows:

$\Omega = \frac{3N}{2} + N\ln\left( \frac{4\pi T}{3m} \right)^{3/2} + N\ln q + N\ln\frac{2T}{3g}\left( 1 - e^{- \frac{3gh}{2T}} \right) + N\left( 1 - \frac{3ghe^{- \ \frac{3gh}{\ \ 2T}}}{2T\left( 1 - e^{\frac{3gh}{2T}} \right)} \right) - N\ln N$ (4.177)

It is immediately apparent from the last formula that when a mass of gas falls a bit lower, without otherwise changing, that does not change its $\Omega$ value a bit. (Of course, gravity acts as a constant downward force, and its increase with the approach to the earth’s center is neglected, which is always the case in heat theory problems.)

[p. 55]
Let us go now to the most general case of an arbitrary gas on which any external force acts, so we again apply Equation (4.126). However, so that the formulas are not too lengthy, let only one type of gas be present in the vessel. The permutability measure of a gas mixture can then be found without difficulty since it is simply equal to the sum of the permutability measures each component would have if present in the vessel alone. For thermal equilibrium, then

$f = \frac{Ne^{- h(\chi + L)}}{\int_{}^{}{\int_{}^{}e^{- h(\chi + L)}}}do\ dw,$ (4.178)

Where $\chi$ is the potential energy, $L$ is the kinetic energy of a molecule, $N$ is the number of molecules in the vessel, where

$do = dp_{1}dp_{2}\ldots dp_{r},\quad\ \ \ \ dw = dq_{1}dq_{2}\ldots dq_{r}$ (4.179)

It therefore follows:

$\Omega = - \int_{}^{}{\int_{}^{}f}\ln fdo\ dw = - N\ln N + N\ln{\int_{}^{}{\int_{}^{}e^{- h(\chi + L)}}}do\ dw + hN\ \overline{\chi} + \frac{rN}{2}$ (4.180)

In the penultimate term, $\bar{\chi}$ is the average potential energy of a molecule, whose magnitude is

$\frac{1}{N}\int_{}^{}{\int_{}^{}\chi}f\ dodw = \frac{\int_{}^{}{\int_{}^{}\chi}e^{- h(\chi + L)}\ dodw}{\int_{}^{}{\int_{}^{}{e^{- h(\chi + L)}\ }}dodw}$ (4.181)

The last term can be found by taking into account that

$L = \frac{\int_{}^{}{\int_{}^{}L}e^{- h(\chi + L)}\ dodw}{\int_{}^{}{\int_{}^{}{e^{- h(\chi + L)}\ }}dodw} = \frac{r}{2h}\$ (4.182)

(In respect of the above, see the already cited book of Watson, pp 36 and 37). The second term on the right of Equation (4.180) can be further transformed if one introduces instead of $q_{1},q_{2}\ldots q_{r}$ the variables $s_{1},s_{2}\ldots s_{r}$, which have the property that the term $L$ is reduced to $s_{1}^{2} + s_{2}^{2} + \cdots s_{r}^{2}$. We then denote by $\Delta$ the Jacobian

``` math
\sum_{}^{} \pm \frac{dq_{1}}{ds_{1}}\frac{dq_{2}}{ds_{2}}\ldots\frac{dq_{r}}{ds_{r}}
```

So then

$\int_{}^{}{\int_{}^{}e^{- h(\chi + L)}}do\ dw = \left( \frac{\pi}{h} \right)^{\frac{r}{2}}\int_{}^{}\Delta e^{- h\chi}\ do,\quad\ \ \bar{\chi} = \frac{\int_{}^{}{\Delta\ }\chi\ e^{- h\chi}\ do}{\int_{}^{}{\Delta\ }e^{- h\chi}\ do}$ (4.183)

And so also

$\Omega = N\ln{\int_{}^{}\Delta}e^{- h\chi}do - \frac{Nr}{2}\ln h + hN\bar{\chi} + \frac{rN}{2}\left( 1 + \ln\pi \right) - N\ln N$ (4.184)

To this expression, one can compare Equation (18) of my paper “***Analytical proof of the second law of thermodynamics from the approach to equilibrium in kinetic energy***” (Wiss. Abhand. Vol I, reprint 20), or Equation (95) of my “***Further Studies***” (Wiss. Abhand. Vol I, reprint 22) by replacing $p_{1},p_{2}\ldots$ with $x_{1},y_{2}\ldots q_{1},q_{2}\ldots$ with $u_{1},v_{2}\ldots;s_{1},s_{2}\ldots$ with

``` math
\sqrt{\frac{m}{2}}{\ u}_{1},\ \ \ \ \sqrt{\frac{m}{2}\ \ }v_{1}\ldots,
```

$r$ With $3r$, whereby

$\Delta = \left( \frac{2}{m} \right)^{\frac{3r}{2}}$ (4.185)

[p. 56]
Equation (4.184) is identical to $3N/2$ times Equation (18) of the aforementioned paper, except for an additive constant, wherein multiplying by $N$ indicates that Equation (18) applies to one molecule only. Equation (95) of “*Further Studies*” is in an opposite manner denoted as $\Omega$ and thus also as the entropy. Taken with a negative sign, it is however greater than $\Omega$ here by $N\ln N$. The former is because in the “*Further Studies*” I was looking for a value, which must decrease, because of this, introducing the magnitude of $f^{*}$ instead of using $f$; this was however less clear. From this agreement, it follows that our statement about the **relationship of entropy to the permutability measure applies to the general case exactly as it does to a mono-atomic gas**. \[bold emphasis by C.B. \]

Up to this point, these propositions may be demonstrated exactly using the theory of gases. If one tries, however, to generalize to liquid drops and solid bodies, one must dispense with an exact treatment from the outset, since far too little is known about the nature of the latter states of matter, and the mathematical theory is barely developed. But, I have already mentioned reasons in previous papers, in virtue of which it is likely that for these two aggregate states, the thermal equilibrium is achieved when Equation (4.126) becomes a maximum, and that when thermal equilibrium exists, the entropy is given by the same expression. **It can therefore be described as likely that the validity of the principle which I have developed is not just limited to gases, but that the same constitutes a general natural law applicable to solid bodies and liquid droplets, although the exact mathematical treatment of these cases still seems to encounter extraordinary difficulties.** \[bold emphasis by this author\]

## 4.3.2 Critic of Boltzmann’s Mathematical Derivation

Boltzmann assumes that particles are independent rather than an ensemble like in a molecular chain or crystal. He also assumes that there is no group interdependent interaction. However, when his formulation is used in conjunction with conservation of energy, conservation of mass, and Newton’s laws, it automatically makes a solid basis for statistical mechanics for all phases of matter. Because even if the molecules he used in his virtual experiments were no single gas atoms and were interacting chains, the number of microstates could not change for the ensemble. Essentially gas atoms can be replaced by an ensemble of molecules in his formulation and his statistical basis would not change because he does not make any assumptions to preclude forces between molecules or external forces. However, internal friction and inter-dependent group interaction between an ensemble of atoms would make his formulation an upper bound for solids. Because of internal inter-dependent interactions and frictions, there may be fewer microstates possible in solids compared to gasses and liquids, however, the number of possible microstates cannot be more than Boltzmann’s analytical derivation has. Finally, Boltzmann’s entropy equation is given by

$S = k{ln\ }\Omega$ (4.186)

[p. 57]
Where $S$ is thermodynamic entropy, $k$ is Boltzmann’s constants and $\Omega$ is the number of microstates corresponding to a macrostate. In 1901, Max Planck modified this equation to be

$S = k{ln\ }w + constant$ (4.187)

Here $w$ is the probability (**w**ahrscheinlichkeit) of a microstate.

While we discussed the difference between Boltzmann’s equation and Planck’s version of Boltzmann's equation earlier, unfortunately, except for the physics textbook by Halliday and Resnick (1986), $w$ term defined by Planck (1901) has been misreported in the literature as the number of microstates. Therefore, we find it necessary to include the entire paper by Max Planck (1901) in this chapter.

The most important contribution of Max Planck’s (1901) publication is that it establishes the relationship between entropy and disorder. Even though his paper is about the electromagnetic theory of radiation, the concept applies to solids, liquids, and gases.

The fact that Boltzmann does not account for inter-dependent ensemble interaction makes his number of possible permutations bigger and the possibility of complexions higher. Essentially, he calculates an upper bound for the number of complexions. Of course, if we accounted for interaction between the molecules, as spring constraints, the number of complexions may be smaller. Therefore, his permutation gives the upper bound solution for the number of complexions. When we calculate the complexions in solids, of course, we need to take into account the ensemble interaction by all governing laws \[Newton and Hooke’s\], and conditions imposed on the system. Therefore, Boltzmann’s solution, as he also believes, is perfectly valid for systems with ensemble interactions in any state of the matter.

Moreover, Boltzmann assumes that molecules do not have any potential energy. However, he maintains the conservation of energy. Therefore, if we assume that his kinetic energy also includes the potential energy of the molecules, like strain energy, then his mathematics is still accurate.

****

## 4.3.3 On the Law of Distribution of Energy in the Normal Spectrum,

\[Max Planck, (1901) Annalen Der Physik, Vol. 4, P. 553 Ff ,1901

The recent spectral measurements made by O. Lummer and E. Pringsheim[^9], and even more notable those by H. Rubens and F. Kurlbaum[^10], which together confirmed an earlier result obtained by H. Beckmann[^11], show that the law of energy distribution in the normal spectrum, first derived by W. Wien from molecular-kinetic considerations and later by me from the theory of electromagnetic radiation, is not valid generally.

In any case, the theory requires a correction, and I shall attempt in the following to accomplish this based on the theory of electromagnetic radiation, which I developed. For this purpose, it will be necessary first to find in the set of conditions leading to Wien’s energy distribution law that the term can be changed; thereafter it will be a matter of removing this term from the set and making an appropriate substitution for it.

In my last article,[^12] I showed that the physical foundations of the electromagnetic radiation theory, including the hypothesis of “natural radiation”, withstand the most severe criticism; and since to my knowledge there are no errors in the calculations, the principle persists that the law of energy distribution in the normal spectrum is completely determined when one succeeds in calculating the entropy $S$ of an irradiated, monochromatic, vibrating resonator as a function of its vibrational energy $U$. Since one then obtains from the relationship $dS/dU = 1/\theta$, the dependence of the energy $U$ on the temperature $\theta$, and since the energy is also related to the density of radiation at the corresponding frequency by a simple relation[^13], one also obtains the dependence of this density of radiation on the temperature. The normal energy distribution is then the one in which the radiation densities of all different frequencies have the same temperature.

[p. 58]
Consequently, the entire problem is reduced to determining $S$ as a function of $U$, and it is to this task that the most essential part of the following analysis is devoted. In my first treatment of this subject, I had expressed $S$, by definition, as a simple function of $U$ without further foundation, and I was satisfied to show that this form of entropy meets all the requirements imposed on it by thermodynamics. At that time, I believed that this was the only possible expression and that consequently Wien’s law, which follows from it, necessarily had general validity. In a later, closer analysis[^14], however, it appeared to me that there must be other expressions that yield the same result and that in any case, one needs another condition to be able to calculate $S$ uniquely. I believed I had found such a condition in the principle, which at the time seemed to me perfectly plausible, that in an infinitely small irreversible change in a system, **near thermal equilibrium**,\[bold emphasis by this author\] of $N$ identical resonators in the same stationary radiation field, the increase in the total entropy $S_{N} = N\ S$ with which it is associated depends only on its total energy $U_{N} = N\ U$ and the changes in this quantity, but not on the energy $U$ of individual resonators. This theorem leads again to Wien’s energy distribution law. But since the latter is not confirmed by experience one is forced to conclude that even this principle cannot be generally valid and thus must be eliminated from the theory[^15].

Thus, another condition must now be introduced which will allow the calculation of $S$, and to accomplish this it is necessary to look more deeply into the meaning of the concept of entropy. Consideration of the untenability of the hypothesis made formerly will help to orient our thoughts in the direction indicated by the above discussion. In the following, a method will be described that yields a new, simpler expression for entropy and thus provides also a new radiation equation that does not seem to conflict with any facts so far determined.

Calculations of the Entropy of a Resonator as a Function of its Energy

§1. Entropy depends on the disorder and this disorder, according to the electromagnetic theory of radiation for the monochromatic vibrations of a resonator when situated in a permanent stationary radiation field, depends on the irregularity with which it constantly changes its amplitude and phase, provided one considers time intervals large compared to the time of one vibration but small compared to the duration of a measurement. If amplitude and phase both remained absolutely constant, which means completely homogeneous vibrations, no entropy could exist, and the vibrational energy would have to be completely free to be converted into work. The constant energy $U$ of a single stationary vibrating resonator accordingly is to be taken as time average, or what is the same thing, as a simultaneous average of the energies of a large number $N$ of identical resonators, situated in the same stationary radiation field, and which are sufficiently separated so as not to influence each other directly. It is in this sense that we shall refer to the average energy $U$ of a single resonator. Then the total energy

$U_{N} = N\ U$ (4.188)

[p. 59]
Of such a system of $N$ resonators, there corresponds a certain total entropy

$S_{N} = N\ S$ (4.189)

In the same system, where $S$ represents the average entropy of a single resonator and the entropy $S_{N}$ depends on the disorder with which the total energy $U_{N}$ is distributed among the individual resonators.

§2. We now set the entropy $S_{N}$ of the system proportional to the logarithm of its **probability** \[bold emphasized by CB\] $w$, within an arbitrary additive constant, so that the $N$ resonators together have the energy $E_{N}$:

$S_{N} = k{log\ }w + constant$ (4.190)

In my opinion, this serves as a definition of the **probability** \[**w**ahrscheinlichkeit\] $w$, \[bold emphasized by CB\] since in the basic assumptions of electromagnetic theory there is no definite evidence for such a probability. The suitability of this expression is evident from the outset, because of its simplicity and close connection with a theorem from kinetic gas theory[^16]. \[C.B. It is not clear why Planck uses log versus ln used by Boltzmann.\] \[C.B. It is important to point out that the term “probability” defined by Planck is different than the modern use of the term. This $w$ is not limited to zero and one.\] Later we define the thermodynamic state index, which can only have values between zero and one.

§3. It is now a matter of finding the **probability** $w$ so that the $N$ resonators together possess the vibrational energy $U_{N}$. Moreover, it is necessary to interpret $U_{N}$ not as a continuous, infinitely divisible quantity, but as a discrete quantity composed of an integral number of finite equal parts. Let us call each such part the energy element $\epsilon$; consequently, we must set

$U_{N} = P\ \epsilon$ (4.191)

Where $P$ represents a large integer generally, while the value of $\epsilon$ is yet uncertain.

**(The above paragraph is in the original German)**

“*Es kommt nun darauf an, die Wahrscheinlichkeit* $W$ *daf¨ur zu finden, dass die* $N$ *Resonatoren insgesamt die Schwingungsenergie* $U_{N}$ *besitzen. Hierzu ist es notwendig,* $U_{N}$ *nicht als eine stetige, unbeschr¨ankt teilbare, sondern als eine discrete, aus einer ganzen Zahl von endlichen gleichen Teilen zusammengesetzte Gr¨osse aufzufassen. Nennen wireinen solchen Teil ein Energieelement* $\epsilon$*, so ist mithin zu setzen*

$U_{N} = P\ \epsilon$ (4.192)

[p. 60]
*wobei* $P$ *eine ganze, im allgemeinen grosse Zahl bedeutet*$\ldots"$

Now it is evident that any distribution of the $P$ energy elements among the $N$ resonators can result only in a finite, integral, definite number. Every such form of distribution we call, after an expression used by L. Boltzmann for a similar idea, a “complex”, \[actually Boltzmann calls this **complexion**\]. If one denotes the resonators by the numbers $1,2,3,\ldots N$, and writes these side by side, and if one sets under each resonator the number of energy elements assigned to it by some arbitrary distribution, then one obtains for every complex a pattern of the following form:

|  1  |  2  |  3  |  4  |  5  |  6  |  7  |  8  |  9  | 10  |
|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
|  7  | 38  | 11  |  0  |  9  |  2  | 20  |  4  |  4  |  5  |

(4.193)

Here we assume $N = 10,\ \ P = 100$. The number $R$ of all possible complexes is obviously equal to the number of arrangements that one can obtain in this fashion for the lower row, for a given $N$ and $P$. For the sake of clarity, we should note that two complexes must be considered different if the corresponding number patterns contain the same numbers but in a different order.

From combination theory, one obtains the number of all possible complexes as:

$R = \frac{N\ (N + 1)\ (N + 2)\ldots(N + P - 1)}{1 \cdot 2 \cdot 3\cdots P} = \frac{(N + P - 1)!}{(N - 1)!\ P!}$ (4.194)

Now according to Stirling’s theorem, we have in the first approximation:

$N! = N^{N}$ (4.195)

Consequently, the corresponding approximation is:

$R = \frac{(N + P)^{N + P}}{N^{N} \cdot P^{P}}$ (4.196)

§4. The hypothesis which we want to establish as the basis for further calculation proceeds as follows: for the $N$ resonators to possess the vibrational energy collectively $U_{N}$, the probability $w$ must be proportional to the number $R$ of all possible complexes formed by the distribution of the energy $U_{N}$ among the $N$ resonators; or in other words, any given complex is just as probable as any other. Whether this actually occurs in nature one can, in the last analysis, prove only by experience. But should experience finally decide in its favor it will be possible to draw further conclusions from the validity of this hypothesis about the particular nature of resonator vibrations; namely in the interpretation put forth by J. v. Kries[^17] regarding the character of the “original amplitudes, comparable in magnitude but independent of each other”. As the matter now stands, further development along these lines would appear to be premature.

§5. According to the hypothesis introduced in connection with equation (4.190), the entropy of the system of resonators under consideration is, after suitable determination of the additive constant:

$S_{N} = k\log R = k\{(N + P)\log(N + P) - N\log N - P\log P\}$ (4.197)

Moreover, by considering (4.191) and (4.188)

$S_{N} = k\ N\left\{ \left( 1 + \frac{U}{\epsilon} \right){log\ }\left( 1 + \frac{U}{\epsilon} \right) - \frac{U}{\epsilon}\ {log\ }\frac{U}{\epsilon} \right\}$ (4.198)

[p. 61]
Thus, according to equation (4.189), the entropy $S$ of a resonator as a function of its energy $U$ is given by:

$S = k\left\{ \left( 1 + \frac{U}{\epsilon} \right){log\ }\left( 1 + \frac{U}{\epsilon} \right) - \frac{U}{\epsilon}{\ log\ }\frac{U}{\epsilon} \right\}$ (4.199)

Introduction of Wien’s Displacement Law

§6. Next to Kirchhoff’s theorem of the proportionality of emissive and absorptive power, the so-called displacement law, discovered by and named after W. Wien[^18], which includes as a special case the Stefan-Boltzmann law of dependence of total radiation on temperature, provides the most valuable contribution to the firmly established foundation of the theory of heat radiation, In the form given by M. Thiesen[^19] it reads as follows:

$E \cdot d\lambda = \theta^{5}\ \psi(\lambda\theta) \cdot d\lambda$ (4.200)

Where $\lambda$ is the wavelength, $E \cdot d\lambda$ represents the volume density of the “black-body” radiation[^20] within the spectral region $\lambda$ to $\lambda + d\lambda$, $\theta$ represents temperature and $\psi(x)$ represents a certain function of the argument $x$ only.

§7. We now want to examine what Wien’s displacement law states about the dependence of the entropy $S$ of our resonator on its energy $U$, and its characteristic period, particularly in the general case where the resonator is situated in an arbitrary diathermic medium. For this purpose, we next generalize Thiesen’s form of the law for the radiation in an arbitrary diathermic medium with the velocity of light $c$. Since we do not have to consider the total radiation, but only the monochromatic radiation, it becomes necessary to compare different diathermic media to introduce the frequency $n$ instead of the wavelength $\lambda$.

Thus, let us denote by $u \cdot d\nu$ the volume density of the radiation energy belonging to the spectral region $\nu$ to $\nu + d\nu$; then we write: $u \cdot d\nu$ instead of $E \cdot d\lambda;\ c/\nu$ instead of $\lambda$, and $c \cdot d\nu/\nu^{2}$ instead of $d\lambda$. From which we obtain

$u = \theta^{5}\frac{c}{\nu^{2}} \cdot \psi\left( \frac{c\ \theta}{\nu} \right)$ (4.201)

Now according to the well-known Kirchhoff-Clausius law, the energy emitted per unit of time at the frequency $\nu$ and temperature $\theta$ from a black surface in a diathermic medium is inversely proportional to the square of the velocity of propagation $c^{2}$; hence the energy density $u$ is inversely proportional to $c^{3}$ and we have:

$u = \frac{\theta^{5}}{\nu^{2}\ c^{3}} \cdot f\left( \frac{\theta}{\nu} \right)$ (4.202)

Where the constants associated with the function $f$ are independent of $c$. In place of this, if $f$ represents a new function of a single argument, we can write:

$u = \frac{\nu^{3}}{c^{3}} \cdot f\left( \frac{\theta}{\nu} \right)$ (4.203)

[p. 62]
In addition, from this, we see, among other things, that as is well known, the radiant energy $u \cdot \lambda^{3}$ at a given temperature and frequency is the same for all diathermic media.

§8. To go from the energy density $u$ to the energy $U$ of a stationary resonator situated in the radiation field and vibrating with the same frequency, $\nu$, we use the relation expressed in equation (34) of my paper on irreversible radiation processes[^21]:

$K = \frac{\nu^{2}}{c^{2}}\ U$ (4.204)

($K$ is the intensity of a monochromatic linearly, polarized ray), which together with the well-known equation:

$u = \frac{8\pi K}{c}$ (4.205)

Yields the relation:

$u = \frac{8\pi\nu^{2}}{c^{3}}U$ (4.206)

From this and equation (4.203) follows:

$U = \nu \cdot f\left( \frac{\theta}{\nu} \right)$ (4.207)

Where now $c$ does not appear at all. In place of this we may also write:

$\theta = \nu \cdot f\left( \frac{U}{\nu} \right)$ (4.208)

§9. Finally, we introduce the entropy $S$ of the resonator by setting

$\frac{1}{\theta} = \frac{dS}{dU}$ (4.209)

We then obtain:

$\frac{dS}{dU} = \frac{1}{\nu} \cdot f\left( \frac{U}{\nu} \right)$ (4.210)

And integrated:

$S = f\left( \frac{U}{\nu} \right)$ (4.211)

[p. 63]
That is, the entropy of a resonator vibrating in an arbitrary diathermic medium depends only on the variable $U/\nu$, containing besides this only universal constants. This is the simplest form of Wien’s displacement law known to me.

§10. If we apply Wien’s displacement law in the latter form to equation (4.199) for the entropy $S$, we then find that the energy element $\epsilon$ must be proportional to the frequency $\nu$, thus:

$\varepsilon = h\ \nu$ (4.212)

And consequently:

$S = k\left\{ \left( 1 + \frac{U}{h\nu} \right)\log\left( 1 + \frac{U}{h\nu} \right) - \frac{U}{h\nu}{log\ }\frac{U}{h\nu} \right\}$ (4.213)

Here $h$ and $k$ are universal constants \[C. B. Planck’s constant and Boltzmann’s constant\]. By substitution into equation (4.208) one obtains:

$\frac{1}{\theta} = \frac{k}{h\nu}\log\left( 1 + \frac{h\nu}{U} \right)$ (4.214)

$U = \frac{h\nu}{e^{\frac{h\nu}{k\theta}} - 1}$ (4.215)

and, from equation (4.206) there then follows the energy distribution law sought for:

$u = \frac{8\pi\ h\ \nu^{3}}{c^{3}} \cdot \frac{1}{e^{\frac{h\nu}{k\theta}} - 1}$ (4.216)

or, by introducing the substitutions given in (4.203), in terms of wavelength $\lambda$ instead of the frequency:

$E = \frac{8\pi ch}{\lambda^{5}} \cdot \frac{1}{e^{\frac{ch}{k\lambda\theta}} - 1}$ (4.217)

I plan to derive elsewhere the expressions for the intensity and entropy of radiation progressing in a diathermic medium, as well as the theorem for the increase of total entropy in nonstationary radiation processes.

Numerical Values

§11. The values of both universal constants $h$ and $k$ may be calculated rather precisely with the aid of available measurements. F. Kurlbaum[^22], designating the total energy radiating into the air from 1 square centimeter of a black body at temperature $t^{\circ}C$ in 1 sec by $S_{t}$, found that:

$S_{100} - S_{0} = 0.0731 \cdot \frac{watt}{{cm}^{2}} = 7.31 \cdot 10^{5} \cdot \frac{erg}{{cm}^{2} \cdot \sec}$ (4.218)

[p. 64]
From this one can obtain the energy density of the total radiation energy in the air at the absolute temperature 1:

$\frac{4 \cdot 7.31 \cdot 10^{5}}{3 \cdot 10^{5} \cdot (373^{4} - 273^{4})} = 7.061 \cdot 10^{- 15} \cdot \frac{erg}{{cm}^{3} \cdot \deg^{4}}$ (4.219)

On the other hand, according to equation (4.216), the energy density of the total radiant energy for $\theta = 1$ is:

$u^{*} = \int_{0}^{\infty}ud\nu = \frac{8\pi h}{c^{3}}\int_{0}^{\infty}\frac{\nu^{3}d\nu}{e^{h\nu/k} - 1}$ (4.220a)

``` math
u^{*} = \frac{8\pi h}{c^{3}}\int_{0}^{\infty}\nu^{3}\left( e^{- \frac{h\nu}{k}} + e^{- \frac{2h\nu}{k}} + e^{- \frac{3h\nu}{k}} + \ldots \right)d\nu
```
(4.220b)

And by termwise integration:

$u^{*} = \frac{8\pi h}{c^{3}} \cdot 6\left( \frac{k}{h} \right)^{4}\left( 1 + \frac{1}{24} + \frac{1}{34} + \frac{1}{44} + \cdots \right)$ $= \frac{48\ \pi\ k^{4}}{c^{3}\ h^{3}} \cdot 1.0823$ (4.220c)

If we set this equal to $7.061 \cdot 10^{- 15}$, then, since $c = 3 \cdot 10^{10}$ cm/sec, we obtain:

$\frac{k^{4}}{h^{3}} = 1.1682 \cdot 10^{15}$ (4.221)

§12. O. Lummer and E. Pringswim[^23] determined the product $\lambda_{m}\theta$, where $\lambda_{m}$ is the wavelength of maximum energy in the air at temperature $\theta$, to be 2940 micron·degree. Thus, in absolute measure:

$\lambda_{m} = 0.294\ cm \cdot deg$ (4.222)

On the other hand, it follows from equation (4.217), when one sets the derivative of $E$ with respect to $\theta$ equal to zero, thereby finding $\lambda = \lambda_{m}$

$\left( 1 - \frac{ch}{5k\lambda_{m}\theta} \right) \cdot e^{ch/k\lambda_{m}\theta} = 1$ (4.223)

And from this transcendental equation:

$\lambda_{m}\theta = \frac{ch}{4.9651 \cdot k}$ (4.224)

Consequently:

$\frac{h}{k} = \frac{4.9561 \cdot 0.294}{3 \cdot 10^{10}} = 4.866 \cdot 10^{- 11}$ (4.225)

[p. 65]
From this and equation (4.221) the values for the universal constants become:

$h = 6.55 \cdot 10^{- 27}erg \cdot \sec$ \[today known as Planck’s constant\]

$k = 1.346 \cdot 10^{- 16}\frac{erg}{\deg}$ \[today known as Boltzmann’s constant\]

These are the same numbers that I indicated in my earlier communication. \[There are no references at the end of Planck’s paper\]

.

## 4.3.4 Thermodynamic State Index (TSI) in Unified Mechanics Theory

We postulate that, at any given temperature and pattern of internal rearrangement in matter, the rate at which any specific microstructural rearrangement occurs is fully determined by the thermodynamic forces; this is the same concept as that postulated by Rice (1971). The thermodynamic state index (TSI) axis coordinate defines, as the name implies, the thermodynamic state of any system between zero and one. The TSI axis coordinate value, which can range from 0 to 1, cannot be defined in the Newtonian space-time coordinate system; it is a linearly independent axis. It is like what Boltzmann (1871) defined as the additional momentum axis. Therefore, the unification of Boltzmann’s second law formulation and the laws of Newton requires this additional linearly independent axis. However, in the unified mechanics theory, the thermodynamic state index axis is in the normalized form of Boltzmann’s second law formulation; therefore, it is unitless.

The coordinate value on the TSI axis is directly determined by the laws of thermodynamics and by the system's fundamental thermodynamic equation. The thermodynamic fundamental equation must account for all irreversible mechanisms of entropy generation according to the chosen definition of “failure”. In the last sentence, “failure” is in quotation marks because failure is a vague (subjective) term. For example, if the color change in an acrylic particle-filled polymer is our definition of failure, then the fundamental equation will include only mechanisms that contribute to color change, not to mechanical failure. All processes, regardless of their result, are governed by the laws of thermodynamics. The term “failure: here is used to refer to a change in order and increasing disorder, which can be any process when there is irreversible entropy generation. Of course, if the physical collapse of a building is our definition of failure for the problem at hand, the fundamental thermodynamic equation must include all entropy-generating mechanisms that contribute to physical collapse.

We have already presented the second law of thermodynamics in the Boltzmann-Planck formulation as

$S = k\ln w$ (4.226)

Where $S$ is entropy, $k$ is Boltzmann’s constant $w$ is the disorder parameter, which is the probability that the system will be in its current state, relative to all possible states it could be in.

> *Figure 4.5 (a), described in words (a description written from the figure, not the author's text; values read off the plot are approximate):* Three rectangles side by side show a specimen under uniaxial tension, with upward arrows on top of each, at three stages labelled Initial, Intermediate state and Final state. Initial: the disorder parameter W_0 and the entropy S_0 are written inside. Intermediate state: a row of small circles (voids) runs across the middle of the specimen, with W and S written below it. Final state: the specimen is separated by a jagged crack across the middle, with W_f and S_f written below it.

a\)

> *Figure 4.5 (b), described in words (a description written from the figure, not the author's text; values read off the plot are approximate):* A schematic of the specimen's microstructure: a rectangle filled with irregular polygonal grains, with small black dots (voids or vacancies) scattered along the grain boundaries, more densely near the top. A grid of columns numbered 1 to 8 and rows lettered A to H divides the rectangle into cells, as when counting the possible arrangements of the defects that the disorder parameter W refers to.

b\)

[p. 66]
> Figure 4.5 A sample under uniaxial tension $\mathbf{W,\ S}$ are the disorder parameter and entropy, respectively

In Fig. 4.5a W, S are the disorder parameter and entropy, respectively, and subscript o is for the initial state and *f* is for the final state. The definition of “final failure” is problem-specific. The problem shown in Figure 4.5b is identical to that of the thermodynamic chamber described in Fig. 3.1. Assume we have a composite material as shown in the schematic of Fig. 4.5b. Initially, each particle has a coordinate, such as A3. As a result of external loading, particles move to new locations and coordinates. As a result, the disorder will increase proportionally to the entropy generated. This process is identical to the virtual experiment described by Boltzmann in section 4.3.1. Boltzmann assigns each particle kinetic energy; in the example shown in Fig. 4.5b, assuming a pseudo-static mechanical loading, the particles will have strain energy.

The second law of thermodynamics states that there is a natural tendency of any isolated (closed) system, living or non-living, to degenerate into a more disordered state. When the irreversible entropy generation rate is zero, the system reaches thermodynamic equilibrium. This is usually a valley in the energy landscape (Fig. 4.6). It is important to note that not all specific entropy-generation mechanisms contribute to our definition of “failure”. Those that do must be identified and must be included in the thermodynamic fundamental equation. Reaching absolute thermodynamic equilibrium is usually not necessary for our formulation to be valid. Because the formulation assumes the closed system is near thermodynamic equilibrium (Fig. 4 .1).

In statistical mechanics, thermodynamic entropy is considered an intrinsic and independent property of a system. The Boltzmann-Planck equations relate entropy to the number of microstates and to the probability of a microstate consistent with the macroscopic boundary and initial conditions that characterize the system.

[p. 67]
It is important to point out that the final form of the Boltzmann equation was derived by Planck (1901). This equation is referred to as the Boltzmann-Planck equation or just the Boltzmann equation. Therefore, we will use Planck’s definition for a variable $w$ (probability or disorder parameter). However, even if we use $\Omega$The number of microstates would not change the formulation of TSI, because we normalize the equation with respect to a reference state; as a result, it is a non-dimensional axis.

In equation (4.226), entropy is for one atom. To convert it to unit-specific mass (gram/mole) we need to multiply it by Avogadro’s number $N_{A} = 6.022352\ x\ 10^{23}\ atoms/mole$ and divide it by the specific mass (gram/mole) $m_{s}$

$s = \ \frac{N_{A}}{m_{s}}\ k\ \ln w$ (4.227)

As a result, the unit for specific entropy $s\ \ is\ \ \frac{Joule}{kg\ Kelvin}\$. Initially, let the probability of a matter being in a completely “ordered ground state” \[a reference state\] be $w_{o\ }.\ \$Under any external loading/disturbance, the system will move from the initial \[reference\] configuration to a new microstate defined by $s\ and\ w$

``` math
s_{0} \rightarrow s
```

$w_{0} = e^{\frac{{m_{s}S}_{0}}{N_{A}k}} \rightarrow w = e^{\frac{m_{s}S}{N_{A}k}}$ (4.228)

According to the second law, in the final stage, the system will reach a state of maximum entropy and maximum disorder (zero entropy generation rate).

``` math
s \rightarrow s_{max\ }
```

$w_{} = e^{\frac{{m_{s}S}_{}}{N_{A}k}} \rightarrow w_{\max} = e^{\frac{m_{s}\ s_{\max}}{N_{A}k}}$ (4.229)

During this travel over the energy terrain, we can define the thermodynamic state of the system at any point as a dimensionless variable that defines the distance from the origin, \[or any reference state\] as follows

$0 \leq \Phi = \frac{w - w_{0}}{w} \leq 1$ (4.230)

$\Phi = \frac{e^{\frac{m_{s}s}{N_{A}k}}\ \  - {\ \ e}^{\frac{{m_{s}s}_{0}}{N_{A}k}}}{e^{\frac{m_{s}s}{N_{A}k}}} = \left\lbrack 1 - e^{\  - \ \frac{m_{s}}{N_{A}}\left( \frac{s - s_{0}}{k} \right)} \right\rbrack$ (4.231)

Boltzmann constant $k$ can also be given by $k = \frac{R}{N_{A}}$ , where $R$ is the gas constant. Finally, the thermodynamics state index (TSI) can be given in (Fig.4.4)

$\Phi = \left\lbrack 1 - e^{- \ \ \frac{m_{s}\ \ \Delta s}{R}} \right\rbrack$ (4.232)

[p. 68]
The thermodynamic state index imposes the laws of thermodynamics on Newton’s laws. We will explain this with the following simple examples. For example, if we have a soccer ball with an initial acceleration at $A$ (Fig. 4.7).

> *Figure 4.6, described in words (a description written from the figure, not the author's text; values read off the plot are approximate):* A wavy terrain profile of hills and valleys. A ball rests at the bottom of the left-most, deepest valley, labelled Phi = 0, with an arrow pointing right. A dashed ball with a rightward arrow is drawn just above the top of a middle hill, passing over it. A third ball rests in the right-most valley, which lies higher than the starting valley, labelled Phi = 1. The ball's journey from the valley at Phi = 0 to where it finally comes to rest at Phi = 1 illustrates the thermodynamic state index running from the initial state to the final state.

Fig 4.6 Definition of Thermodynamic State Index

> *Figure 4.7, described in words (a description written from the figure, not the author's text; values read off the plot are approximate):* A terrain profile. On the left, a ball of mass m sits on top of a hill at point A, labelled with its initial acceleration a = F/m and Phi = 0, with an arrow pointing right along the valley that follows. The profile then rises to a long flat plateau on the right, where a second ball sits at point B, labelled 'Acceleration = 0' and Phi = 1. A box in the middle shows the second law of unified mechanics theory, (1 - Phi) F dt = d(mv): the ball starts with acceleration F/m at Phi = 0 and comes to rest at B when Phi reaches 1, its impulse having degraded completely.

Fig. 4.7 The initial acceleration of the ball slows down according to the laws of thermodynamics

Eventually, the ball will come to a stop, and acceleration will be zero at some point $B$. The energy of the ball between these 2 points will decrease according to the laws of thermodynamics, which is represented by $(1 - \Phi)$.

Another example would be a simple 1-dimensional linear-elastic spring shown in Fig. 4.8.

> *Figure 4.8, described in words (a description written from the figure, not the author's text; values read off the plot are approximate):* Left: a spring of stiffness k hanging from a fixed support, pulled down by a force F, with displacement delta. Right: a force-displacement plot, force F on the vertical axis and displacement delta on the horizontal axis. A solid straight line from the origin has the initial slope k_0, marked with a small slope triangle; a dashed line from the origin has a lower slope k, the degraded stiffness; a vertical dashed line marks the largest displacement. Below the horizontal axis is written k_final = 0: the spring's stiffness degrades from k_0 towards zero.

[p. 69]
**Fig. 4.8** One-dimensional spring subjected to uniaxial cycling loading

If the spring is subjected to any cyclic or continuous monotonic loading, over time, the stiffness of the spring will degrade, and the displacement at the tip of the spring will increase. Finally, the spring will break into two pieces due to fatigue. The degradation of the strain energy capacity \[referred to as resilience in some textbooks\] of the spring will follow the second law of thermodynamics

$U = \frac{1}{2}k\delta^{2}(1 - \Phi)$ (4.233)

Taking the first derivative of strain energy with respect to deformation and ignoring $\frac{d\Phi}{d\delta}$ for the sake of simplicity, we obtain,

$\delta = \frac{F}{k\ \ (1 - \Phi)}$ (4.234)

Of course, the degradation of elastic strain energy storage capacity is due to the degradation of the stiffness of the spring material. However, we should point out that in Eq. (4.234) we assumed that $\frac{\partial\Phi}{\partial\delta}$ is smaller than $\frac{\partial\left\lbrack \frac{1}{2}k\delta^{2} \right\rbrack}{\partial\delta}$ which is true for high-cycle fatigue at low frequencies but not for low-cycle fatigue.

It is important to remind readers that entropy is essentially energy unavailable for work. Therefore, the total available energy for intended work in a closed, isolated system decreases along the TSI axis. Multiplication of stiffness $k$ with $(1 - \Phi)$ is due to the simplicity of the example chosen. Essentially, the TSI coordinate maps the entropy generation rate \[thermodynamic fundamental equation\] of any system to a linearly independent axis.

The question is: what happens to a system moving from one stable equilibrium to another and receiving an external energy boost during the transition due to an external factor? Because entropy is an additive property and we must maintain conservation of energy, we can add the new component to the system incrementally. Actually, in computational mechanics, we solve differential equations in incremental format. Therefore, using the thermodynamic state index works very well for incremental solution procedures.

The ramification of the linear independence of the TSI coordinates is that the entropy generation rate becomes a nodal unknown in computational mechanics, in addition to other nodal unknowns, such as displacements, in a thermo-mechanical analysis. However, to reduce computational cost, it is easier to compute the TSI at the Gauss integration points using the results of the previous step. The amount of error is negligible if the increments are small.

[p. 70]
## 4.4 Experimental Verification Example

Now that the Thermodynamic State Index (TSI) is defined, we will use two cases to calculate TSI using the experimental data. First, a fully reversed uniaxial cyclic loading on a steel sample is considered, and then a monotonic loading on a steel sample. The experiments were performed in the same conditions and on identical specimens (Fig. 1) for the two cases

.

> *Figure 4.9, described in words (a description written from the figure, not the author's text; values read off the plot are approximate):* A dog-bone (dumbbell) round test specimen, drawn in side view with the gauge length L marked between the shoulders and the gauge diameter marked as Ø D, and in cross-section as two concentric circles. Its data are listed beside it: L = 25 mm, D = 6.4 mm, E = 210000 MPa, nu = 0.3, T = 295 K, R = 8.314 J/(K mol), rho = 7750 kg/m^3, and the molar mass 55.8 g/mol (labelled m_3 in the figure; the text calls it m_s).

**Fig. 4.9** Specimen dimensions and properties

Now that the Thermodynamic State Index (TSI) is defined, we will use two different experiments to calculate TSI using the measured data. First, a fully reversed uniaxial cyclic

loading on a steel sample is considered, and then a monotonic loading case

on a steel sample. The experiments were performed under identical conditions and on identical specimens (Fig. 4.9) in both cases.

To evaluate the Thermodynamic State Index (TSI) evolution in both cases, only the effects of plastic deformation are taken into account, for the sake of simplicity. We assume that the heat generated during cycling loading is insignificant because the loading frequency is very low and the specimen temperature remains constant. Furthermore, because the load is uniaxial, the plastic deformation is reduced to one dimension. The internal entropy generation is then reduced to

$\text{∆s = }\int_{\text{t}_{\text{0}}}^{\text{t}}\frac{\text{σ:}{\dot{\text{ε}}}^{\text{p}}}{\text{ρT}}\text{dt }$ (4.235)

For numerical computation, Eq.(4.235) is simplified to:

$\text{∆}\text{s}_{\text{i}}\text{ = }\sum_{}^{}\frac{\text{(σ*∆}\text{ε}^{\text{p}}\text{)}}{\text{ρT}}\ .$ (4.236)

## 4.4.1 Tension-Compression Cyclic Loading

The experiment consists of a displacement-controlled test conducted in a material characterization unit that applies uniaxial tension and compression to a sample in repeated, fully reversed cycles. The experimental data obtained from the digital output consists of force (F) versus displacement (u). Here, fatigue failure occurs after 80 cycles. Since we assume a small strain in the model, plastic strain is calculated as follows:

$\text{ε}^{\text{p}}\text{ = ε - }\text{ε}^{\text{e}},\ \ \ \ \ \text{ε}^{\text{p}}\text{ = ε - }\frac{\text{σ}}{\text{E}}\ .$ (4.237)

> *Figure 4.10, described in words (a description written from the figure, not the author's text; values read off the plot are approximate):* Measured stress-strain loops of the fully reversed, displacement-controlled cyclic test: stress (vertical axis, MPa, from -600 to 600) against strain (horizontal axis, from -0.05 to 0.05). The strain is cycled between about -0.04 and +0.04. The loops are wide, with a pinched, S-shaped middle section near zero stress. Inner loops reach peak stresses of roughly +/-200 to 400 MPa; most loops overlap in a dense outer band with peaks of about +480 MPa in tension and -460 MPa in compression. A flat trace along zero stress, from about strain -0.03 to +0.04, shows the specimen carrying no load once it has failed (the text says failure occurred after 80 cycles).

[p. 71]
Fig. 4.10 Testing obtained stress-strain diagram of cyclic loading

> *Figure 4.11, described in words (a description written from the figure, not the author's text; values read off the plot are approximate):* The thermodynamic state index (vertical axis, labelled 'Damage parameter', from 0 to 1) against the number of cycles (horizontal axis, from 0 to 80) for the cyclic test. It starts at zero and rises steeply in small steps, one per cycle: about 0.3 after 3 cycles, 0.5 after about 6, 0.7 after about 10 and 0.9 after about 20. It then approaches 1 asymptotically, and is essentially 1 from about 40 cycles to the end of the test at 80 cycles.

Fig. 4.11 Thermodynamic State Index evolution for cyclic loading

Fig. 4.10 shows the entire engineering stress-strain diagram obtained from the experiment, which represents fully reversed uniaxial cyclic loading. Figure 4.11 depicts the evolution of TSI as a function of the number of cycles. As expected, TSI is initially zero and eventually approaches 1 asymptotically. Because TSI is an exponential function, it never reaches exactly one. Readers can find additional examples of fatigue in the papers cited in the references section.

## 4.4.2 Monotonic Loading Test

For this case, the sample is identical to the one used for the cyclic loading. The only difference is that this time it is monotonically loaded until failure \[separation of the sample into two pieces\] occurs. The loading is uniaxial tension; the experimental data is obtained similarly and treated in the same way as before. Figure 4.12 shows the stress-strain diagram obtained from the monotonic tension test. Figure 4.13 presents the evolution of the TSI for the specimen. TSI starts from zero and approaches one (asymptotically) at the end. We can see that the TSI remains very small for a while before it starts to increase. This domain corresponds to the material's elastic range. Because we assumed that only plastic deformation could cause material degradation, no entropy is generated in the elastic range. Of course, there is entropy generation due to the elastic response; however, it is orders of magnitude smaller.

> *Figure 4.12, described in words (a description written from the figure, not the author's text; values read off the plot are approximate):* The engineering stress-strain curve of the monotonic tension test: stress (vertical axis, MPa, from 0 to 3000) against strain (horizontal axis, from 0 to 1). The stress rises almost vertically to about 2,600 MPa at a very small strain, then climbs slowly to a maximum of about 2,870 MPa at a strain of about 0.6, and falls to about 1,880 MPa at fracture, at a strain of about 0.96. (The caption calls this the cyclic loading diagram, but the plot and Section 4.4.2 show it is the monotonic test.)

[p. 72]
Fig. 4.12 Stress-Strain diagram of cyclic loading

> *Figure 4.13, described in words (a description written from the figure, not the author's text; values read off the plot are approximate):* The thermodynamic state index (vertical axis, labelled 'Damage Parameter', from 0 to 1) against load steps (horizontal axis, from 0 to 9000) for the monotonic tension test. It stays near zero, below about 0.02, up to about step 3,700, then rises sharply: about 0.5 near step 4,200 and 0.9 near step 5,000. It approaches 1 by about step 6,500 and stays there to step 9,000.

Fig. 4.13. . Thermodynamic State Index evolution for monotonic loading

## 4.5 Dynamic Equilibrium Equations in Unified Mechanics Theory

In this section, we will derive the dynamic equilibrium equations using the unified mechanics theory. For further details, readers are referred to Bin Jamal et al. (2021).

Newtonian mechanics does not include a term for energy loss; an empirical damping term "C" is used in the dynamic equilibrium equation. However, in unified mechanics theory, energy loss is automatically included because they are part of the universal laws. One-dimensional free vibration analysis, with frictional dissipation, is used to compare the unified mechanics theory results with those of the Newtonian mechanics solution.

## 4.5.1 Derivation of the Dynamic Equilibrium Equation

The action of a material point, over a time increment,$\ \Delta t$ can be defined by the following integral,

|                                                       |     |
|-------------------------------------------------------|-----|
| $I = \int_{t_{1}}^{t_{2}}{\mathcal{L\ }dt}$ (4.238) |     |

Where $\mathcal{L}$ represents the Lagrangian of the system. After we introduce TSI, the Lagrangian of the system can be given by,

|                                                   |     |
|---------------------------------------------------|-----|
| $\mathcal{L = L(}t,u,\dot{u},\Phi_{i})$ (4.239) |     |

[p. 73]
Where $u$ and $\dot{u}$ represents displacement and velocity of a material point, respectively. The variable $\Phi_{i}$ is used to represent $n$ number of different independent dissipation \[irreversible entropy-generating\] mechanisms within a given thermodynamic system at a material point.

If the integral function given in equation (4.238) attains a local minimum at a point, $q,$ and let $\zeta(t)$ be an arbitrary function that has at least one derivative and vanishes at the initial time, $t_{1}$ and final time,$\ t_{2}$; then for any real number $\epsilon$, closer to zero, the following condition is valid,

$I(q) \leq J(\epsilon)$ (4.240)

Where the real-valued function, $J$ is represented as follows,

$J(\epsilon) = I(q + \epsilon\ \zeta)$ (4.241)

Let’s assume the functional ‘I’ has a local minimum at $u\  = \ q$, and the function J has a local minimum at $\epsilon = 0$. Hence, the following equation must hold,

$\left\lbrack \frac{dJ}{d\epsilon} \right\rbrack_{\epsilon = 0} = \int_{t_{1}}^{t_{2}}{\left\lbrack \frac{d\mathcal{L}}{d\epsilon} \right\rbrack_{\epsilon = 0}dt} = 0$ (4.242)

Taking the total derivative of the Lagrangian, $\mathcal{L}$, yields a new additional term when compared to the Newtonian mechanics formulation,

$\frac{d\mathcal{L}}{d\epsilon} = \frac{\partial\mathcal{L}}{\partial u}\frac{du}{d\epsilon} + \frac{\partial\mathcal{L}}{\partial\dot{u}}\frac{d\dot{u}}{d\epsilon} + \sum_{i = 1}^{n}{\frac{\partial\mathcal{L}}{\partial\Phi_{i}}\frac{d\Phi_{i}}{d\epsilon}}$ (4.243)

In Equation (4.243), the derivative of Lagrangian with respect to the new axis, Thermodynamic State Index, is non-zero. The displacement is represented as follows,

$u = q + \epsilon\ \zeta$ (4.244)

Hence, velocity can be given by

$\dot{u} = \dot{q} + \epsilon\ \dot{\zeta}$ (4.245)

Using Equations (4.244) and (4.245), we can write Equation (4.243) as follows

$\frac{d\mathcal{L}}{d\epsilon} = \frac{\partial\mathcal{L}}{\partial u}\ \zeta + \frac{\partial\mathcal{L}}{\partial\dot{u}}\dot{\ \zeta} + \sum_{i = 1}^{n}{\frac{\partial\mathcal{L}}{\partial\Phi_{i}}\frac{d\Phi_{i}}{d\epsilon}}$ (4.246)

For example, a single-degree-of-freedom mass-spring system, subjected to Coulomb friction, is chosen. Hence, it is assumed that friction is the only dissipation mechanism. We can write the following total derivative of $\Phi$ with respect to $\epsilon$,

$\frac{d\Phi}{d\epsilon} = \frac{\partial\Phi}{\partial u}\frac{du}{d\epsilon} + \frac{\partial\Phi}{\partial\dot{u}}\frac{d\dot{u}}{d\epsilon}$ (4.247)

Hence, by substituting Equation (4.247) in Equation (4.246), we can write

$\frac{d\mathcal{L}}{d\epsilon} = \left( \frac{\partial\mathcal{L}}{\partial u} + \frac{\partial\mathcal{L}}{\partial\Phi}\frac{\partial\Phi}{\partial u} \right)\zeta + \left( \frac{\partial\mathcal{L}}{\partial\dot{u}} + \frac{\partial\mathcal{L}}{\partial\Phi}\frac{\partial\Phi}{\partial\dot{u}} \right)\dot{\zeta}$ (4.248)

Therefore, Equation (4.242) takes the following form,

$\int_{t_{1}}^{t_{2}}{\left\lbrack \frac{d\mathcal{L}}{d\epsilon} \right\rbrack_{\epsilon = 0}\ dt} = \int_{t_{1}}^{t_{2}}{\left\lbrack \left( \frac{\partial\mathcal{L}}{\partial u} + \frac{\partial\mathcal{L}}{\partial\Phi}\frac{\partial\Phi}{\partial u} \right)\zeta \right\rbrack_{\epsilon = 0}dt} + \int_{t_{1}}^{t_{2}}{\left\lbrack \left( \frac{\partial\mathcal{L}}{\partial\dot{u}} + \frac{\partial\mathcal{L}}{\partial\Phi}\frac{\partial\Phi}{\partial\dot{u}} \right)\dot{\zeta} \right\rbrack_{\epsilon = 0}dt} = 0$ (4.249)

[p. 74]
The second term on the right-hand side can be integrated by parts, and we get the following equation,

$\int_{t_{1}}^{t_{2}}{\left\lbrack \left( \frac{\partial\mathcal{L}}{\partial u} + \frac{\partial\mathcal{L}}{\partial\Phi}\frac{\partial\Phi}{\partial u} - \frac{d}{dt}\left( \frac{\partial\mathcal{L}}{\partial\dot{u}} + \frac{\partial\mathcal{L}}{\partial\Phi}\frac{\partial\Phi}{\partial\dot{u}} \right) \right)\zeta \right\rbrack_{\epsilon = 0}dt} + \left\{ \left( \frac{\partial\mathcal{L}}{\partial\dot{u}} + \frac{\partial\mathcal{L}}{\partial\Phi}\frac{\partial\Phi}{\partial\dot{u}} \right)\lbrack\zeta\rbrack_{\epsilon = 0} \right\}_{t_{1}}^{t_{2}} = 0$ (4.250)

By the definition of $\zeta$, the second term in Equation (4.250) vanishes at the boundary of the integral domain. Hence, using Equations (4.244) and (4.245) in Equation (4.250) and by applying the principle of local state, we can write

$\frac{\partial\mathcal{L}}{\partial u} + \frac{\partial\mathcal{L}}{\partial\Phi}\frac{\partial\Phi}{\partial u} - \frac{d}{dt}\left( \frac{\partial\mathcal{L}}{\partial\dot{u}} + \frac{\partial\mathcal{L}}{\partial\Phi}\frac{\partial\Phi}{\partial\dot{u}} \right) = 0$ (4.251)

Compared to the Newtonian mechanics-based Euler-Lagrange equation, Equation (4.251) has an additional derivative as a function of TSI. Using Lagrange-d’Alembert’s principle and variational calculus principles, for an external point load, $F$, we can write the following equation,

$\frac{\partial\mathcal{L}}{\partial u} + \frac{\partial\mathcal{L}}{\partial\Phi}\frac{\partial\Phi}{\partial u} - \frac{d}{dt}\left( \frac{\partial\mathcal{L}}{\partial\dot{u}} + \frac{\partial\mathcal{L}}{\partial\Phi}\frac{\partial\Phi}{\partial\dot{u}} \right) = F$ (4.252)

Equation (4.252) is the dynamic equilibrium equation in unified mechanics theory. A specific form for a given particular system is derived by writing the thermodynamic fundamental equation for the system and the Lagrangian of the system.

For example, if we separate the TSI due to dynamic damping, $\Phi_{c}$, during vibration from the degradation of the stiffness, $\Phi_{k}$, of the spring, then the laws of UMT can be given by

$\left( 1 - \Phi_{c} \right)\ F\ dt\  = \ mdv$ (4.253)

and

$F_{12} = \ F_{21} = \frac{dU_{21}}{du_{21}} = \ \frac{d}{du_{21}}\ \left\lbrack {\frac{1}{2}k}_{21}\left\lbrack 1 - \Phi_{k} \right\rbrack u_{21}^{2} \right\rbrack$ (4.254)

Then the Lagrangian can be given by

$\mathcal{L = L(}t,u,\dot{u},\Phi_{c},\Phi_{k})$ (4.255)

> $\mathcal{L =}K - V = \frac{1}{2}m{\dot{u}}^{2}\left( 1 - \Phi_{c} \right) - \frac{1}{2}k\left( 1 - \Phi_{k} \right)u^{2}$ (4.256)

$\frac{\partial L}{\partial u} + \frac{\partial L}{\partial\phi_{k}}\frac{\partial\phi_{k}}{\partial u} + \frac{\partial L}{\partial\phi_{c}}\frac{\partial\phi_{c}}{\partial u} - \frac{d}{dt}\left( \frac{\partial L}{\partial\dot{u}} + \frac{\partial L}{\partial\phi_{k}}\frac{\partial\phi_{k}}{\partial\dot{u}} + \frac{\partial L}{\partial\phi_{c}}\frac{\partial\phi_{c}}{\partial\dot{u}} \right) = 0$ (4.257)

Where the thermodynamic state index, $\phi_{k}$, for entropy generation in the spring is given by

$\phi_{k} = \left\lbrack 1 - e^{- \frac{\Delta s_{k}\ m_{s}}{R}\ } \right\rbrack$ (4.258)

[p. 75]
And the thermodynamic state index, $\phi_{c}$, for entropy generation due to dynamic damping is given by

$\phi_{c} = \left\lbrack 1 - e^{- \frac{\Delta s_{c}\ m_{s}}{R}\ } \right\rbrack$ (4.259)

[p. 76]
In the following section, a mass-spring system with friction as the sole source of dissipation is considered.

## 4.5.2 Example Problem: Vibration of a 1-DOF Mass-Spring System

The governing equation of motion for a mass-spring system (Figure 4.14) is derived using unified mechanics theory and compared with the Newtonian equation of motion. It is assumed that during the process, degradation in the spring can be ignored. Therefore, it is assumed that only entropy generation is due to friction between the block and the surface.

> *Figure 4.14, described in words (a description written from the figure, not the author's text; values read off the plot are approximate):* A block of mass m on a rough horizontal surface, connected by a spring of stiffness k to a fixed wall on the left; the block's displacement u(t) is to the right. The contact between the block and the surface carries two coefficients: mu, the Coulomb friction coefficient, and lambda, the thermodynamic friction coefficient.

Figure 4.14 Block diagram of a mass-spring system subjected to friction.

The Lagrangian of the system is given by

$\mathcal{L =}K - V$ (4.260)

where $K\ and\ V$ is the total kinetic energy and total potential energy of the system, respectively. In this example, mass is constant over time. For a mass m, excited by an external force, the total kinetic energy of a conservative system (without damping) is given by the following equation,

$K = \frac{1}{2}m{\dot{\widetilde{u}}}^{2}$ (4.61)

where, $\dot{\widetilde{u}}$ represents the velocity of a mass-spring system in Newtonian mechanics (with no dissipation). In the unified mechanics theory, we express the net kinetic energy of the mass with a final velocity of $\dot{u}$ as follows,

$K = \frac{1}{2}m{\dot{u}}^{2} = \frac{1}{2}m{\dot{\widetilde{u}}}^{2}(1 - \Phi)$ (4.262)

In the same fashion, the potential energy is expressed by introducing entropy generation due only to friction. $\widetilde{u}$ represents the displacement of a mass-spring system in Newtonian mechanics. Note that we assume the entropy generation due to spring degradation is negligible for a one-time pull-release event. Therefore TSI, $\Phi$, represents entropy generation due to friction only.

$V = \frac{1}{2}\ ku^{2} = \frac{1}{2}k{\widetilde{u}}^{2}(1 - \Phi)$ (4.263)

[p. 77]
Hence, the Lagrangian in the unified mechanics theory is given by the following equation,

$\mathcal{L =}\left\lbrack \frac{1}{2}m{\dot{\widetilde{u}}}^{2} - \frac{1}{2}k{\widetilde{u}}^{2} \right\rbrack(1 - \Phi) = \frac{1}{2}m{\dot{u}}^{2} - \frac{1}{2}ku^{2}$ (4.264)

In Equation (4.262), entropy generation due to degradation of the spring stiffness is ignored.

Derivatives of Eq. (4.264) can be calculated as follows

$\frac{\partial\mathcal{L}}{\partial u} = - (1 - \Phi)^{- 1}ku$ (4.265)

$\frac{\partial\mathcal{L}}{\partial\Phi} = \frac{1}{(1 - \Phi)^{2}}\frac{1}{2}m{\dot{u}}^{2} - \frac{1}{(1 - \Phi)^{2}}\frac{1}{2}ku^{2}$ (4.266)

$\frac{\partial\Phi}{\partial u} = \frac{m_{s}}{R}e^{\left( - \Delta S\frac{m_{s}}{R} \right)}\frac{\partial\Delta S}{\partial u} = \frac{m_{s}}{R}(1 - \Phi)\frac{\partial\Delta S}{\partial u}$ (4.267)

Note: Eq. (4.259) is the derivative of entropy with respect to displacement. This term, $\frac{\partial\Phi}{\partial u}$ is taken as zero in Newtonian mechanics, even if it is used in a thermodynamically consistent formulation. Because there is no TSI axis.

$\frac{\partial\mathcal{L}}{\partial\dot{u}} = (1 - \Phi)^{- 1}m\dot{u}$ (4.268)

$\frac{d}{dt}\left( \frac{\partial\mathcal{L}}{\partial\dot{u}} \right) = m\dot{u}\frac{d}{dt}\left( (1 - \Phi)^{- 1} \right) + \frac{1}{(1 - \Phi)}m\ddot{u}$ (4.269)

$\frac{d}{dt}\left( \frac{\partial\mathcal{L}}{\partial\dot{u}} \right) = m\dot{u}\frac{\left( \frac{d\Phi}{dt} \right)}{(1 - \Phi)^{2}} + \frac{1}{(1 - \Phi)}m\ddot{u}$ (4.270)

$\frac{d\Phi}{dt} = \frac{m_{s}}{R}(1 - \Phi)\frac{d\Delta S}{dt}$ (4.271)

$\frac{d}{dt}\left( \frac{\partial\mathcal{L}}{\partial\Phi}\frac{\partial\Phi}{\partial\dot{u}} \right) = \frac{d}{dt}\left( \frac{\partial\mathcal{L}}{\partial\Phi} \right)\frac{\partial\Phi}{\partial\dot{u}} + \frac{\partial\mathcal{L}}{\partial\Phi}\frac{d}{dt}\left( \frac{\partial\Phi}{\partial\dot{u}} \right)$ (4.272)

$\frac{d}{dt}\left( \frac{\partial\mathcal{L}}{\partial\Phi} \right) = \frac{d}{dt}\left( \frac{1}{(1 - \Phi)^{2}}\frac{1}{2}m{\dot{u}}^{2} \right) - \frac{d}{dt}\left( \frac{1}{(1 - \Phi)^{2}}\frac{1}{2}ku^{2} \right)$ (4.273)

$= \frac{1}{2}m{\dot{u}}^{2}\frac{d}{dt}\left( \frac{1}{(1 - \Phi)^{2}} \right) + \frac{1}{(1 - \Phi)^{2}}\frac{d}{dt}\left( \frac{1}{2}m{\dot{u}}^{2} \right) - \frac{1}{2}ku^{2}\frac{d}{dt}\left( \frac{1}{(1 - \Phi)^{2}} \right) - \frac{1}{(1 - \Phi)^{2}}\frac{d}{dt}\left( \frac{1}{2}ku^{2} \right)$ (4.274)

$\frac{d}{dt}\left( \frac{\partial\mathcal{L}}{\partial\Phi} \right) = \left( \frac{1}{2}m{\dot{u}}^{2} - \frac{1}{2}ku^{2} \right)\left( \frac{1}{(1 - \Phi)^{2}}2\frac{m_{s}}{R}\frac{d\Delta S}{dt} \right) + \frac{1}{(1 - \Phi)^{2}}\left( m\ddot{u} - ku \right)\dot{u}$ (4.275)

$\frac{\partial\Phi}{\partial\dot{u}} = \frac{m_{s}}{R}(1 - \Phi)\frac{\partial\Delta S}{\partial\dot{u}}$ (4.276)

$\frac{d}{dt}\left( \frac{\partial\Phi}{\partial\dot{u}} \right) = \frac{m_{s}}{R}\frac{d}{dt}\left( (1 - \Phi)\frac{\partial\Delta S}{\partial\dot{u}} \right)$ (4.277)

$= \frac{m_{s}}{R}\frac{\partial\Delta S}{\partial\dot{u}}\frac{d}{dt}\left( (1 - \Phi) \right) + \frac{m_{s}}{R}(1 - \Phi)\frac{d}{dt}\left( \frac{\partial\Delta S}{\partial\dot{u}} \right)$ (4.278)

or

$\frac{d}{dt}\left( \frac{\partial\Phi}{\partial\dot{u}} \right) = \frac{m_{s}}{R}(1 - \Phi)\frac{d}{dt}\left( \frac{\partial\Delta S}{\partial\dot{u}} \right) - \left( \frac{m_{s}}{R} \right)^{2}(1 - \Phi)\frac{\partial\Delta S}{\partial\dot{u}}\frac{d\Delta S}{dt}$ (4.279)

$\frac{d}{dt}\left( \frac{\partial\mathcal{L}}{\partial\Phi}\frac{\partial\Phi}{\partial\dot{u}} \right) = \left\{ \left( \frac{1}{2}m{\dot{u}}^{2} - \frac{1}{2}ku^{2} \right)\left( \frac{1}{(1 - \Phi)^{2}}2\frac{m_{s}}{R}\frac{d\Delta S}{dt} \right) + \frac{1}{(1 - \Phi)^{2}}\left( m\ddot{u} - ku \right)\dot{u} \right\}\frac{m_{s}}{R}\ \ (1 - \Phi)\frac{\partial\Delta S}{\partial\dot{u}}\ \ \ \ \  + \left\{ \frac{1}{(1 - \Phi)^{2}}\frac{1}{2}m{\dot{u}}^{2} - \frac{1}{(1 - \Phi)^{2}}\frac{1}{2}ku^{2} \right\}\left\{ \frac{m_{s}}{R}(1 - \Phi)\frac{d}{dt}\left( \frac{\partial\Delta S}{\partial\dot{u}} \right) - \left( \frac{m_{s}}{R} \right)^{2}(1 - \Phi)\frac{\partial\Delta S}{\partial\dot{u}}\frac{d\Delta S}{dt} \right\}$ (4.280)

[p. 78]
Finally, we can write the following equilibrium equation,

$\frac{1}{(1 - \Phi)}m\ddot{u} + \frac{1}{(1 - \Phi)}ku + \left( m\frac{m_{s}}{R}\frac{1}{(1 - \Phi)}\frac{d\Delta S}{dt} \right)\dot{u} + \frac{m_{s}}{R}\frac{1}{(1 - \Phi)}\left\{ \frac{1}{2}ku^{2} - \frac{1}{2}m{\dot{u}}^{2} \right\}\frac{\partial\Delta S}{\partial u}\mathcal{+ g}\left( \frac{\partial\Delta S}{\partial\dot{u}} \right) + F = 0$ (4.281)

where the function, $\mathcal{g}$ is the summation of all the terms as a function of $\frac{\partial\Delta S}{\partial\dot{u}}$.

Newtonian mechanics governing equation of motion for the 1-D sliding friction system shown in Figure 4.14 is given by

$m\ddot{u} + \mu mg\ sgn\left( \dot{u} \right) + ku = F$ (4.282)

Where μ is the Coulomb friction coefficient, m is the mass, g is the gravitational constant, and $sgn()$ is the signum function. The damping term ‘C’ in Equation (4.280) is represented by the Coulomb friction force. Equation (4.280) does not include any dissipation other than mechanical work due to friction. However, other dissipative processes are accounted for in the unified mechanics equilibrium Equation (4.279). These additional entropy generation mechanisms are defined in terms of a change in entropy, $\Delta S,$ and represented along the thermodynamic state index axis, $\Phi$. The entropy generation function during the sliding friction is derived in the following section.

[p. 79]
## 4.5.3 Entropy Generation in Sliding Friction Contact: Thermodynamic Fundamental Equation

Mechanical work dissipated during friction sliding is given by the following equation,

$W_{m} = \int_{t_{1}}^{t_{2}}{\mu mg|du|}$ (4.283)

The coefficient of friction, $\mu$ is obtained empirically. It is defined by the critical force required to initiate sliding. However, it does not account for heat \[continuous friction leads to heat generation\] and acoustic losses. The heat generated during sliding friction depends on the velocity. A large temperature increase causes diffusion in the material, and this process is used in friction welding. For simplicity, this example does not account for entropy generation from the diffusion mechanism. Because the purpose of the example is just to derive the dynamic equilibrium equation in unified mechanics theory for a dynamic event. Nevertheless, we simply assume that dissipation from all other ignored entropy-generation mechanisms is proportional to that from mechanical sliding. Hence, we can write the following relation for total dissipation work,

$W_{d}^{T} = (1 + \kappa_{d})W_{m}$ (4.284)

Where,$\ W_{d}^{T}$ is the total dissipation work and $\kappa_{d}$ is the fraction of work dissipated as heat, acoustic losses, diffusion, etc. The initial potential energy of the spring under free vibration will be dissipated as work of friction, heat, acoustic losses, diffusion, etc. However, this conversion cannot be perfect, and some energy will be lost to unintended work. Hence, the specific entropy generated is given by the following equation,

$\mathrm{\Delta}S = \frac{1}{mT}\left( 1 + \kappa_{d} \right)\psi_{s}\int_{t_{1}}^{t_{2}}{m\mu g|du|}$ (4.285)

Where $\psi_{s}$ represents the inefficiency factor, as the ratio between the maximum entropy at which TSI, $\Phi$ tends to unity (say, at $\Phi = 0.99$) and the maximum entropy that the mass-spring system could generate, for initial potential energy in the spring, if it had zero inefficiencies. Hence, by substituting Equation (4.277) in Equation (4.273) we get the following equation,

$\frac{1}{(1 - \Phi)}m\ddot{u} + \frac{1}{(1 - \Phi)}ku + \frac{m_{s}}{R}\frac{1}{(1 - \Phi)}\left\{ \frac{1}{2}ku^{2} + \frac{1}{2}m{\dot{u}}^{2} \right\}\left\lbrack \frac{1}{mT}\left( 1 + \kappa_{d} \right)\psi_{s}\ m\mu g\ sgn\left( \dot{u} \right) \right\rbrack = F$ (4.286)

$\kappa_{d}$ is required to solve Eq. (4.278). To calculate $\kappa_{d}$, we assume the following condition. The rates of heat generation, acoustic losses, and diffusion depend on the state of the contact surfaces and the impulse force generated by friction. Since friction is proportional to normal reaction, it will be impulsive when a normal force is impulsive. Due to unevenness (asperity) of the contact surface, a sudden change in the direction of the normal contact force generates an impulsive friction force in addition to the sliding friction force. The impulse force from interfacial surface asperities increases dissipation. It is shown in the literature that the rate of dissipation is maximum in the initial state and is dependent on the TSI,$\ \Phi$. Similarly, if we represent the dependence of $\kappa_{d}$ on $\Phi$ and propose the following relation for the determination of the $\kappa_{d}$ with $\Phi$ and propose the following relation for the determination of the parameter, $\kappa_{d}$.

$\kappa_{d} = \Phi\left( \frac{\lambda mg\ \Delta t}{m\left| \dot{u} \right|} \right)$ (4.287)

[p. 80]
Where $\Delta t$ represents the duration for which the momentum is calculated and $\lambda$ is the thermodynamic friction coefficient. The inefficiency factor, $\psi_{s}$ representing the dissipation of initial strain energy during a free vibration. Once the TSI $\Phi$, is close to unity (say 0.99), the maximum entropy for a value of, assuming $\Phi_{c} = 1$, can be calculated from TSI as follows,

$\Phi = \ \Phi_{critical}\left\lbrack 1 - e^{- \Delta S\ \frac{m_{s}}{R}} \right\rbrack$ (4.288)

When $\Delta S_{u}' = 4.605\frac{R}{m_{s}}$, $\Phi_{critical} = 0.99$. Keep in mind that Eq. (4.286) is an exponential function, hence, $\Phi_{critical} = 1.0\ \ only\ when\ \Delta S = \ \infty$.

Where, $\Delta S_{u}'$ is the maximum entropy, for which TSI is close to unity. For any initial potential energy, the maximum entropy generation cannot be more than the initial potential energy; it is given by the following equation,

$\Delta S_{u} = \frac{1}{mT}\frac{1}{2}\ {k\ u}_{0}^{2}$ (4.289)

Where, $u_{0}$ is the initial excitation displacement (initial condition. Hence, the inefficiency factor is given by the following equation,

$\psi_{s} = \frac{\Delta{S'}_{u}}{\Delta S_{u}}$ (4.290)

Of course, if we calculate until $\Delta S = \ \infty$ $\ \psi_{s} = 1\ \ will\ be\ equal\ to\ one.$ It is less than one $\psi_{s} < 1$ because we are stopping calculations at $\Phi = 0.99\$

Equation (4.278) is solved together with Equation (4.277) and Equation (4.282), and the results are presented in the following section.

## 4.5.4 Comparison with Newtonian Mechanics Results

Free vibration analysis is performed for a single-degree-of-freedom system under frictional damping. Equations (4.274) and (4.278) are solved by using Newmark’s method in MATLAB. The model parameters used in the present study are listed in Table 1.

| **Parameter** | **Value** | **Unit** |
|----|:--:|----|
| Spring stiffness,$\ k$ | 
``` math
6.3 \times 10^{5}
``` | N/m |
| Mass, $m$ | 2 | kg |
| Critical TSI, $\Phi_{cri}$ | 0.99 | unitless |
| Friction coefficient, $\mu$ | 0.2 | unitless |
| Thermodynamic friction coefficient, $\lambda$ | 0.003 | unitless |
| Molar mass for iron, $m_{s}$ | 
``` math
55.84 \times 10^{- 3}
``` | Kg/mol |
| Initial spring displacement at t = 0, $u_{0}$ | 
``` math
6.25 \times 10^{- 4}
``` | m |

[p. 81]
**Table 4. 1** Parameters used in the example.

Simulation results are plotted in Figures 4.15 through 4.18 for the input parameters given in Table 1. The solution of the equation of motion in unified mechanics theory and Newtonian mechanics for damped oscillation of the mass are shown in Figure 4.15 for displacement time history and Figure 4.16 for velocity time history, respectively. It can be readily noticed that both models capture damped oscillation. However, the decay in amplitude is linear for the Newtonian mechanics model, and in unified mechanics, the response is nonlinear. Experimental results on similar models show that the amplitude decay is nonlinear. Since the response of the mass-spring system in the unified mechanics equilibrium equation is dependent on the entropy evolution within the system, a detailed study is required to get the entropy generation function, also known as the thermodynamic fundamental equation. However, this simple example is limited to the derivation of the governing equation of motion using the fundamental principles of the unified mechanics theory.

> *Figure 4.15, described in words (a description written from the figure, not the author's text; values read off the plot are approximate):* Displacement u (vertical axis, m, from -0.0007 to 0.0007) against time (horizontal axis, s, from 0 to 0.40) for the mass-spring oscillator with friction of Table 4.1, from the UMT model (solid black line) and Newton's model (dotted red line). Both start at the initial displacement of about 0.000625 m and oscillate rapidly with a decaying amplitude, and both come to rest at about 0.28 s, after which the displacement stays at zero. The envelope of Newton's model shrinks linearly, along straight lines; the UMT model's amplitude shrinks faster at first and more slowly later, along curved lines, so its amplitudes are smaller than Newton's through most of the motion.

**Figure 4. 15** Displacement time history for a damped oscillator in the presence of contact surface friction.

> *Figure 4.16, described in words (a description written from the figure, not the author's text; values read off the plot are approximate):* Velocity v (vertical axis, m/s, from -0.4 to 0.4) against time (horizontal axis, s, from 0 to 0.45) for the same oscillator, from the UMT model (solid black line) and Newton's model (dotted red line). The first peaks are about +/-0.34 m/s. The oscillations decay, linearly in Newton's model and faster at first in the UMT model, and both reach zero velocity at about 0.28 s and stay there.

[p. 82]
**Figure 4.16** Velocity time history for a damped oscillator in the presence of contact surface friction.

Figure 4.17 shows the response of the mass-spring oscillator subjected to friction, along the Thermodynamic State Index axis. In the present context, the TSI axis represents the thermodynamic state of oscillation. Hence, the interpretation of TSI in this example is limited to the dissipation of initial strain energy stored in the spring. As shown in Figure 4.17, the oscillations dampen, and the strain energy and kinetic energy of the mass-spring system decay. Even though the Newtonian equation of motion for the mass-spring system accounts for damping due to friction using a pseudo-linear force, it does not directly address the thermodynamics of energy dissipation. However, the unified mechanics theory accounts for the thermodynamics of the system in the equation of motion, as derived in Equation (4.273). The dynamic equation of motion in unified mechanics theory must account for all dissipative processes in the thermodynamic fundamental equations. Unfortunately, these equations are not readily available and must be derived.

> *Figure 4.17, described in words (a description written from the figure, not the author's text; values read off the plot are approximate):* The UMT model's displacement u (left axis, m, from -0.0006 to 0.0006, solid blue line) and velocity v (right axis, m/s, from -0.4 to 0.4, dotted purple line) plotted against the thermodynamic state index (horizontal axis, TSI, from 0 to 1) instead of time. The displacement starts at about 0.000625 m with the velocity at zero. Along the TSI axis the oscillations become ever more closely spaced and their amplitudes shrink, converging to zero displacement and zero velocity as the TSI approaches 1: the initial strain energy stored in the spring is fully dissipated at a TSI of 1.

[p. 83]
**Figure 4.17** The response of the mass-spring oscillator along with the Thermodynamic State Index (TSI) axis.

Figure 4.18 shows the variation in displacement-amplitude decay for different frictional coefficients. The linear amplitude decay of the Newtonian equation of motion for friction is not supported by experiments. Tangents to the curves in Fig. 4.18 show that the rate of amplitude decay in the unified mechanics theory-based models is higher in the initial stage of oscillation than in the final stage. This could be due to the macro-level model approximations for the entropy generation equation assumed in Equation (4.277). A detailed study is required to identify all sources of entropy generation active at the contact surfaces of the friction block model. Such a study can help reproduce the nonlinear response observed in friction block experiments.

> *Figure 4.18, described in words (a description written from the figure, not the author's text; values read off the plot are approximate):* Displacement amplitude (vertical axis, m, from 0 to 0.0006) against time (horizontal axis, s, from 0 to 2.4) for three friction coefficients, mu = 0.025 (black), 0.1 (blue) and 0.2 (green), from the UMT model (solid lines with markers) and Newton's model (thin dotted lines). In Newton's model the amplitude falls along a straight line from the initial 0.000625 m to zero: at about 2.2 s for mu = 0.025, about 0.5 s for mu = 0.1 and about 0.28 s for mu = 0.2. The UMT curves reach zero at about the same times but are curved, falling fastest at the start and more slowly later: for mu = 0.025 the UMT amplitude is about 0.0004 m at 0.4 s, where Newton's is about 0.0005 m. The higher the friction coefficient, the sooner the oscillation stops.

**Figure 4. 18** displacement amplitude versus time for various static friction coefficient values

The unified mechanics theory captures the time at which oscillation stops, as predicted by using the Newtonian mechanics equation of motion. However, the thermodynamic fundamental equation used in this simple example is very crude, with several oversimplifications.

## 4.5.5 Comparison with Experimental Data

Test data published in the literature by Feeney and Liang (1996) are used to compare predictions from the dynamic equilibrium of the unified mechanics theory (UMT) and Newton’s equilibrium Equation. Feeney and Liang's (1996) experimental setup consists of a mass-spring single-degree-of-freedom system with dry friction \[46\] subjected to an initial displacement. A linear voltage differential transformer is used to sense the motion of mass. The combined effect of Coulomb friction and viscous damping on a single-degree-of-freedom system is investigated using an experimental setup reported in Liang (2005). A list of the model parameters used in this comparative study is given in Table 2.

**Table 2.** Parameters used to compare UMT, Newtonian mechanics, and experimental data.

| **Parameter** | **Value** | **Unit** |
|----|:--:|----|
| Spring stiffness,$\ k$ | 
``` math
54
``` | N/m |
| Critical TSI, $\Phi_{c}$ | 1 | \- |
| Thermodynamic friction coefficient, $\lambda$ | 0.003 | \- |
| Mass, $m$ | 1.51 | kg |
| Sliding friction coefficient, $\mu$ | 
``` math
4.23 \times 10^{- 4}
``` | \- |
| Molar mass for iron, $m_{s}$ | 
``` math
55.84 \times 10^{- 3}
``` | Kg/mol |
| Displacement at t = 0, $u_{0}$ | 
``` math
4.25 \times 10^{- 3}
``` | m |

[p. 84]
Simulations and test data for displacements and displacement amplitudes of vibration are shown in Figures 4.19 and 4.20, respectively. Both the unified mechanics theory and Newtonian mechanics capture the damped oscillations under Coulomb friction. The amplitude variations, as shown in Figure 4.20, show a different trend for the unified mechanics theory when compared with the predictions using Newton’s equation of motion. Newton’s equation of motion predicts results closer to the test data. However, it is to be noted that the Newtonian mechanics model’s parameter involves experimental curve-fit data, representing the frictional force. Nevertheless, the unified mechanics theory-based model involves TSI, which evolves under the thermodynamics of dissipative mechanisms associated with friction along the TSI axis. Hence, UMT tracks dissipated energy rather than displacement. Therefore, it is expected that empirical models based on Newtonian mechanics give a better match to the experiment from which they are obtained.

> *Figure 4.19, described in words (a description written from the figure, not the author's text; values read off the plot are approximate):* Displacement u (vertical axis, m, from -0.005 to 0.005) against time (horizontal axis, s, from 0 to 15) for the single-degree-of-freedom friction experiment of Feeney and Liang (parameters in Table 2): the UMT model (thin black line), Newton's model (dash-dot red line) and the test data (thick blue line). All three start at about 0.0042 m and oscillate with a decaying amplitude at about the same period, roughly 0.9 s. The models follow the measured positive peaks closely, while the measured negative peaks are deeper than either model predicts, about -0.0045 m in the first half-cycle. Newton's model comes to rest first, at about 8.6 s; the measured motion stops at about 9.6 to 10 s and settles at about -0.0004 m rather than at zero; the UMT model keeps oscillating with a small amplitude and comes to rest last, at about 11.5 s.

**Figure 4. 19** Comparison between simulation predictions and test data for the displacement time history, after Bin Jamal et al (2020)

> *Figure 4.20, described in words (a description written from the figure, not the author's text; values read off the plot are approximate):* Displacement amplitude (vertical axis, x 10^-3 m, from 0 to 5) against time (horizontal axis, s, from 0 to 12) for the same experiment: test data (solid black line), Newton's model (dashed red line) and the UMT model (dash-dot blue line). All three start at about 3.8 to 3.9 x 10^-3 m. Newton's model falls along a straight line, to about 0.25 x 10^-3 m at about 8.5 s. The test data fall slowly at first (about 3.7 x 10^-3 m at 1.4 s), then roughly linearly, to about 0.2 x 10^-3 m at about 9.9 s. The UMT model falls fastest at first (about 2.9 x 10^-3 m at 1.4 s, below the test data), then more slowly, crosses the test data at about 7 s and ends at about 0.2 x 10^-3 m at about 10.8 s. Newton's model stays closer to the measured amplitudes through most of the motion; the UMT model comes closer to the measured duration of the vibration.

[p. 85]
**Figure 4. 20** Comparison between the predictions and test data for the amplitude time history, after Bin Jamal et al (2020)

Spring stiffness is assumed to be isotropic under compressive and tensile loading. Newton’s equilibrium equation agrees with the initial positive peaks of half-cycles of oscillation, but does not predict the negative peaks of initial half-cycle data for displacement. When comparing the duration of free vibration, UMT yields a result closer to the test data. Since the equilibrium equation in UMT is a function of the thermodynamic fundamental equation, the model requires accurate entropy computation to obtain a solution that matches the test data.

Here, we conclude the formulation of the unified mechanics theory. In the following chapters, the theory's applications are discussed in greater detail.

[p. 86]
**\**

## 4.6 Rigorous Lagrangian Derivation of the Fluid Momentum Equations

In classical fluid mechanics, deriving the Navier-Stokes equations from a pure Action Principle is notoriously difficult because a conventional unconstrained Hamilton principle for a conservative mechanical subsystem does not, by itself, specify viscous dissipation or irreversible thermodynamic evolution. In the Unified Mechanics Theories’ space-time-Thermodynamic State Index (TSI) coordinate system, we formulate the mechanical balance using the Lagrange-d’Alembert principle, with energy and dissipative virtual work dependent on the Thermodynamic State Index, and couple it to thermodynamic evolution through the local first law and atomic-scale matching conditions. This derivation obeys the laws of UMT to compressible fluid mechanics. We present a derivation of the compressible fluid momentum equations, originating in the Material reference configuration and pushed forward to the Spatial frame. Furthermore, we establish how to derive the macroscopic viscous stress consistently with atomic entropy-generating mechanisms, to be closed by proposed atomically derived viscous constitutive relations rather than empirically curve-fitted viscosity coefficients at the macro scale. Combining this mechanical balance with the local First Law of Thermodynamics, we show that structural degradation releases stored potential energy as heat, yielding a conditional proof of thermodynamic admissibility via the Clausius-Duhem inequality under specified constitutive assumptions.

In this UMT fluid mechanics formulation, irreversible thermodynamics are represented by evolution along the linearly independent TSI axis, its coupling to energy and stress, and the atomic-scale entropy-generating mechanisms.

## 4.6.1 The UMT Lagrangian, Virtual Work, and Constitutive Objectivity

We formulate the mechanics strictly in the Material (Lagrangian) Reference Configuration ($\Omega_{0}$) and subsequently push forward to the Spatial (Eulerian) Configuration ($\Omega_{t}$). Let the independent mechanical field be the material displacement $\mathbf{u}(\mathbf{X},t)$. The deformation gradient tensor is given by

$\mathbf{F} = \mathbf{I} + \nabla_{0}\mathbf{u}$ (4.291)

with the Jacobian determinant given by

$J = det\mathbf{F}$ (4.292)

Mass conservation is an exact algebraic identity

$\rho_{0} = \rho J$ (4.293)

**Notation and kinematics.** Throughout this section, $\nabla_{0}$ denotes differentiation with respect to the material coordinates $\mathbf{X}$, and $\nabla_{x}$ denotes differentiation with respect to the spatial coordinates $\mathbf{x}$. The spatial velocity is related to the material displacement by

$\mathbf{v}(\mathbf{x}(\mathbf{X},t),t) = {\frac{\partial\mathbf{u}(\mathbf{X},t)}{\partial t}\text{│}}_{\mathbf{X}},\quad\quad\mathbf{x}(\mathbf{X},t) = \mathbf{X} + \mathbf{u}(\mathbf{X},t)$ (4.294)

The spatial rate-of-deformation tensor is given by

$\mathbf{D} = \frac{1}{2}\lbrack\nabla_{x}\mathbf{v} + {(\nabla_{x}\mathbf{v})}^{T}\rbrack$ (4.295)

[p. 87]
An overdot denotes differentiation following a material particle. For a spatially (Euler) represented field $a(\mathbf{x},t)$,

$\dot{a} = \frac{Da}{Dt} = {\frac{\partial a}{\partial t}\text{│}}_{\mathbf{x}} + \mathbf{v} \cdot \nabla_{x}a$ (4.296)

For the corresponding material (Lagrangian) representation $A(\mathbf{X},t) = a(\mathbf{x}(\mathbf{X},t),t)$, the same derivative is

$\dot{a} = {\partial A/\partial t\text{│}}_{\mathbf{X}}$ (4.297)

Thus, in this derivation, the overdot on material quantities such as $\mathbf{u}$, $\mathbf{F}$, and $\mathbf{E}$ denote time derivatives at fixed $\mathbf{X}$.

To ensure the resulting inertial equations of motion are Galilean invariant, the macroscopic kinetic energy density is given by

$\mathcal{K =}\frac{1}{2}\rho_{0}{\dot{u}}_{i}{\dot{u}}_{i}$ (4.298)

remains completely unweighted by the TSI. Keeping it unweighted guarantees that the resulting inertial equations of motion (acceleration) remain strictly invariant under a Galilean boost

($\mathbf{v} \rightarrow \mathbf{v} + \mathbf{V}_{0}$)

$\mathbf{v}$ is the velocity of the object as measured in frame of reference S. A Galilean boost (a spatial coordinate transformation between two inertial frames of reference moving relative to each other at a constant speed, $\mathbf{V}_{0}$), represents the relative velocity between the two reference frames along a given axis. In mathematical context, if frame of reference S' is moving at a constant relative velocity, $\mathbf{V}_{0}$ along the x-axis with respect to frame of reference S.

For a genuinely compressible thermodynamic fluid, the internal reversible potential energy density (per unit reference volume), $W(J,s)$, is defined as a function of both the objective volume ratio $J$ and the specific entropy $s$. We assume a specified physical reference state, to be supplied with the constitutive energy model, for which $W \geq 0$ on the modeled physical domain.

The total internal energy density incorporates structural degradation via the atomic-scale entropy generation mechanism-specific Thermodynamic State Index,\[ $\Phi_{k} \in \lbrack 0,1)\rbrack$, representing the entropy-driven loss of potential load-bearing capacity (e.g., molecular chain scission or cavitation, etc.) :

$U_{int}(J,s,\Phi_{k}) = W(J,s)(1 - \Phi_{k})$ (4.300)

The conservative Lagrangian density is thus

$\mathcal{L}_{cons}\mathcal{= K -}U_{int}$ (4.301)

The physical thermodynamic temperature $T$ and the undegraded reference pressure $p_{0}$ are defined from the exact differential of the internal energy

$\rho_{0}T = \left( \frac{\partial U_{int}}{\partial s} \right)_{J,\Phi_{k}} = (1 - \Phi_{k})\left( \frac{\partial W}{\partial s} \right)_{J},\quad\quad p_{0} = - \left( \frac{\partial W}{\partial J} \right)_{s}$ (4.302)

[p. 88]
During an actual process, $s$ and $J$ generally evolve as well. Differentiating the temperature relation gives:

$\dot{T} = \frac{(1 - \Phi_{k})}{\rho_{0}}\left( W_{sJ}\dot{J} + W_{ss}\dot{s} \right) - \frac{W_{s}}{\rho_{0}}{\dot{\Phi}}_{k}$ (4.303)

The last term is the temperature change associated with increasing $\Phi_{k}$ at fixed $J,s$. The first two terms describe the accompanying changes in volume and entropy.

To account for irreversible viscous friction objectively, while ensuring the constitutive symmetry of a simple fluid, we must impose constitutive restrictions appropriate to the intended fluid to avoid an unphysical microstructural history represented by arbitrary reference-deformation dependence. Objectivity alone is insufficient; this affects the constitutive closure, not the algebra of the momentum and entropy balances. Therefore, we begin with an objective spatial (Eulerian) dissipation pseudo-potential,

$\widehat{\mathcal{D}}(\mathbf{D},T,\rho)$ (4.304)

The instantaneous potential representation applies to microscopic responses that admit this local constitutive form. Responses with additional structural storage or memory require the corresponding physical state variables

The material (Lagrangian) pseudo-potential $\mathcal{D}_{0}$ is defined as the exact volumetric pull-back of this spatial potential:

$\mathcal{D}_{0}(\mathbf{F},\dot{\mathbf{E}},T,\rho_{0}) = J\widehat{\mathcal{D}}(\mathbf{F}^{- T}\dot{\mathbf{E}}\mathbf{F}^{- 1},T,\rho_{0}/J)$ (4.305)

Where

$\dot{\mathbf{E}} = \frac{1}{2}({\dot{\mathbf{F}}}^{T}\mathbf{F} + \mathbf{F}^{T}\dot{\mathbf{F}})$ (4.306)

is the objective Green-Lagrange strain rate. By defining the potential via this exact pull-back, we guarantee that the resulting spatial viscous stress depends on the current rate of deformation and specified current thermodynamic state index, rather than on an arbitrary accumulated reference deformation (such as the Left Cauchy-Green deformation tensor $\mathbf{B} = \mathbf{F}\mathbf{F}^{T}$), definitively averting unphysical solid-like memory effects.

The First Piola-Kirchhoff viscous stress tensor is derived as

$\mathbf{P}_{visc} = \mathbf{F}\frac{\partial\mathcal{D}_{0}}{\partial\dot{\mathbf{E}}}$ (4.307)

In the Lagrange-d’Alembert formulation, the virtual work includes the external body forces ($\mathbf{b}$) and the non-conservative internal viscous forces scaled by the kinetic degradation TSI index $\Phi_{c}$

$\delta\mathcal{W}_{nc} = \int_{\Omega_{0}}^{}\left\lbrack \rho_{0}\mathbf{b} \cdot \delta\mathbf{u} - (1 - \Phi_{c})\mathbf{P}_{visc}:\delta\mathbf{F} \right\rbrack d\Omega_{0}$ (4.308)

[p. 89]
## 4.6.2 The Lagrange-d’Alembert Variation and Push-Forward

The Lagrange-d’Alembert Principle is given by,

$\delta\int\mathcal{L}_{cons}\, d\Omega_{0}\, dt + \int\delta\mathcal{W}_{nc}\, dt = 0$ (4.309)

While the TSI represents a linearly independent thermodynamic state index axis in the 5D UMT manifold, mechanism-specific indices ($\Phi_{c},\Phi_{k}$) and specific entropy $s$ parameterize the thermodynamic state along that linearly independent axis. Their evolution along a physical trajectory is governed by separate thermodynamic equations. Thus, during the mechanical virtual variation with respect to displacement, they are treated as prescribed fields:

$\left. \ \delta s \right|_{\delta\mathbf{u}} = 0$, $\left. \ \delta\Phi_{c} \right|_{\delta\mathbf{u}} = 0$, and $\left. \ \delta\Phi_{k} \right|_{\delta\mathbf{u}} = 0$ (4.310)

Taking the variation with respect to $u_{i}$, integrating by parts, and setting boundary terms to zero yields the momentum equations in the **material configuration**,

$\frac{d}{dt}\left( \rho_{0}{\dot{u}}_{i} \right) = \frac{\partial}{\partial X_{J}}\left\lbrack \left( \frac{\partial W(J,s)}{\partial F_{iJ}} \right)_{s}(1 - \Phi_{k}) \right\rbrack + \frac{\partial}{\partial X_{J}}\left\lbrack \mathbf{P}_{visc,iJ}(1 - \Phi_{c}) \right\rbrack + \rho_{0}b_{i}$ (4.311)

Utilizing Jacobi’s formula,

$\partial J/\partial\mathbf{F} = J\mathbf{F}^{- T}$ (4.312)

the derivative of the potential is exactly,

$\left( \frac{\partial W}{\partial\mathbf{F}} \right)_{s} = - p_{0}J\mathbf{F}^{- T}$ (4.313)

Therefore, the material pressure divergence is given by

$\nabla_{0} \cdot \left\lbrack - p_{0}J\mathbf{F}^{- T}(1 - \Phi_{k}) \right\rbrack$ (4.314)

We apply the Piola transformation to push-forward to the Eulerian frame. Dividing by $J$, utilizing $\rho = \rho_{0}/J$, and mapping to spatial velocity $\mathbf{v}$, the inertial term becomes

$\rho\frac{D\mathbf{v}}{Dt}$ (4.315)

Applying Piola’s Identity given by,

($\nabla_{0} \cdot (J\mathbf{F}^{- T}) = \mathbf{0}$ (4.316)

to the pressure term yields,

$- \frac{1}{J}\nabla_{0} \cdot \left\lbrack p_{0}J\mathbf{F}^{- T}(1 - \Phi_{k}) \right\rbrack = - \nabla_{x}\left\lbrack p_{0}(1 - \Phi_{k}) \right\rbrack = - (1 - \Phi_{k})\nabla_{x}p_{0} + p_{0}\nabla_{x}\Phi_{k}$

(4.317)

[p. 90]
Since this term is on the right-hand side of the momentum equation, the gradient sign distributes appropriately.

The material dissipation potential was defined as an exact pull-back, pushing forward the viscous stress

$\mathbf{\tau}_{eff} = \frac{1}{J}\mathbf{F}\frac{\partial\mathcal{D}_{0}}{\partial\dot{\mathbf{E}}}\mathbf{F}^{T} = \left( \frac{\partial\widehat{\mathcal{D}}}{\partial\mathbf{D}} \right)_{\mathbf{F},T,\rho_{0}}$ (4.318)

yields the spatial potential $\widehat{\mathcal{D}}$ directly. Applying the spatial divergence product rule gives

$(1 - \Phi_{c})\nabla_{x} \cdot \mathbf{\tau}_{eff} - \mathbf{\tau}_{eff} \cdot \nabla_{x}\Phi_{c}$ (4.319)

Assembling these components yields the finalized **UMT Compressible Fluid Momentum Equation** as follows,

$\rho\frac{D\mathbf{v}}{Dt} = - (1 - \Phi_{k})\nabla_{x}p_{0} + p_{0}\nabla_{x}\Phi_{k} + (1 - \Phi_{c})\nabla_{x} \cdot \mathbf{\tau}_{eff} - \mathbf{\tau}_{eff} \cdot \nabla_{x}\Phi_{c} + \rho\mathbf{b}$ (4.320)

Where the terms $( + p_{0}\nabla_{x}\Phi_{k})$ and $( - \mathbf{\tau}_{eff} \cdot \nabla_{x}\Phi_{c})$ represent force-density contributions driven by spatial gradients of the thermodynamic state indices, indicating that fluid motion is directly coupled to spatial variations in material degradation.

## 4.6.3 Energy Balance and Thermodynamic Evolution

To resolve the thermodynamic evolution of the fluid, we apply the local First Law of Thermodynamics (Energy Balance) within the UMT laws. The material time derivative of the total internal energy density is given by

$U_{int} = W(J,s)(1 - \Phi_{k})$ (4.321)

along a physical process is

${\dot{U}}_{int} = - (1 - \Phi_{k})p_{0}\dot{J} + \rho_{0}T\dot{s} - W{\dot{\Phi}}_{k}$ (4.322)

Note the emergence of $\left( - W{\dot{\Phi}}_{k} \right)$, representing the loss of stored potential energy due to structural degradation.

The local energy balance equates ${\dot{U}}_{int}$ to the internal mechanical stress power, heat flux divergence ($\mathbf{Q}$), and external heat supply ($r_{0}$). The internal mechanical power is given by

$\mathcal{P}_{int} = \left\lbrack - p_{0}J\mathbf{F}^{- T}(1 - \Phi_{k}) + \mathbf{P}_{visc}(1 - \Phi_{c}) \right\rbrack:\dot{\mathbf{F}} = - p_{0}(1 - \Phi_{k})\dot{J} + (1 - \Phi_{c})\mathbf{P}_{visc}:\dot{\mathbf{F}}$ (4.323)

Equating ${\dot{U}}_{int}$ and $\mathcal{P}_{int}$ reveals that the reversible pressure power cancels exactly,

$\rho_{0}T\dot{s} = (1 - \Phi_{c})\mathbf{P}_{visc}:\dot{\mathbf{F}} + W{\dot{\Phi}}_{k} - \nabla_{0} \cdot \mathbf{Q} + \rho_{0}r_{0}$ (4.324)

Pushing this forward to the spatial frame (dividing by $J$ and mapping $\mathbf{D}$ and $\mathbf{q}$) yields the local Eulerian (spatial) entropy balance equation, which is given by

$\$ $\sigma = \rho\dot{s} + \nabla_{x} \cdot \left( \frac{\mathbf{q}}{T} \right) - \frac{\rho r}{T} = \frac{(1 - \Phi_{c})\mathbf{\tau}_{eff}:\mathbf{D}}{T} - \frac{\mathbf{q} \cdot \nabla_{x}T}{T^{2}} + \frac{W}{JT}{\dot{\Phi}}_{k}$ (4.325)

[p. 91]
For the adopted UMT internal-energy dependence, structural evolution contributes $W{\dot{\Phi}}_{k}$ to the internal-energy redistribution and $\frac{W}{JT}{\dot{\Phi}}_{k}$ to the entropy-production balance. As the material structurally degrades (${\dot{\Phi}}_{k} > 0$), stored potential energy is irreversibly released as internal heat, thereby contributing to the total entropy production ($\sigma$).

## 4.6.4 Atomic-to-Continuum Scale Matching Condition and Thermodynamic Admissibility

A central requirement of the Unified Mechanics Theory is eliminating empirical, phenomenological curve-fitting parameters obtained from macroscale test data. The viscous response and its associated heat generation must not be supplied by an assumed, curve-fitted macroscopic dynamic viscosity coefficient. Instead, they must be calculated strictly from the underlying atomic entropy-generating mechanisms.

To consistently map the microscopic calculations to the continuum UMT equations, we must explicitly distinguish the microscopically calculated physical stress from the undegraded reference stress. Microscopic transport calculations are identified explicitly as current-state physical responses or as reference responses. As a constitutive convention, we choose to calculate an undegraded reference response microscopically and then apply the TSI multiplier.

Reference microscopic transport functions are evaluated for the specified undegraded material structure at the current physical temperature, density, and imposed deformation rate. The subscript 0 denotes the undegraded structural response, not necessarily the initial thermodynamic state. Reference and physical entropy-production densities are expressed on the same current-volume basis. Atomic-scale simulations model the pristine, undegraded fluid state to calculate the reference atomic entropy production,\[ denoted $\sigma_{atom,0}^{visc}$\], and the reference microscopic stress $\mathbf{\tau}_{micro,0}$.

The continuum effective stress is then identified directly with this reference state,

$\mathbf{\tau}_{eff} = \mathbf{\tau}_{micro,0}$ (4.326)

The actual physical viscous stress is obtained by applying the TSI degradation as an explicit constitutive operation:

$\mathbf{\tau}_{v} = (1 - \Phi_{c})\mathbf{\tau}_{eff}$ (4.327)

Consequently, the physical atomic entropy production $\sigma_{atom}^{visc}$, must correspond to the resulting weighted physical response,

$\sigma_{atom}^{visc} = (1 - \Phi_{c})\sigma_{atom,0}^{visc}$ (4.328)

The **Atomic-Scale-to-Continuum-Scale Matching Condition** requires consistency between atomically calculated viscous entropy production and continuum viscous power. The viscous stress tensor and dissipation potential must be obtained from a compatible microscopic constitutive calculation satisfying this condition,

$(1 - \Phi_{c})\mathbf{\tau}_{eff}:\mathbf{D} = T\sigma_{atom}^{visc} = T(1 - \Phi_{c})\sigma_{atom,0}^{visc} \Longrightarrow \mathbf{\tau}_{eff}:\mathbf{D} = T\sigma_{atom,0}^{visc}$ (4.329)

[p. 92]
From this relation, for specific flow regimes such as a simple shear flow ($v_{x} = \dot{\gamma}y$), the apparent undegraded shear viscosity can be physically extracted as:

$\mu_{app,0} = \frac{\tau_{eff,xy}}{\dot{\gamma}} = \frac{T\sigma_{atom,0}^{visc}}{{\dot{\gamma}}^{2}}\quad(\dot{\gamma} \neq 0)$ (4.330)

We should clarify that $\eta_{0}$ and $\mu_{app,0}$ denote the same reference shear-viscosity quantity when the response is in the linear Newtonian regime.

Consequently, the actual physical apparent shear viscosity is explicitly determined as:

$\mu_{app,physical} = (1 - \Phi_{c})\mu_{app,0}$ (4.331)

To close the predictive model and ensure monotonic non-decrease (${\dot{\Phi}}_{k} \geq 0$), the Thermodynamic State Indices must be driven by the accumulated ***internally generated*** specific entropy ($s_{gen,i}$). Generated entropy must be distinguished from total local entropy change ($s$) when establishing monotone TSI evolution, as total entropy can decrease due to reversible heat loss. The present result assumes admissible TSI evolution and proves the resulting inequality conditionally; the entropy generation mechanism-specific closure must make this distinction explicit. For a specific mechanism $i$, this is formally defined as:

$\Phi_{i} = 1 - exp\left( - \frac{m_{s}s_{gen,i}}{R} \right),\quad\text{where}\quad s_{gen,i}(t) = s_{gen,i}(t_{0}) + \int_{t_{0}}^{t}\frac{\sigma_{i}}{\rho}\, dt'$ (4.332)

Here, $m_{s}$ is the molar mass (expressed in $kg \cdot mol^{- 1}$ consistent with the specific entropy in $J \cdot kg^{- 1} \cdot K^{- 1}$) and $R$ is the universal gas constant. This assumes the ratio $m_{s}/R$ is constant for the modeled material. For implementation, the initial accumulated history must be represented consistently by specifying the initial value $s_{gen,i}(t_{0})$ or $\Phi_{i}(t_{0})$; a previously evolved material need not begin with $\Phi_{i} = 0$. Because the atomic entropy production is nonnegative ($\sigma_{i} \geq 0$), this definition guarantees ${\dot{\Phi}}_{i} \geq 0$ universally along the material trajectory.

For example, if the kinetic energy degradation index $\Phi_{c}$ is driven by the modeled physical viscous entropy production, the consistent source assignment would be,

${\dot{s}}_{gen,c} = \frac{(1 - \Phi_{c})\sigma_{atom,0}^{visc}}{\rho},\quad\text{and hence}\quad{\dot{\Phi}}_{c} = \frac{m_{s}}{R\rho}(1 - \Phi_{c})^{2}\sigma_{atom,0}^{visc}$ (4.333)

The atomic-scale entropy source driving $\Phi_{k}$ likewise needs to be identified at the atomic level and made compatible with the structural entropy contribution $\frac{W}{JT}{\dot{\Phi}}_{k}$. Different mechanisms must not receive overlapping entropy contributions without an explicit explanation of the partition.

By applying the matching condition, we substitute the mechanical stress power in the entropy balance equation directly with the atomic entropy generation rate. Applying Fourier’s law of heat conduction

$\mathbf{q} = - k_{th}\nabla T$ (4.334)

the total local entropy production rate becomes,

$\sigma = (1 - \Phi_{c})\sigma_{atom,0}^{visc} + \frac{k_{th}|\nabla T|^{2}}{T^{2}} + \frac{W}{JT}{\dot{\Phi}}_{k}$ (4.335)

[p. 93]
Provided that the atomically calculated reference viscous entropy production is nonnegative ($\sigma_{atom,0}^{visc} \geq 0$), the thermal conductivity is nonnegative ($k_{th} \geq 0$), the reference stored energy is established such that $W \geq 0$ on the modeled state domain, structural degradation is monotonically non-decreasing (${\dot{\Phi}}_{k} \geq 0$), and the physical domain conditions $J > 0$ and $T > 0$ hold, the entropy production is nonnegative under the stated assumptions:

$\sigma \geq 0$ (4.336)

Under these stated constitutive and evolutionary assumptions, the field equations formulated within the UMT Lagrange-d’Alembert principle yield nonnegative local entropy production and are explicitly consistent with the Clausius-Duhem inequality. A complete predictive model is obtained once the entropy generation mechanism-specific atomic-scale formulations for $\sigma_{atom,0}^{visc}$ are obtained.

## 4.6.5 Methods to Calculate Viscosity Without Fitting a Macroscopic Coefficient

A central requirement of the UMT framework is to replace empirical macroscopic viscosity coefficients with mechanism-specific, atomic-scale thermodynamic fundamental equations. Because the nature of these microscopic mechanisms varies fundamentally across different fluids and states of matter, multiple rigorous pathways can be coupled to the UMT framework. Five alternatives below are proposed microscopic closures to satisfy the Atomic Scale-to-Continuum Scale matching condition without fitting a macroscopic viscosity coefficient.

**First-Principles Equilibrium Molecular Dynamics with Green-Kubo Method**

For fluids near a specified equilibrium state (e.g., water as a baseline), the correctly interpreted Green-Kubo calculation serves as a rigorous baseline. By computing the microscopic stress from an independently specified electronic-structure model and sampling its equilibrium correlations, the linear-response reference shear viscosity $\eta_{0}$ is extracted via:

$\eta_{0} = \frac{V_{box}}{k_{B}T}\int_{0}^{\infty}\langle\delta P_{xy}(t)\delta P_{xy}(0)\rangle_{eq}\, dt$ (4.337)

where $V_{box}$ is the simulation volume and $P_{xy}$ is the volume-averaged microscopic shear stress. For a general compressible fluid, the bulk viscosity must be calculated separately when compressibility is important. This approach uses potentials trained on quantum energies and forces, so it requires no fitted macroscopic viscosity, though statistical convergence and microscopic model accuracy must be carefully reported. For UMT, this calculation should be performed at a specified physical thermodynamic state.

**Nonequilibrium Molecular Dynamics (NEMD): The Direct Route for Finite Shear**

For finite shear rates and transient responses, where linear-response theory may break down, Non-equilibrium Molecular Dynamics (NEMD) provides a direct route. In shear-driven NEMD, the deformation rate is imposed, and the stress is measured. In reverse NEMD, we impose a momentum flux and measure the resulting velocity gradient. The reference apparent viscosity is obtained from the corresponding stress-to-shear rate ratio:

$\eta_{app,0}(\dot{\gamma}) = \frac{\langle\tau_{micro,0,xy}\rangle}{\dot{\gamma}}$ (4.338)

[p. 94]
For a stationary, isothermal viscous channel with no additional evolving energy storage, the associated reference viscous entropy production is:

$\sigma_{atom,0}^{visc} = \frac{\langle\tau_{micro,0,xy}\rangle\dot{\gamma}}{T}$ (4.339)

Independently monitoring mechanical input and heat removal provides a strict energy-accounting check. Using a microscopic interaction model based on quantum calculations preserves the requirement that no experimental viscosity coefficient is supplied.

**Einstein-Helfand Calculations: An Alternative Equilibrium Estimator**

As an alternative equilibrium estimator using the same microscopic model, the Einstein-Helfand approach extracts viscosity from the long-time growth of an integrated-stress variance, rather than directly integrating a noisy correlation curve. Using the time-integrated volume-averaged shear stress, the equivalent equilibrium expression is:

$\eta_{0} = \frac{V_{box}}{2k_{B}T}\lim_{t \rightarrow \infty}\frac{1}{t}\left\langle \left\lbrack \int_{0}^{t}\delta P_{xy}(t')\, dt' \right\rbrack^{2} \right\rangle$ (4.340)

Proper treatment of periodic boundaries is essential when using particle-based Helfand moments.

**Atomistic Transition-Network Kinetics: An Explicitly Entropy-First Derivation**

To develop an explicitly entropy-first derivation for activated flows (e.g., in structured liquids), we calculate the forward and backward molecular transition rates rather than beginning with a preselected macroscopic entropy expression. For an isothermal, thermodynamically consistent transition-network model, let $j_{ab}$ and $j_{ba}$ denote forward and reverse transition flux densities (which include state occupancy and have units of transition events per unit volume per time). The corresponding reference entropy-production density is:

$\sigma_{network,0} = k_{B}\sum_{a < b}^{}(j_{ab} - j_{ba})ln\left( \frac{j_{ab}}{j_{ba}} \right) \geq 0$ (4.341)

For a complete viscosity calculation, the transition rates, occupancies, mechanical work biases, and deformation increments associated with each rearrangement must be specified independently. We then calculate the tensorial flow response and entropy production from the same events.

**Kinetic Theory and the Boltzmann Equation (For Compressible Gases)**

For a dilute gas described by the specified Boltzmann kinetic model, the collision operator determines the collisional entropy-production term. In the small-Knudsen-number, near-local-equilibrium regime, the first-order Chapman-Enskog expansion provides the viscous-stress and heat-flux closures. Crucially, by using quantum calculations of the interaction potential to supply the collision-integral parameters, the required transport properties can be derived *ab initio* with quantified uncertainties, fully bypassing macroscopic empirical curve fitting.

[p. 95]
This section applied the UMT within a mechanical Lagrange-d’Alembert formulation to rigorously derive the compressible fluid momentum equations. We have provided the necessary clarifications regarding the energy reference, entropy-generation-based dissipation and degradation evolution, and fluid constitutive restrictions. We established the exact macroscopic continuum balances and matching conditions required for constitutive closure.

## 4.7 Galilean-Invariant Derivation of the Finite Element Weak Form

## 4.7.1 Kinematics and the Conservative Lagrangian

Let $\Omega_{0}$ be the fixed material reference domain, with material coordinates $\mathbf{X}$ and time-independent reference density $\rho_{0}(\mathbf{X})$. The displacement and physical velocity are defined as:

$\mathbf{u} = \mathbf{u}(\mathbf{X},t),\quad\quad\mathbf{v} = \dot{\mathbf{u}} = \left. \ \frac{\partial\mathbf{u}}{\partial t} \right|_{\mathbf{X}}$ (4.342)

The infinitesimal strain and its material rate are given by

$\mathbf{\epsilon} = \frac{1}{2}\lbrack\nabla_{0}\mathbf{u} + (\nabla_{0}\mathbf{u})^{T}\rbrack,\quad\quad\dot{\mathbf{\epsilon}} = \frac{1}{2}\lbrack\nabla_{0}\mathbf{v} + (\nabla_{0}\mathbf{v})^{T}\rbrack$ (4.343)

For the pristine, small-strain linear-elastic response, the stored mechanical energy per reference volume $W_{0}$ and the pristine elastic stress $\mathbf{\sigma}_{0}$ are given by

$W_{0}(\mathbf{\epsilon}) = \frac{1}{2}\mathbf{\epsilon}:C_{0}:\mathbf{\epsilon},\quad\quad\mathbf{\sigma}_{0} = \frac{\partial W_{0}}{\partial\mathbf{\epsilon}} = C_{0}:\mathbf{\epsilon}$ (4.344)

Where $C_{0}$ is the pristine—or undegraded—elastic constitutive tensor.

To ensure Galilean invariance, we utilize the ordinary, pristine physical kinetic energy without a thermodynamic dissipation TSI term; kinetic energy is given by

$\mathcal{K =}\frac{1}{2}\rho_{0}\mathbf{v} \cdot \mathbf{v}$ (4.345)

Remember that according to the second law of UMT, the input impulse, not the momentum, degrades along the TSI axis. Degrading kinetic energy by TSI does not yield a Galilean-invariant formulation. Therefore, we introduce the dissipation in the kinetic energy as a separate term in the dissipative virtual work

The stored mechanical energy is given by,

$\mathcal{V = (}1 - \Phi_{k})W_{0}(\mathbf{\epsilon})$ (4.346)

The mechanical conservative Lagrangian density is therefore,

$\mathcal{L}_{cons} = \frac{1}{2}\rho_{0}|\dot{\mathbf{u}}|^{2} - (1 - \Phi_{k})W_{0}(\mathbf{\epsilon})$ (4.347)

For the fixed-thermodynamic-state index, mechanical derivatives are given by

$\frac{\partial\mathcal{L}_{cons}}{\partial{\dot{u}}_{i}} = \rho_{0}{\dot{u}}_{i},\quad\quad\frac{\partial\mathcal{L}_{cons}}{\partial u_{i,j}} = - (1 - \Phi_{k})\sigma_{0,ij}$ (4.348)

[p. 96]
## 4.7.2 Dissipative Virtual Work and the Lagrange-d’Alembert Principle

Irreversible mechanical work is represented separately from the conservative action. Let

$\mathbf{\sigma}_{v,0}(\dot{\mathbf{\epsilon}};\mathbf{\epsilon},T,A_{i})$ (4.349)

be a symmetric reference dissipative stress obtained from entropy generation mechanism-specific microscopic calculations, where $A_{i}$ are the internal state variables.

The physical dissipative stress, ($\mathbf{\sigma}_{v}$), is obtained by

$\mathbf{\sigma}_{v} = (1 - \Phi_{c})\mathbf{\sigma}_{v,0}$ (4.350)

For a virtual displacement $\mathbf{\eta} = \delta\mathbf{u}$, the dissipative internal virtual work is given by,

$\delta\mathcal{W}_{diss} = - \int_{\Omega_{0}}^{}{\lbrack(}1 - \Phi_{c})\mathbf{\sigma}_{v,0}\rbrack:\mathbf{\epsilon}(\mathbf{\eta})\, dV_{0}$ (4.351)

The external virtual work, given an applied reference volumetric body force $\mathbf{b}_{0}$ and prescribed physical surface traction $\bar{\mathbf{t}}$, is given by

$\delta\mathcal{W}_{ext} = \int_{\Omega_{0}}^{}\mathbf{b}_{0} \cdot \mathbf{\eta}\, dV_{0} + \int_{\Gamma_{t}}^{}\bar{\mathbf{t}} \cdot \mathbf{\eta}\, dA_{0}$ (4.352)

We apply the modified **Lagrange-d’Alembert principle**, which states that for a system of particles, the virtual work done by the difference between the applied forces and the inertial forces is zero for any admissible virtual displacement. The modified principle directly appends the virtual work done by non-conservative forces to the variation of the Lagrangian:

$\delta\int_{t_{1}}^{t_{2}}{\int_{\Omega_{0}}^{}\mathcal{L}_{cons}}\, dV_{0}\, dt + \int_{t_{1}}^{t_{2}}(\delta\mathcal{W}_{ext} + \delta\mathcal{W}_{diss})\, dt = 0$ (4.353)

Taking the mechanical action variation, integrating by parts in time

$\int\rho_{0}\dot{\mathbf{u}} \cdot \dot{\mathbf{\eta}}dt = - \int\rho_{0}\ddot{\mathbf{u}} \cdot \mathbf{\eta}dt$ (4.354)

and requiring $\mathbf{\eta} = \mathbf{0}$ at $t_{1},t_{2}$

yields the Galilean-invariant UMT solid mechanics **weak form**

$\begin{aligned}
\int_{\Omega_{0}}^{}\rho_{0}\mathbf{\eta} \cdot \ddot{\mathbf{u}}\, dV_{0} & + \int_{\Omega_{0}}^{}\mathbf{\epsilon}(\mathbf{\eta}):\left\lbrack (1 - \Phi_{k})\mathbf{\sigma}_{0} \right\rbrack\, dV_{0} + \int_{\Omega_{0}}^{}\mathbf{\epsilon}(\mathbf{\eta}):\left\lbrack (1 - \Phi_{c})\mathbf{\sigma}_{v,0} \right\rbrack\, dV_{0} \\
 & = \int_{\Omega_{0}}^{}\mathbf{\eta} \cdot \mathbf{b}_{0}\, dV_{0} + \int_{\Gamma_{t}}^{}\mathbf{\eta} \cdot \bar{\mathbf{t}}\, dA_{0}
\end{aligned}$ (4.355)

[p. 97]
## 4.7.3 The Corresponding Differential Equation

If we define the total stress in this small-strain reference description as

$\mathbf{\sigma}_{tot} = \left( 1 - \Phi_{k} \right)\ \mathbf{\sigma}_{0} + \left( 1 - \Phi_{c} \right)\ \mathbf{\sigma}_{v,0}$ (4.356)

Spatial integration by parts gives

$\rho_{0}\ddot{\mathbf{u}} = {Div}_{0}\mathbf{\sigma}_{tot} + \mathbf{b}_{0}$ (4.357)

The natural boundary condition is given by $\mathbf{\sigma}_{tot}\mathbf{n}_{0} = \bar{\mathbf{t}}\quad\text{on }\Gamma_{t}$. The traction now includes both elastic and dissipative stress**.** It is not generally just

$\left( 1 - \Phi_{k} \right)\mathbf{\sigma}_{0}\mathbf{n}_{0}$ (4.358)

In components, the corresponding differential equation for a general solid mechanics problem in UMT is given by

$\begin{aligned}
\rho_{0}{\ddot{u}}_{i} = & \left( 1 - \Phi_{k} \right)\,\partial_{j}\sigma_{0,ij} - \sigma_{0,ij}\partial_{j}\Phi_{k} \\
 & + \left( 1 - \Phi_{c} \right)\,\partial_{j}\sigma_{v,0,ij} - \sigma_{v,0,ij}\partial_{j}\Phi_{c} + b_{0,i}
\end{aligned}$ (4.359)

## 4.7.4 Finite Element Discretization

Using time-independent shape functions on the fixed reference mesh

$\mathbf{u} = \mathbf{Nd},\quad\quad\dot{\mathbf{u}} = \mathbf{N}\dot{\mathbf{d}},\quad\quad\ddot{\mathbf{u}} = \mathbf{N}\ddot{\mathbf{d}}$ (4.360)

In a work-conjugate strain–stress vector notation,

$\mathbf{e} = \mathbf{Bd},\quad\quad\dot{\mathbf{e}} = \mathbf{B}\dot{\mathbf{d}}$ (4.361)

- $\mathbf{u}$ is the displacement field.

- $\mathbf{B}$ is the strain-displacement matrix.

- $\mathbf{d}$ is the nodal displacement vector.

- $\mathbf{e}$ is the vector form of the infinitesimal strain tensor, $\mathbf{\varepsilon}$

The continuous weak form generates the spatial finite-element method matrix equations.

The **physical mass matrix** remains strictly invariant:

$\mathbf{M} = \int_{\Omega_{0}}^{}\rho_{0}\mathbf{N}^{T}\mathbf{N}\, dV_{0}$ (4.362)

The TSI naturally modifies the **elastic stiffness** matrix

$\mathbf{f}_{elastic}(\mathbf{d},\Phi_{k}) = \left\lbrack \int_{\Omega_{0}}^{}\mathbf{B}^{T}\left\lbrack \left( 1 - \Phi_{k} \right)\ \mathbf{C}_{0} \right\rbrack\mathbf{B\ }dV_{0} \right\rbrack\mathbf{d}\quad \Longrightarrow \quad\mathbf{f}_{elastic} = \mathbf{K}_{k}\mathbf{d}$ (4.363)

Where, $\mathbf{C}_{0}$ is the pristine constitutive material stiffness matrix at a point

**dissipative force vector is given by,**

$\mathbf{f}_{diss}(\dot{\mathbf{d}},\Phi_{c},A_{i}) = \int_{\Omega_{0}}^{}\mathbf{B}^{T}(1 - \Phi_{c})\mathbf{s}_{v,0}(\mathbf{B}\dot{\mathbf{d}};A_{i})\, dV_{0}$ (4.364)

[p. 98]
$\mathbf{s}_{v,0}$ is the vector representation of the reference dissipative stress tensor ($\sigma_{v,0}$). $\mathbf{s}_{v,0}$ represents the internal dissipative resistance (vibration damping) of the pristine material *before* applying the kinetic degradation multiplier $\left( 1 - \Phi_{c} \right)$. $A_{i}$ represents the internal state variables

Specifically:

- $\mathbf{\sigma}_{v,0}\left( \dot{\mathbf{\epsilon}};\mathbf{\epsilon},T,A_{i} \right)$ is the symmetric reference dissipative stress obtained from the atomic-scale constitutive calculations evaluated at the current internal state.

- 

- For the special case where the atomic-scale constitutive calculation establishes a **linear strain-rate response** ($\mathbf{\sigma}_{v,0} = \mathbb{H}_{0}:\dot{\mathbf{\epsilon}}$). This dissipative force exactly factorizes into a damping matrix. Its vector form becomes $\mathbf{s}_{v,0} = \mathbf{H}_{0}\mathbf{B}\dot{\mathbf{d}}$, which directly leads to the damping matrix $\mathbf{C}_{c}$.

$\mathbf{f}_{diss} = \mathbf{C}_{c}\dot{\mathbf{d}},\quad\quad\text{where}\quad\mathbf{C}_{c} = \int_{\Omega_{0}}^{}\mathbf{B}^{T}(1 - \Phi_{c})\mathbb{H}_{0}\mathbf{B}\, dV_{0}$ (4.365)

**$\mathbf{C}_{\mathbf{c}}$ comes from the specified atomic-scale entropy generation mechanisms and its TSI modification—not from an assumed Rayleigh damping relation such as C=αM+βK.**

**The external force vector is given by**

$\mathbf{f}_{ext} = \int_{\Omega_{0}}^{}\mathbf{N}^{T}\mathbf{b}_{0}\, dV_{0} + \int_{\Gamma_{t}}^{}\mathbf{N}^{T}\bar{\mathbf{t}}\, dA_{0}$ (4.366)

Assembling the terms yields the final UMT finite element method matrix equilibrium equation:

$\mathbf{M}\ddot{\mathbf{d}} + \mathbf{f}_{diss} + \mathbf{f}_{elastic} = \mathbf{f}_{ext}$ (4.367)

If the kinetic energy dissipative relation is linear, the matrix structure becomes explicit

$\mathbf{M}\ddot{\mathbf{d}} + \mathbf{C}_{c}\dot{\mathbf{d}} + \mathbf{K}_{k}\mathbf{d} = \mathbf{f}_{ext}$ (4.368)

This physically derived internal damping $\mathbf{C}_{c}$ directly replaces empirical Rayleigh damping coefficients without sacrificing Galilean invariance.

## 4.7.5 Thermodynamic Consistency and Galilean Invariance

The framework presented here guarantees Galilean invariance. Under a constant-velocity ($\mathbf{V}$) change of inertial observer yields

$\mathbf{x}^{*} = \mathbf{x} - \mathbf{V}t$ (4.369)

choosing the reference instant consistently,

$\mathbf{u}^{*} = \mathbf{u} - \mathbf{V}t,\quad\quad\mathbf{v}^{*} = \mathbf{v} - \mathbf{V},\quad\quad{\ddot{\mathbf{u}}}^{\,*} = \ddot{\mathbf{u}}$ (4.370)

Since velocity $\mathbf{V}$ is spatially uniform,

$\nabla_{0}\mathbf{u}^{*} = \nabla_{0}\mathbf{u},\quad\quad\nabla_{0}\mathbf{v}^{*} = \nabla_{0}\mathbf{v}$ (4.371)

the transformation yields, $\mathbf{\epsilon}^{*} = \mathbf{\epsilon},\quad\quad{\dot{\mathbf{\epsilon}}}^{\,*} = \dot{\mathbf{\epsilon}}$

For the same physical thermodynamic state, $\Phi_{k}^{*} = \Phi_{k},\quad\Phi_{c}^{*} = \Phi_{c},\quad T^{*} = T.$

[p. 99]
If the constitutive equations use these invariant quantities, $\mathbf{\sigma}_{0}^{*} = \mathbf{\sigma}_{0},\quad\quad\mathbf{\sigma}_{v,0}^{*} = \mathbf{\sigma}_{v,0}.$

Thus, every term in

$\rho_{0}\ddot{\mathbf{u}} = {Div}_{0}\left( \left( 1 - \Phi_{k} \right)\mathbf{\sigma}_{0} + \left( 1 - \Phi_{c} \right)\mathbf{\sigma}_{v,0} \right) + \mathbf{b}_{0}$ (4.372)

transforms consistently during a Galilean boost. The action gives the same result. Its boost difference is

$\mathcal{L}_{cons}^{*} - \mathcal{L}_{cons} = - \rho_{0}\mathbf{V} \cdot \dot{\mathbf{u}} + \frac{1}{2}\rho_{0}|\mathbf{V}|^{2}$ (4.373)

which is

$\frac{\partial}{\partial t}\left\lbrack - \rho_{0}\mathbf{V} \cdot \mathbf{u} + \frac{1}{2}\rho_{0}|\mathbf{V}|^{2}t \right\rbrack$ (4.374)

This is a boundary term in time. It does not change the mechanical Euler–Lagrange equation.

## 4.7.6 The finite Element Test

Let $\mathbf{r}_{\mathbf{V}}$ assign the same velocity $\mathbf{V}$ to every node. For shape functions that reproduce constant translations, $\mathbf{N}\mathbf{r}_{\mathbf{V}} = \mathbf{V},\quad\quad\mathbf{B}\mathbf{r}_{\mathbf{V}} = \mathbf{0}$

Under the discrete Galilean boost, $\mathbf{d}^{*} = \mathbf{d} - t\mathbf{r}_{\mathbf{V}},\quad\quad{\dot{\mathbf{d}}}^{\,*} = \dot{\mathbf{d}} - \mathbf{r}_{\mathbf{V}},$

the strains and strain rates are unchanged. Because the internal forces $f_{elastic},\ and\ f_{diss}$ depend exclusively on strain and strain rate, a uniform rigid body translation $\mathbf{(r}_{\mathbf{V}})$ yields zero internal resistance; hence, the internal force vectors are unchanged. In the linear case,

``` math
\mathbf{K}_{k}\mathbf{r}_{\mathbf{V}} = \mathbf{0},\quad\quad\mathbf{C}_{c}\mathbf{r}_{\mathbf{V}} = \mathbf{0}
```

This is an especially useful implementation check: **internal material damping must not resist uniform rigid translation.**

Prescribed displacement histories, external fields, and environmental velocities must also be transformed. A boundary fixed in one observer’s coordinates is generally moving in the Galilean-boosted coordinates.

[p. 100]
## 4.7.7 Mechanical Energy Loss and Entropy Generation

For the mechanical model above, define total mechanical energy as follows,

$E_{mech} = \int_{\Omega_{0}}^{}\left\lbrack \frac{1}{2}\rho_{0}|\mathbf{v}|^{2} + \left( 1 - \Phi_{k} \right)\ W_{0}(\mathbf{\epsilon}) \right\rbrack dV_{0}$ (4.375)

With time-independent pristine elastic properties and stationary prescribed-displacement boundaries, testing the weak form with $\mathbf{v}$ gives

$\frac{dE_{mech}}{dt} = \mathcal{P}_{ext} - \int_{\Omega_{0}}^{}\left\lbrack \mathbf{\sigma}_{v}:\dot{\mathbf{\epsilon}} + W_{0}{\dot{\Phi}}_{k} \right\rbrack dV_{0}$ (4.376)

Thus, the modeled mechanical-energy loss is accounted for by the dissipative stress power and the energy-release contribution. To include thermal bookkeeping, we must include

$\begin{aligned}
U_{0}(\mathbf{\epsilon},s,\Phi_{k}) & = U_{th,0}(s) + \left( 1 - \Phi_{k} \right)\ W_{0}(\mathbf{\epsilon}), \\
\rho_{0}T & = \frac{\partial U_{th,0}}{\partial s}
\end{aligned}$ (4.377)

Where $U_{0}(\mathbf{\epsilon},s,\Phi_{k})$ is the total internal energy per unit reference volume, $U_{th,0}(s)$ is the thermal part of the internal energy per unit reference volume. More general thermoelastic energy must be used consistently, always.

Applying the local first law of thermodynamics gives

$\rho_{0}T\dot{s} = \mathbf{\sigma}_{v}:\dot{\mathbf{\epsilon}} + W_{0}{\dot{\Phi}}_{k} - {Div}_{0}\mathbf{Q}_{0} + \rho_{0}r_{0}$ (4.378)

Here $\mathbf{Q}_{0}$ is the reference heat flux and $r_{0}$ is heat supply per unit mass. The reference-volume entropy-production density is then

$\Sigma_{0} = \frac{\mathbf{\sigma}_{v}:\dot{\mathbf{\epsilon}}}{T} + \frac{W_{0}{\dot{\Phi}}_{k}}{T} - \frac{\mathbf{Q}_{0} \cdot \nabla_{0}T}{T^{2}} \geq 0$ (4.379)

For positive temperature, nonnegative microscopic dissipation, $W_{0}{\dot{\Phi}}_{k} \geq 0$, and an admissible heat-flux law, $\Sigma_{0} \geq 0$.

## 4.7.8 Multi-Scale Matching and TSI Evolution

Coupled with the atomic-scale-to continuum-scale matching condition ($\mathbf{\sigma}_{v}:\dot{\mathbf{\epsilon}} = T\Sigma_{c}$), the framework natively ensures the system obeys the Clausius-Duhem inequality, providing a strictly consistent foundation for computational implementation.

For the dissipative channel, require

$\mathbf{\sigma}_{v,0}:\dot{\mathbf{\epsilon}} = T\Sigma_{micro,0}^{ref}$ (4.380)

so that

$\Sigma_{c} = {(1 - \Phi}_{c})\ \Sigma_{micro,0}^{ref}$ (4.381)

It does not determine the full microscopic stress tensor from a single scalar value; that tensor must come from a compatible microscopic calculation using the thermodynamic fundamental equation

Using the accumulated-generated-entropy mapping ,

$\Phi_{c} = 1 - exp\left( - \alpha s_{gen,c} \right),\quad\quad\alpha = \frac{m_{s}}{R},$ ${\dot{s}}_{gen,c} = \frac{\Sigma_{c}}{\rho_{0}},$ (4.382)

Gives

${\dot{\Phi}}_{c} = \frac{\alpha}{\rho_{0}}(1 - \Phi_{c})^{2}\Sigma_{micro,0}^{ref}$ (4.383)

[p. 101]
The square arises from the evolution chain rule and the physical-production weighting; it does not square the constitutive stress multiplier. Initial history and the entropy generation source driving $\Phi_{k}$ must be supplied consistently. 

Because entropy production depends on strain rates and thermodynamic state, this evolution is also invariant under a uniform Galilean boost.

**Example: A two-node element demonstrates the result**

For a uniform one-dimensional bar element of length $L$, area $A$, density $\rho_{0}$, pristine modulus $E_{0}$, and microscopically determined linear rate coefficient $h_{0}$,

$\sigma_{v,0} = h_{0}\dot{\epsilon}$ (4.380)

$h_{0}$ **is the undegraded reference axial dissipative constitutive stiffness**: it relates the axial strain rate to the reference dissipative stress. It is a scalar coefficient for the one-dimensional example’s assumed **linear strain-rate response**.

Here, $\sigma_{v,0}$ is the reference dissipative stress, and $\dot{\epsilon}$ is the axial strain rate. The subscript 0 identifies the **undegraded reference response**, before applying the TSI multiplier.

Assuming uniform TSI values within the element,

$\mathbf{M}_{e} = \frac{\rho_{0}AL}{6}\begin{bmatrix}
2 & 1 \\
1 & 2
\end{bmatrix}$ (4.381)

$\mathbf{K}_{k,e} = \frac{{(1 - \Phi_{k})E}_{0}A}{L}\begin{bmatrix}
1 & - 1 \\
 - 1 & 1
\end{bmatrix}$ (4.382)

$\mathbf{C}_{c,e} = \frac{{\left( 1 - \Phi_{c} \right)h}_{0}A}{L}\begin{bmatrix}
1 & - 1 \\
 - 1 & 1
\end{bmatrix}$ (4.383)

The element equilibrium equation is

$\mathbf{M}_{e}{\ddot{\mathbf{d}}}_{e} + \mathbf{C}_{c,e}{\dot{\mathbf{d}}}_{e} + \mathbf{K}_{k,e}\mathbf{d}_{e} = \mathbf{f}_{e}$ (4.384)

Its dissipated power is

${\dot{\mathbf{d}}}_{e}^{T}\mathbf{C}_{c,e}{\dot{\mathbf{d}}}_{e} = \frac{(1 - \Phi_{c})h_{0}A}{L}({\dot{d}}_{2} - {\dot{d}}_{1})^{2}$ (4.385)

[p. 102]
It depends on the **difference in nodal velocities**, not on their common translational velocity. Adding the same constant velocity to both nodes leaves this power and the internal damping force unchanged.

This provides a direct element-level check of both nonnegative dissipation and Galilean invariance. This entire formulation is Galilean invariant for the stated small-strain constitutive class, with consistently transformed boundary conditions and external interactions.

## 4.8 References

1.  Malvern, L.M. Introduction to the Mechanics of a Continuous Medium, Prentice-Hall, Inc., Englewood Cliffs, NJ, 1969

2.  C. Basaran, Introduction to Unified Mechanics Theory with Applications, Springer, 2023, second edition.

3.  G. K. Batchelor, An Introduction to Fluid Dynamics, Cambridge University Press, 2000

4.  Hill, R. (1963), "Elastic properties of reinforced solids: some theoretical principles." (PDF), Journal of the Mechanics and Physics of Solids, 11 (5): 357–372

5.  "The Mathematical Principles of Natural Philosophy", Encyclopædia Britannica, London Among versions of the Principia online: volume 1 of the 1729 English translation is available as an online scan; limited parts of the 1729 translation (misidentified as based on the 1687 edition) have also been transcribed online. Newton, Isaac. "Philosophiæ Naturalis Principia Mathematica (Newton's personally annotated 1st edition)".\[In Latin\] Isaac Newton's Philosophiae Naturalis Principia Mathematica: the Third edition (1726) with variant readings, assembled and ed. by Alexandre Koyré and I Bernard Cohen with the assistance of Anne Whitman (Cambridge, MA, 1972, Harvard UP)

6.  Leonhard Euler , Mechanica sive motus scientia analytice exposita; 1736

7.  Truesdell, C. and R. A. Toupin, “The Classical Field Theories,” in Encyclopedia of Physics, v. III/1, ed. S. Flugge. Berlin: Springer-Verlag, 1960.

8.  Truesdell, C., ed. Continuum Mechanics, New York, Gordon, and Breach, v. I, (1966), v. II, III, IV (1965)

9.  Truesdell, C. and W. Noll, “The Non-linear Field Theories of Mechanics,”, in Encyclopedia of Physics, v. III/3. ed. S. Flugge. Berlin: Springer-Verlag, 1965.

10. G. A Maugin Continuum Mechanics Through the Twentieth Century: A Concise Historical Perspective Springer, 2016.

11. Jaynes, E. T. Information Theory and Statistical Mechanics, , Phys. Rev. 106, 620 – 15 May 1957

12. Ángel Rivas, Miguel A. Martin-Delgado. Topological Heat Transport and Symmetry-Protected Boson Currents. Scientific Reports, 2017; 7 (1) DOI: 10.1038/s41598-017-06722-x

13. Martin Ostoja-Starzewski, Second law violations, continuum mechanics, and permeability, Continuum Mechanics and Thermodynamics, March 2016, Volume 28, Issue 1–2, pp 489–501 \|

14. Klamecki, B. E. A thermodynamic model of friction, Wear, 63, (1980), 113-120.

15. Klamecki, B. E. Wear – an entropy production model, Wear, 58, (1980), 325-330.

16. Klamecki, B. E., An entropy-based model of plastic deformation energy dissipation in sliding, Wear, 96, (1984), 319-329.

17. Glansdorff and Prigogone \[1971\] Thermodynamic Theory of Structure, Stability and Fluctuations, Wiley, New York, 1971.

[p. 103]
18. Whaley, P.W., A thermodynamic approach to metal fatigue,, In Proc. ASME Int. Conf. Advances in Life Prediction Methods, Albany NY pp. 18-21. (1983)

19. Basaran, C., and Yan. C.Y."A Thermodynamic Framework for Damage Mechanics of Solder Joints,” Trans. of ASME, Journal of Electronic Packaging, Vol. 120, 379-384, 1998

20. Naderi, M., Amiri, M., Khonsari, M. M. on the thermodynamic entropy of fatigue fracture, Proc. Royal Society A 2010,466, 423-438

21. M Naderi, MM Khonsari, An experimental approach to low-cycle fatigue damage based on thermodynamic entropy, International journal of solids and structures, 2010, 47 (6), 875-880

22. M Amiri, MM Khonsari, On the role of entropy generation in processes involving fatigue, Entropy 14 (1), 24-31, 2012

23. J.Y.Jang, M.M.Khonsari, On the evaluation of fracture fatigue entropy, Theoretical and Applied Fracture Mechanics, Volume 96, August 2018, Pages 351-361

24. Liakat, M., Khonsari, M.M. Entropic characterization of metal fatigue with stress concentration, Int. J. of Fatigue, 70, (2015), 223-234

25. Sosnovskiy, L.A. and Sherbakov, S.S, Mechanothermodynamics, Springer 2015.

26. Sosnovskiy, L.A. and Sherbakov, S.S. Mechanothermodynamic Entropy and Analysis of Damage State of Complex Systems, Entropy 2016, 18(7), 268

27. Leonid A. Sosnovskiy and Sergei S. Sherbakov, A Model of Mechanothermodynamic Entropy in Tribology, Entropy, 2017, 19, 115

28. Sosnovskiy, L.A. Statistical Mechanics of Fatigue Damage; Nauka i Tekhnika: Minsk, Belarus, 1987; p. 288. (In Russian)

29. Sosnovskiy, L.A. L-risk (Mechanothermodynamics of Irreversible Damages); BelSUT Press: Gomel, Belarus, 2004;p. 317. (In Russian)

30. Sosnovskiy, L.A. Tribo-Fatigue: The Dialectics of Life, 2nd ed.; BelSUT Press: Gomel, Belarus, 1999; p. 116. (In Russian)

31. Sosnovskiy, L.A. Life Field and Golden Proportions. Nauka i Innovatsii 2009, 79, 26–33. (In Russian)

32. Sosnovskiy, L.A.; Sherbakov, S.S. Mechanothermodynamical System and Its Behavior. Contin. Mech. Thermodyn.2012, 24, 239–256.

33. Sosnovskiy, L.A. Mechanics of Wear-Fatigue Damage; BelSUT Press: Gomel, Belarus, 2007; p. 434.

34. Sosnovskiy, L.A. Tribo-Fatigue: Wear-Fatigue Damage and Its Prediction (Foundations of Engineering Mechanics); Springer: Berlin/Heidelberg, Germany, 2005; p. 424.

35. Sherbakov, S.S.; Sosnovskiy, L.A. Mechanics of Tribo-Fatigue Systems; BSU: Minsk, Belarus, 2010; p. 407.

36. Prigogine, I.; Defay, R. (1954). Chemical Thermodynamics. London: Longmans Green and Co.

37. Prigogine, I. (1955). Introduction to Thermodynamics of Irreversible Processes. Springfield, Illinois: Charles C. Thomas Publisher.

38. Prigogine, Ilya (1957). The Molecular Theory of Solutions. Amsterdam: North-Holland Publishing Company.

39. Prigogine, Ilya (1961). Introduction to Thermodynamics of Irreversible Processes (Second ed.). New York: Interscience. OCLC 219682909.

40. Prigogine, I. Introduction to Thermodynamics of Irreversible Processes; Wiley-Interscience: New York, NY, USA, 1968.

41. Glansdorff, P.; Prigogine, I. (1971). Thermodynamics Theory of Structure, Stability, and Fluctuations. London: Wiley-Interscience.

[p. 104]
42. Prigogine, Ilya; Herman, R. (1971). Kinetic Theory of Vehicular Traffic. New York: American Elsevier. ISBN 0-444-00082-8.

43. Prigogine, Ilya; Nicolis, G. (1977). Self-Organization in Non-Equilibrium Systems. Wiley. ISBN 0-471-02401-5.

44. Turing, A. M. (1952). "The Chemical Basis of Morphogenesis" (PDF). Philosophical Transactions of the Royal Society of London B. 237 (641): 37–72. Bibcode:1952RSPTB.237...37T. doi:10.1098/rstb.1952.0012. JSTOR 92463.

45. Getling, A. V. (1998). Rayleigh–Bénard Convection: Structures and Dynamics. World Scientific. ISBN 978-981-02-2657-2.

46. Koschmieder, E. L. (1993). Bénard Cells and Taylor Vortices. Cambridge. ISBN 0521-40204-2.

47. Beven, K. (2006). A manifesto for the equifinality thesis. Journal of hydrology, 320(1), 18-36.

48. Anahita Imanian and Mohammad Modarres,\[2015\] A Thermodynamic Entropy Approach to Reliability Assessment with Applications to Corrosion Fatigue, Entropy 2015, 17(10), 6995-7020

49. Anahita Imanian and Mohammad Modarres,\[2018\] “A Thermodynamic Entropy-Based Damage

50. Assessment with Applications to Prognosis and Health Management” Structural Health Monitoring, 2018, Vol. 17(2) 240–254

51. Haddad, W.M.; Chellaboina, V.; Nersesov, S.G. Thermodynamics: A Dynamical Systems Approach; Princeton University Press: Princeton, NJ, USA, 2005.

52. Haddad, W. M. Thermodynamics: The Unique Universal Science, Entropy 2017, 19, 621;

53. Haddad, W.M. A Dynamical Systems Theory of Thermodynamics; Princeton University Press: Princeton, NJ, USA, 2019.

54. Onsager, L. Reciprocal relations in irreversible processes, I. Phys. Rev. 1931, 37, 405–426.

55. Onsager, L. Reciprocal relations in irreversible processes, II. Phys. Rev. 1932, 38, 2265–2279.

56. De Groot, S.R.; Mazur, P. Nonequilibrium Thermodynamics; North-Holland: Amsterdam, The Netherlands, 1962.

57. Zemansky, M.W. Heat, and Thermodynamics; McGraw-Hill: New York, NY, USA, 1968.

58. Lavenda, B. Thermodynamics of Irreversible Processes; Macmillan: London, UK, 1978; reprinted by Dover: New York, NY, USA, 1993

59. Angel Cuadras\*, Ramon Romero, Victoria J. Ovejas, Entropy characterization of overstressed capacitors for lifetime prediction, Journal of Power Sources 336 (2016) 272-278

60. Angel Cuadras, Jianqiang Yao, and Marcos Quilez, “ Determination of LEDs degradation with entropy generation rate” J. Appl. Phys. 122, 145702 (2017);

61. Angel Cuadras , Javier Crisóstomo, Victoria J. Ovejas, Marcos Quilez “Irreversible entropy model for damage diagnosis in resistors” J. Appl. Phys. 118, 165103 (2015)

62. Jundong Wang, and Yao Yao, “An Entropy Based Low-Cycle Fatigue Life Prediction Model for Solder Materials”, Entropy 2017, 19, 503

63. Qiang Guo, Fahmi Za¬õri, Xinglin Guo, “An intrinsic dissipation model for high-cycle fatigue life prediction” International Journal of Mechanical Sciences, Volume 140, May 2018, Pages 163-171

64. Tianchen Wang, Sandeep Kumar Samal, Sung Kyu Lim, and Yiyu Shi, “ Entropy Production Based Full-Chip Fatigue Analysis: From Theory to Mobile Applications”, IEEE transactions on Computer-Aided Design of Integrated Circuits and Systems, Volume: 38, Issue: 1, Jan. 2019

[p. 105]
65. Mu-Hang Zhang, Xiao-Hong Shen, Lei He, and Ke-Shi Zhang, “Application of Differential Entropy in Characterizing the Deformation Inhomogeneity and Life Prediction of Low-Cycle Fatigue of Metals” Materials 2018, 11, 1917

66. Jude A. Osara and Michael D. Bryant, “ A Thermodynamic Model for Lithium-Ion Battery Degradation: Application of the Degradation-Entropy Generation Theorem” Inventions 2019, 4, 0023

67. E Suhir, “Failure Oriented Accelerated Testing (FOAT) Boltzmann Arrnhenius Zhurkov Equation (BAZ) and their Application in Aerospace Microelectronics and Photonics reliability Engineering”, Int. J. of Aeronautical Science and Aerospace Research 2019, 6 (3), 185-191.

68. Chun-Ching Hsiao and Bo-Hao Liang,” The Generated Entropy Monitored by Pyroelectric Sensors”, Sensors 2018, 18, 3320

69. Bazant, Z.P. “Thermodynamics of Interacting Continua with Surfaces and Creep Analysis of Concrete Structures”, Nuclear Engineering Structures and Design 20, (1972) 477-505

70. Valanis \[1971\], International Journal of Non-Linear MechanicsmVolume 6, Issue 3 June 1971, Pages 337-360,

71. Colin Young and Ganesh Subbarayan, “Maximum Entropy Models for Fatigue Damage Aluminum 2024-T351”, Entropy 2019, 21, xx.

72. Jude A. Osara and Michael D. Bryant, “Thermodynamics of Fatigue: Degradation-Entropy Generation Methodology for System and Process Characterization and Failure Analysis”, Entropy 2019, 21(7), 685.

73. Rivli, R.S., Some comments on the endochronic theory of plasticity, International Journal of Solids and Structures, Volume 17, Issue 2, 1981, Pages 231-248

74. Kestin, J., and Rice, J.R., A Critical Review of Thermodynamics (edited by Stuart, E. B. et al), 1970, p. 275 Mono Book Corp., Baltimore

75. Rice, J.R., “Inelastic Constitutive Relations for Solids: An Internal-Variable Theory and Its Application to Metal Plasticity’, J.Mech. Phy. Solids. 1971, Vol 19, pp.433 to 455

76. Rice, J.R., Thermodynamics of the Quasi-Static Growth of Griffith Cracks, J. Mech. Phy. Solids Vol. 26, pp. 61-78, 1977,

77. Kijalbaev, D., and 77. Chudnovsky, A.,” On Fracture of deformable Solids,”, App. Mech. Teor., Phys., N3, 105, 1970.

78. Chudnovsky, A.,” Fracture of Solids,” in the book Scientific Papers on Elasticity and Plasticity, N9, pp. 3-43, Leningrad 1973, (Russian)

79. Chudnovsky, A., Statistics and thermodynamics of Fracture,” Int. Journal of Engineering Science, vol. 22, No. 8-10, pp. 989-997, 1984.

80. Rivas, A., Martin-Delgado, M A “Topological heat transport and symmetry-protected boson currents” Scientific reports, 2017, Volume 7, Issue 1, Pages 6350

81. Ostoja-Starzewski, M.. and Raghavan, B. V., “Continuum mechanics versus violations of the second law of thermodynamics”, Journal of Thermal Stresses, 2016, Vol. 39, 6, 734-749

82. Basaran, C. and Nie, S. ”An Irreversible Thermodynamic Theory for Damage Mechanics of Solids,” International Journal of Damage Mechanics, vol. 13, No 3, pp 205-224, July 2004,

83. S. R. de Groot and P. Mazur., Non-Equilibrium Thermodynamics, North-Holland, Amsterdam; Wiley, New York, 1962

[p. 106]
84. Braun, S.; Ronzheimer, J.P.; Schreiber, M.; Hodgman, S.S.; Rom, T.; Bloch, I.; Schneider, U. Negative Absolute Temperature for Motional Degrees of Freedom. Science , , 52-55.

85. Dunkel, J.; Hilbert, S. Consistent thermostatistics forbids negative absolute temperatures. Nat. Phys., 67-72.

86. Frenkel, D.;Warren, P.B. Gibbs, Boltzmann, and negative temperatures. , arXiv:1403.4299v1.

87. Vilar, J.M.G.; Rubi, J.M. Communication: System-size scaling of Boltzmann and alternate Gibbs entropies. J. Chem. Phys., 20101.

88. Boltzmann, L. Ableitung des Stefanschen Gesetzes, betreffend die Abhängigkeit der Wärmestrahlung von der Temperatur aus der elektromagnetischen Lichttheorie. Wiedemann’s Annalen , , 291-294.

89. Planck, M. Section 134: Entropie und Warscheinlichkeit. In Vorlesungen uber die theorie der wurmestrahlung; J.A. Barth: Leipzig, Germany, 1906.

90. Van Kampen, N.G. The Gibbs Paradox. In Essays in Theoretical Physics in Honour of Dirk ter Haar; Parry, W.E., Ed.; Pergamon: Oxford, UK, 1984; pp. 303-312.

91. Münster, A. 1912. Statistical Thermodynamics; Springer: Berlin, Germany, 1969.

92. Ehrenfest, P.; Trkal, V. Deduction of the dissociation-equilibrium from the theory of quanta and a calculation of the chemical constant based on this. Ann. Phys., 609-628.

93. Jaynes, E. The Gibbs Paradox. In Maximum Entropy and Bayesian Methods; Smith, C., Erickson, G., Neudorfer, P., Eds.; Kluwer Academic Publishers: Dordrecht, The Netherlands, 1992; pp. 1-22.

94. Swendsen, R.H. Statistical mechanics of colloids and Boltzmann’s definition of the entropy. Am. J. Phys., 187-190.

95. Pauli, W. Statistical Mechanics; MIT Press: Cambridge, MA, USA, 1973.

96. Gallavotti, G. Statistical Mechanics: A Short Treatise; Springer: Berlin, Germany, 1999.

97. Gibbs, J.W. Elementary Principles in Statistical Mechanics; Dover Publications: New York, NY, USA and London, UK, 1902.

98. Lebowitz, J. Boltzmann’s entropy and time’s arrow. Phys. Today, pp. 32-38.

99. Cercignani, C. Ludwig Boltzmann: The Man Who Trusted Atoms; Oxford Univ. Press: Oxford, UK, 1998. © 2015 by the authors; licensee MDPI, Basel, Switzerland. This article is an open-access article distributed under the terms and conditions of the Creative Commons Attribution license (<http://creativecommons.org/licenses/by/4.0/>).

100. Basaran, C. and Chandaroy, R.,” Thermomechanical Analysis of Solder Joints Under Thermal and Vibrational Loading,” Tran. ASME Journal of Electronic Packaging, Vol. 124, No 1, pp. 60-67, March 2002.

101. C Basaran, R Chandaroy, Finite element simulation of the temperature cycling tests, IEEE Transactions on Components, Packaging, and Manufacturing Technology Part A, vol. 20, No 4, pp., 530-536, 199.

102. Basaran, C. and Tang, H.,” Implementation of a Thermodynamic Framework for Damage Mechanics of Solder Interconnects in Microelectronic Packaging,” International Journal of Damage Mechanics, Vol. 11, No. 1, pp. 87-108, January 2002.

103. Tang, H. and Basaran, C.”A Damage Mechanics Based Fatigue Life Prediction Model,” Trans. Of ASME, Journal of Electronic Packaging, Vol. 125, No 1, pp. 120-125, March 2003.

104. Basaran, C., Lin, M. and Ye. H. “A Thermodynamic Model for Electrical Current Induced Damage”, Int. Journal of Solids and Structures Vol. 40, No 26 pp. 7315-7327, November 2003

[p. 107]
105. Basaran, C. and Nie, S.” An Irreversible Thermodynamic Theory for Damage Mechanics of Solids,” International Journal of Damage Mechanics, vol. 13, No 3, pp 205-224, July 2004,

106. Gomez, J. and Basaran, C.”A Thermodynamics Based Damage Mechanics Constitutive Model for Low Cycle Fatigue Analysis of Microelectronics Solder Joints Incorporating Size Effect,” International Journal of Solids and Structures, Vol. 42, issue 13, pp. 3744-3772, (2005).

107. Lin, M., and Basaran, C. ”Electromigration Induced Stress Analysis Using Fully Coupled Mechanical-Diffusion Equations With Nonlinear Material Properties,” Computational Materials Science, Vol. 34/1 pp. 82-98, May 2005,

108. Basaran, C., Zhao, Y., Tang, H. and Gomez, J..”A Damage Mechanics Based Unified Constitutive Model for Solder Alloys,” Trans of ASME, Journal of Electronic Packaging, Vol. 127, issue 3, pp. 208-214, September 2005.

109. Gomez, J. and Basaran, C., ”Damage Mechanics Constitutive Model for Pb/Sn Solder Joints Incorporating Nonlinear Kinematic Hardening and Rate Dependent Effects Using a Return Mapping Integration Algorithm,” Mechanics of Materials, 38 (2006), 585-598.

110. Gomez, J, Lin, M. and Basaran, C. “Damage Mechanics Modeling of Concurrent Thermal And Vibration Loading On Electronics Packaging” Multidiscipline Modeling in Materials and Structures, Vol.2, No.3, pp. 309-326, July 2006.

111. Basaran, C. and Nie, S.“A Thermodynamics Based Damage Mechanics Model for Particulate Composites,” International Journal of Solids and Structures, 44, (2007) 1099-1114.

112. Basaran, C. and Lin, M.,” Damage Mechanics of Electromigration in Microelectronics Copper Interconnects,” International Journal of Materials and Structural Integrity, vol. 1, Nos1/2/3, 16-39, 2007,

113. Basaran, C. and Lin, M. “Electromigration Induced Strain Field Simulations for Nanoelectronics Lead-Free Solder Joints”, Int. J. of Solids and Structures, 44, (2007), 4909-4924.

114. Basaran, C. and Lin, M.,” Damage Mechanics of Electromigration Induced Failure,” Mechanics of Materials, 40 (2008) 66-79,

115. Basaran, C., Li, S., Abdulhamid, M.,” Thermomigration Induced Degradation in Solder Alloys,”, Journal of Applied Physics, 103, 123520 (2008),

116. Basaran, C., Nie, S. and Hutchins, C., Time-Dependent Behavior of a Particle Filled Composite PMMA/ATH at Elevated Temperatures” Journal of Composite Materials, Vol. 42, No. 19, pp. 2003-2025, 2008,

117. Li, S., Abdulhamid, M. and Basaran, C. “Simulating Damage Mechanics of Electromigration and Thermomigration,” Simulation: Transactions of the Society for Modeling and Simulation International Vol. 84, Number 8/9, pp. 391-401, August/September 2008,

118. Li, S. and Basaran, C. “A Computational Damage Mechanics Model for Thermomigration,” Mechanics of Materials, vol. 41, issue 3, pp. 271-278, March 2009

119. Gunel, E.M., and Basaran, C. “Stress Whitening Quantification in Thermoformed of Mineral Filled Acrylics”, ASME Journal of Engineering Materials and Technology, July 2010, Vol. 132, 031002-11

120. Gunel, E.M., and Basaran, C. “Damage Characterization in Non-Isothermal Stretching of Acrylics: Part I Theory” Mechanics of Materials, Volume 43, Issue 12, December 2011, Pages 979–991

121. Gunel, E.M., and Basaran, C. “Damage Characterization in Non-Isothermal Stretching of Acrylics: Part II Experimental Validation, Mechanics of Materials, Volume 43, Issue 12, December 2011, Pages 992–1012

122. Basaran, C., Li, S., Abdulhamid, M.,” Thermomigration Induced Degradation in Solder Alloys,”, Journal of Applied Physics, 103, 123520 (2008),

[p. 108]
123. Yao, W. and Basaran, C., ”Electromigration Damage Mechanics of Lead-Free Solder Joints Under Pulsed DC Loading: A Computational Model” Computational Material Science, 71, (2013) 76-88

124. Yao, W. and Basaran, C. ”Electrical Pulse Induced Impedance and Material Degradation in IC Chip Packaging,” Electronic Materials Letters, Vol. 9, No. 5, (2013), pp. 565-568

125. Yao, W. and Basaran, C. “Computational Damage Mechanics of Electromigration and Thermomigration” J. of Applied Physics, 114, 103708, (2013),

126. Therence Temfack, Cemal Basaran, “Experimental Verification of a Thermodynamic Fatigue Life Prediction Model” Materials Science and Technology, Volume 31, Issue 13, 2015

127. W Yao, C Basaran, “Electromigration analysis of solder joints under ac load: A mean time to failure model” Journal of Applied Physics 111 (6), 063703

128. Denis J. Evans, E.G.D. Cohen & G.P. Morriss (1993). "Probability of second law violations in shearing steady states". Physical Review Letters. 71 (15): 2401–2404.

129. Chalmers, Matthew. "Second law of thermodynamics "broken". New Scientist. Retrieved 2016-02-09.

130. Searles, D. J.; Evans, D. J. (2004-01-01). "Fluctuations Relations for Nonequilibrium Systems". Australian Journal of Chemistry. 57 (12): 1119–1123. doi:10.1071/ch04115.

131. N. Bin Jamal M, A. Kumar,C. L. Rao and C. Basaran “Low Cycle Fatigue Life Prediction Using Unified Mechanics Theory in Ti-6Al-4V Alloys” Entropy 2020, 22(1), 24;

132. R. Idris, S. Abdullah, P. Thamburaja and Mohd Z. Omar, ”Prediction of Fatigue Crack Growth Rate Based on Entropy Generation”, Entropy 2020, 22(1), 9;

133. L. A. Sosnovskiy and S. S. Sherbakov, “On the Development of Mechanothermodynamics as a New Branch of Physics”, Entropy 2019, 21(12), 1188;

134. Jundong Wang and Yao Yao, “An Entropy-Based Failure Prediction Model for the Creep and Fatigue of Metallic Materials,” Entropy 2019, 21(11), 1104;

135. C. Young and G. Subbarayan “Maximum Entropy Models for Fatigue Damage in Metals with Application to Low-Cycle Fatigue of Aluminum 2024-T351” Entropy 2019, 21(10), 967

136. Huisung Yun and Mohammad Modarres, “Measures of Entropy to Characterize Fatigue Damage in Metallic Materials”, Entropy 2019, 21(8), 804;

137. J. A. Osara and M. D. Bryant,” Thermodynamics of Fatigue: Degradation-Entropy Generation Methodology for System and Process Characterization and Failure Analysis”, Entropy 2019, 21(7), 685;

138. Bin Jamal M, N.; Lee, H.W.; Lakshmana Rao, C.; Basaran, C. Dynamic Equilibrium Equations in Unified Mechanics Theory, Applied Mechanics, 2021, 2, 63-80.

139. Feeny, B.; Liang, J. A decrement method for the simultaneous estimation of coulomb and viscous friction. J. Sound Vib. 1996, 195, 149–154

140. Liang, J.-W. Identifying Coulomb and viscous damping from free-vibration acceleration decrements. J. Sound Vibrations. 2005, 282, 1208–1220.

[p. 109]
141. Gibbs, J. W. Elementary Principals in Statistical Mechanics, Dover Publications, New York, NY 1902

142. Bin Jamal, N., Kumar, A., Rao, L., Basaran, C. “Low Cycle Fatigue Life Prediction Using Unified Mechanics Theory in Ti-6Al-4V Alloys”, Entropy 2020, 22(1), 24;

143. Bin Jamal, N., Rao, L., Basaran, C.” A Semi-infinite Edge Dislocation Model for the Proportionality Limit Stress of Metals under High Strain Rate”, Computational Mechanics, 68(3), 545-565 2021a, <u>doi.org/10.1007/s00466-020-01959-2</u>

144. Bin Jamal, N., Rao, L., Basaran, C., “A unified mechanics theory-based model for temperature and strain rate dependent proportionality limit stress of mild steel”, Mechanics of Materials, 155, (2021b),103762,

145. Bin Jamal, N., Lee, H.W., Rao, L., Basaran, C.” Dynamic Equilibrium Equations in Unified Mechanics Theory” Applied Mechanics, 2021c, 2(1), 63-80.

146. Bin Jamal, N. M., Rao, L., Basaran, C., “Unified mechanics theory based flow stress model for the rate-dependent behavior of bcc metals", Materials Today Communications 31 (2022) 103707

147. Hsiao Wei Lee, Cemal Basaran “Predicting high cycle fatigue life with unified mechanics theory”, Mechanics of Materials, 164, (2022a) 104116.

148. Hsiao Wei Lee, Cemal Basaran, “A review of damage, void evolution and fatigue life prediction models”, Metals, 2021, 11, 609.

149. Hsiao Wei Lee, Cemal Basaran, Halina Egner, Adam Lipski, Michał Piotrowski, Stanisław Mroziński, Noushad Bin Jamal, M., Chebolu. L. Rao, ”Modeling ultrasonic vibration fatigue life with unified mechanics theory”, Int. J of Solids and Structures, 236-237 (2022) 111313.

150. Hsiao Wei Lee, Hamidreza Fakhri, Ravi Ranade, Cemal Basaran, Halina Egner, Adam Lipski, Michał Piotrowski, Stanisław Mroziński, Modeling fatigue of pre-corroded bcc metals with unified mechanics theory, Materials & Design, Volume 224, December 2022b, 111383.

151. Hsiao Wei Lee, Milos Djukic, Cemal Basaran, Modeling fatigue life and hydrogen embrittlement of bcc steel with unified mechanics theory, International Journal of Hydrogen Energy, Volume 48, Issue 54, 2023, Pages 20773-20803, 2023.

152. Juan Gomez, Cemal Basaran, Nanoindentation of Pb/Sn solder alloys; experimental and finite element simulation results, International Journal of Solids and Structures, Volume 43, Issue 6, 2006, Pages 1505-1527,

153. Peter S. Pressman, Cemal Basaran, Peter Foltz, Wan-Tai AuYeung, Joel Steele, Lisa Silbert, Lawrence E. Hunter, Dynamic thermodynamic-informational entropic relationship (TIER) models of selective vulnerability to neurodegeneration bioRxiv 2026.04.08.714596; doi: <https://doi.org/10.64898/2026.04.08.714596>

[p. 110]
154. Kumar, A., Jamal Mankarathodi, N.B. & Chebolu, L.R. Fatigue life prediction in nickel-based superalloys using unified mechanics theory. *Int J Adv Eng Sci Appl Math* **13**, 360–367 (2021). 

155. Lambadi, H., Noushad Bin Jamal & Rao, C.L. Cyclic Electro-Mechanical Modelling of Uniaxially Stretched PVDF. *Trans Indian Inst Met* **74**, 2511–2520 (2021).

156. Noushad Bin Jamal M, Chuan Kuang, Alexander Michel, Microstructure-informed modelling of cement mortar using XCT imaging and phase segmentation, Construction and Building Materials, Volume 477, 2025, 141342,

157. Noushad Bin Jamal M, Alexander Michel, Multiscale stochastic modeling of cement materials using UMT and lattice frameworks, Materialia, Volume 46, 2026,

102746,

158. Zheqi Chen and Zhigang Suo, Thermodynamic and Molecular Origins of Crack Resistance in Polymer Networks, Chemical Reviews (2026) 126 (1), 606-670

159. Basaran, C. *Introduction to Unified Mechanics Theory with Applications*, 2nd ed. Springer, Cham (2023).

160. Malosso, C., Zhang, L., Car, R., Baroni, S., and Tisi, D. “Viscosity in water from first-principles and deep-neural-network simulations.” *npj Computational Materials*, 8, 139 (2022).

161. Müller-Plathe, F. “Reversing the perturbation in nonequilibrium molecular dynamics: An easy way to calculate the shear viscosity of fluids.” *Physical Review E*, 59, 4894 (1999).

162. Helfand, E. “Transport coefficients from dissipation in a canonical ensemble.” *Physical Review*, 119, 1 (1960).

163. Schnakenberg, J. “Network theory of microscopic and macroscopic behavior of master equation systems.” *Reviews of Modern Physics*, 48, 571 (1976).

164. Duan, R., and Liu, S. “Compressible Navier-Stokes approximation for the Boltzmann equation in bounded domains.” *arXiv:1806.09796* (2018).

165. Hurly, J. J., and Moldover, M. R. “Ab initio values of the thermophysical properties of helium as standards.” *Journal of Research of the National Institute of Standards and Technology*, 105, 667-688 (2000).

166. Gay-Balmaz, F., & Yoshimura, H. (2017). A free energy Lagrangian variational formulation of the Navier-Stokes-Fourier system. ArXiv. https://arxiv.org/abs/1706.09010

[^1]: Translators footnote: The ambiguous symbol “$l$” \[used by Boltzmann\] for \[natural\] logarithm in the original text has been replaced throughout by “${\ln\ }{}$”.

[^2]: Translators footnote: The original text reads as “maximized but should mean minimized”. \[Because Boltzmann’s objective is to maximize$\ P$\].

[^3]: Cardano’s formula

[^4]: Wien. Ber. (1875) 72:427-457 (Wiss. Abhand. Vol. II, reprint 32).

[^5]: The quantity $\chi$ called “Kraftfunktion” or “Ergal” by Boltzmann is translated as potential energy.

[^6]: Wien. Ber. (1875) 72:427–457.

[^7]: Translators note: Altitude and azimuth?

[^8]: Translator Note: Here $V$ should appear in the denominator, cf the equation after (166).

[^9]: O. Lummer and E. Pringsheim, *Transactions of the German Physical Society* 2 (1900), p. 163.

[^10]: H. Rubens and F. Kurlbaum, *Proceedings of the Imperial Academy of Science*, Berlin, October 25, 1900, p. 929.

[^11]: H. Beckmann, *Inaugural dissertation*, $T\ddot{u}bingen$ 1898. See also H. Rubens, *Weid. Ann.* 69 (1899) p. 582.

[^12]: M. Planck, *Ann. d. Phys.* 1 (1900), p. 719.

[^13]: Compare with equation (4.206).

[^14]: M. Planck, *loc. cit.*, pp. 730 ff.

[^15]: Moreover one should compare the critiques previously made of this theorem by W. Wien (*Report of the Paris Congress* 2, 1900, p. 40) and by O. Lummer (*loc. cit.*, 1900, p. 92).

[^16]: L. Boltzmann, *Proceedings of the Imperial Academy of Science*, Vienna, (II) 76 (1877), p. 428.

[^17]: Joh. v. Kries, *The Principles of Probability Calculation* (Freiburg, 1886), p. 36.

[^18]: W. Wien, Proceedings of the Imperial Academy of Science, Berlin, February 9, 1893, p. 55.

[^19]: M. Thiesen, Transactions of the German Physical Society 2 (1900), p. 66.

[^20]: Perhaps one should speak more appropriately of a “white” radiation, to generalize what one already understands by total white light.

[^21]: M. Planck, *Ann. D. Phys.* 1 (1900), p. 99.

[^22]: F. Kurlbaum, *Wied. Ann.* 65 (1898), p. 759.

[^23]: O. Lummer and Pringsheim, *Transactions of the German Physical Society* 2 (1900), p. 176.
