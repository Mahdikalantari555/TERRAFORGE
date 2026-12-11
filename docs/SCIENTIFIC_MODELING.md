# TERRAFORGE — Scientific Modeling and Fidelity Policy

## 1. Purpose

This document defines how scientific models enter TERRAFORGE and how the project describes their validity. It applies to physical processes, ecological models, sensor simulations, stochastic generators, and learned surrogates.

## 2. Model maturity levels

Every model should declare one maturity level:

- **L0 — Demonstration:** pedagogical or illustrative behavior; not intended for quantitative inference.
- **L1 — Reference model:** transparent equations and tests; useful for controlled experiments within stated assumptions.
- **L2 — Numerically verified:** convergence, stability, invariants, and reference-solution comparisons have been performed.
- **L3 — Empirically evaluated:** parameters and outputs compared against independent observations for a defined domain.
- **L4 — Operationally validated:** independent evaluation supports a clearly bounded operational use case.

Maturity is model-specific, not inherited from the library version. A 1.0 library may contain L1 models; a research model may reach L3 before the library reaches 1.0.

## 3. Model specification

Each process model must document:
- scientific purpose and intended use;
- equations and citations or derivation;
- state variables, units, sign conventions, and coordinate conventions;
- parameters, dimensions, defaults, and valid ranges;
- initial and boundary conditions;
- time integration method and stability constraints;
- assumptions and omitted mechanisms;
- expected invariants and diagnostics;
- verification tests and empirical evidence;
- known failure modes and maturity level.

## 4. Numerical verification

Where applicable, test:
- dimensional consistency;
- limiting cases and analytical solutions;
- conservation or balance residuals;
- positivity and physically meaningful bounds;
- grid and time-step refinement;
- convergence order;
- sensitivity to solver tolerance;
- stability under extreme but valid parameter values;
- behavior at boundaries and discontinuities.

Do not use a single successful example as proof of numerical validity.

## 5. Coupled systems

Coupled models must document exchange variables and units, process ordering, synchronization, feedback, and any operator-splitting approximation. Test each component independently before testing the coupled system. Include tests that reveal non-conservation or order dependence where relevant.

## 6. Observation realism

An observation model must describe the mapping from latent state to measurement. For optical remote sensing this may include spectral response, illumination, atmosphere, surface anisotropy, spatial response, noise, quantization, and acquisition geometry. For SAR it may include scattering assumptions, incidence geometry, polarization, speckle, terrain effects, and processing conventions.

A sensor preset is an approximation until independently calibrated and evaluated. Sensor names are not evidence of sensor equivalence.

## 7. Synthetic-data realism

Assess realism at multiple levels:
- marginal distributions;
- spatial structure and texture;
- temporal dynamics;
- cross-variable dependence;
- physical consistency;
- observation error structure;
- task-specific usefulness;
- diversity and coverage of rare events.

A synthetic dataset can be useful for software testing or algorithm debugging without being a statistically faithful representation of a real landscape. State the intended level of use.

## 8. Learned generators and surrogates

GANs, VAEs, diffusion models, and neural surrogates are optional. Compare them with procedural and physical baselines under matched conditions. Evaluate held-out scenarios, diversity, mode collapse, physical violations, uncertainty, downstream task performance, and compute cost. Record training data and licensing. A model must not be described as physics-informed unless the physical constraints are explicitly defined and tested.

## 9. Causal and counterfactual claims

A controlled simulator can construct counterfactual scenarios by changing one declared factor while holding other initial conditions and random streams fixed. This supports controlled sensitivity experiments, not automatic causal identification in the real world. Reports must distinguish simulator-internal causal structure from real-world causal evidence.

## 10. Required reporting language

Use precise statements such as:
- "synthetic multispectral measurements with configurable band centers and noise";
- "Sentinel-2-inspired preset; not radiometrically equivalent";
- "reference soil-water model under stated assumptions";
- "numerically verified for the documented parameter regime".

Avoid unsupported statements such as:
- "realistic satellite imagery" without validation;
- "physically accurate crop model" without evidence;
- "causal ground truth for real-world events";
- "GAN-generated data are realistic because the loss converged".
