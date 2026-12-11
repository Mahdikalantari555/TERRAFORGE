# TERRAFORGE — Data Model, Dataset Contracts, and Provenance

## 1. Fundamental separation

TERRAFORGE distinguishes four related but non-interchangeable data classes:

1. **Latent state:** the actual simulated state of the world.
2. **Observation:** measurements produced by a sensor or observation operator.
3. **Truth/labels:** task-specific interpretations derived from latent state or explicitly defined scenario events.
4. **Metadata/provenance:** the configuration and history explaining how each artifact was created.

Observation corruption must not modify latent state or truth. A cloud mask may invalidate an observation while the underlying simulated crop, water, or terrain remains unchanged.

## 2. Field contract

A field should carry:
- stable name and optional identifier;
- values and shape;
- spatial domain and dimension order;
- units and physical meaning;
- dtype and valid range where known;
- nodata/validity semantics;
- time coordinate or snapshot identity;
- provenance link to its producing process;
- optional uncertainty or quality information.

Implicit unit conversion, silent shape broadcasting, and ambiguous dimension order should be avoided.

## 3. Spatial and temporal dimensions

Initial support targets regular 2D grids. The schema should allow extension to 3D volumes, vector entities, irregular meshes, and multi-resolution domains. Dimension names and coordinate metadata must be explicit.

Time should record its unit and origin. Calendar timestamps for observations must be distinguishable from elapsed simulation time. Irregular observation schedules are valid even when the underlying process model uses fixed time steps.

## 4. Truth and label taxonomy

Truth may be represented at:
- pixel/cell level;
- object/entity level;
- region or field level;
- event level;
- time interval level;
- trajectory level.

Labels should support class, continuous target, event mask, confidence, and provenance. A label record should identify its derivation rule or source variable, temporal support, spatial support, and schema version.

## 5. Masks

Do not overload one boolean mask for unrelated concepts. Distinguish:
- physical domain mask;
- observation validity mask;
- cloud/shadow or quality mask;
- task label mask;
- nodata mask;
- train/evaluation split mask.

Each mask declares its meaning and polarity. Invalid observation pixels can still have valid truth labels.

## 6. Scenario and experiment manifest

A portable manifest should include:
- schema version and TERRAFORGE version;
- scenario identifier and description;
- world-builder names, versions, and parameters;
- root seed and random-stream policy;
- process graph, order, time step, boundaries, and forcing;
- sensor configurations and acquisition schedule;
- output selection and storage options;
- software/environment metadata;
- declared model maturity and limitations.

The manifest must be sufficient to reconstruct the experiment when all required plugins and versions are available. Missing external resources should be explicit.

## 7. Dataset package layout

A recommended logical layout:

```text
dataset/
  manifest.json
  dataset-card.md
  observations/
    sensor-id/
      time-index/
        bands and metadata
  truth/
    latent-state/
    labels/
    events/
  masks/
    domain/
    observation-quality/
    splits/
  provenance/
    generation-graph.json
    checksums.json
  reports/
    validation.json
```

This is a logical structure, not a mandatory storage format. Small examples may use in-memory arrays or NPZ. Larger datasets may use chunked formats through optional adapters.

## 8. Reproducible splits and leakage

Provide random, spatial-block, temporal-block, region-held-out, and scenario-held-out split strategies. The split manifest must record seed and grouping rules. Neighboring pixels or repeated observations from the same simulated world can create leakage; benchmarks must choose splits that match the intended generalization claim.

## 9. Integrity and provenance graph

Artifacts should be traceable to their parent configuration and transformations. Store checksums for exported files where feasible. Provenance should distinguish generated, transformed, filtered, and externally supplied artifacts. Re-exporting the same deterministic experiment should preserve logical identity even if container metadata differs.
