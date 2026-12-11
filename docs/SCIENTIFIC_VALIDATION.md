# Scientific validation policy

TERRAFORGE distinguishes software correctness, process-model validity and observation realism. Passing one does not establish the others.

## Validation layers
1. Determinism: same configuration and seed reproduce state and observations.
2. Numerical invariants: finite values, documented bounds and stable parameter regimes.
3. Spatial invariants: aligned shapes, boundary behavior and label alignment.
4. Temporal invariants: valid transitions and monotonic simulation time.
5. Observation invariants: band order, reflectance domain, masks and latent truth consistency.
6. Realism: independent distributional and task-based comparison against real reference data.

## Ground truth
Labels originate from the simulated latent state and retain provenance. Clouds, noise and missing observations must not silently alter truth labels.

## Claims
Toy equations are not physically validated crop models. Sensor-like arrays are not Sentinel/Landsat-equivalent without documented response functions, calibration and independent validation. GAN convergence is not a realism metric.
