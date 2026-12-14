# TERRAFORGE — System Architecture

**Status:** target architecture; implementation is incremental.  
**Architecture style:** layered, composable, contract-driven, Python-first with optional Rust kernels.

## 1. Conceptual pipeline

```text
Scenario / Experiment Manifest
            |
            v
       World Builder -------- Geometry & Spatial Reference
            |
            v
       Latent World State <---- Initial Conditions / Forcing
            |
            v
       Process Scheduler <---- Events / Boundaries / Coupling
            |
            v
       State History / Checkpoints
            |
            v
       Observation Models <---- Sensor Configuration / Acquisition
            |
            v
       Synthetic Dataset + Truth + Provenance
            |
            v
       Validation / Benchmarks / Reports
```

The pipeline is not a mandatory monolithic execution path. A user may run a process model without a sensor, use a sensor model on a static state, or evaluate an external algorithm against a packaged dataset.

## 2. Architectural layers

### Layer A — Core contracts
Owns stable primitives: identifiers, configuration, random streams, state containers, units metadata, time representation, validation errors, experiment results, and serialization contracts. This layer must have minimal dependencies.

### Layer B — Spatial substrate
Owns grids, coordinate reference metadata, raster-like fields, vector-like objects, spatial indexing, masks, and transformations. The initial implementation may support regular 2D arrays; geometry sophistication is introduced without breaking simple arrays.

### Layer C — World construction
Creates terrain, land-cover regions, parcels, networks, objects, and initial state fields. Builders should be deterministic from explicit seeds and should expose parameters rather than hiding random choices.

### Layer D — Process runtime
Runs pure or stateful processes, schedules events, applies forcing and boundary conditions, exchanges named fields, records diagnostics, and checkpoints state. Processes declare required inputs and produced outputs.

### Layer E — Observation runtime
Maps latent world state to instrument measurements. Sensor models declare spectral or physical response, spatial/temporal sampling, noise, masks, calibration, and metadata. Observation code must not mutate latent truth.

### Layer F — Dataset and provenance
Packages observations, truth layers, masks, labels, splits, manifests, and metadata. It supports lightweight in-memory use first, then chunked and interoperable storage.

### Layer G — Evaluation and evidence
Provides numerical invariants, physical diagnostics, fidelity metrics, benchmark protocols, task-based evaluation, and report generation.

### Layer H — Optional interfaces and accelerators
Provides CLI, notebooks, graphical laboratory, Rust kernels, and future GPU integrations. No optional interface or accelerator is allowed to become a hidden dependency of the core.

## 3. Core domain objects

- **World:** spatial domain, coordinate metadata, objects, fields, and world identity.
- **Field:** named values over a spatial or spatiotemporal domain, with units and validity semantics.
- **Entity:** discrete object with geometry, attributes, and optional behavior.
- **Process:** transformation of state under declared inputs, outputs, parameters, and time semantics.
- **Event:** discrete occurrence applied at a defined simulation time or condition.
- **Forcing:** externally prescribed time-varying input such as weather or boundary inflow.
- **Observation:** sensor-produced measurement, acquisition metadata, and validity mask.
- **Scenario:** a parameterized world and process configuration representing a coherent experimental condition.
- **Experiment:** execution plan, seed policy, repetitions, outputs, and metrics.
- **Dataset:** packaged observations and associated truth/provenance.
- **Benchmark:** a versioned task, data protocol, metrics, and baseline implementations.

## 4. State and process contracts

A process should declare:
- stable name and version;
- required state fields and expected shapes/units;
- fields it may update or produce;
- parameters and valid ranges;
- time step or event semantics;
- boundary-condition requirements;
- deterministic/random behavior and random-stream ownership;
- diagnostics and failure conditions.

Prefer explicit state-in/state-out transformations where practical. In-place updates require clear ownership and must not create order-dependent hidden coupling. Process scheduling must make execution order explicit.

## 5. Coupling model

The initial coupling mechanism is a directed process graph. Nodes are processes; edges represent named field dependencies. The scheduler validates missing fields, incompatible dimensions, cycles, and execution order. Cycles are supported only through explicit time-lagged or iterative coupling policies.

Coupling strategies may include:
- sequential operator splitting;
- synchronous updates from a shared previous state;
- iterative fixed-point coupling with convergence criteria;
- event-triggered execution;
- different process time steps with controlled synchronization.

A coupled model must report its strategy and numerical implications. It must not silently change process ordering.

## 6. Time model

Support discrete fixed-step time first. Add variable time steps and event-driven simulation behind explicit interfaces. Each process declares its preferred/allowed step and whether it is continuous, discrete, or event-based. Time values carry units or an explicit calendar/time origin. Irregular observation times must not force process integration to use irregular steps.

## 7. Spatial model

Begin with regular 2D grids, shape validation, and explicit cell spacing. Add affine transforms, CRS, nodata, and pixel-is-area/pixel-is-point semantics before claiming geospatial interoperability. Later add 3D grids, meshes, vector entities, and nested/multi-resolution domains.

Spatial operations must declare boundary behavior (periodic, reflective, fixed-value, no-flux, or custom). Resampling and reprojection belong to explicit spatial transformation APIs, not implicit array coercion.

## 8. Randomness model

A root experiment seed creates named child streams for world generation, each process, sensor noise, and sampling. Adding an unrelated stochastic component should not unpredictably change every other component's output. Record generator algorithm and seed derivation policy. Parallel execution must use deterministic stream partitioning where reproducibility is promised.

## 9. Python and Rust boundary

Python owns orchestration, configuration, scientific ergonomics, extension points, and reference implementations. Rust owns selected kernels where profiling demonstrates material benefit or where memory safety and predictable performance are valuable.

The Rust boundary should use simple, validated buffers and explicit dimensions/strides. Avoid leaking Python object semantics into the native crate. Bindings (for example via PyO3/maturin) are introduced only after the kernel contract and benchmark demonstrate value. A pure-Python fallback remains available.

## 10. Dependency policy

Core dependencies should remain small. NumPy is foundational. Geo, visualization, ML, storage, and UI dependencies are optional extras with clear import boundaries. Importing the core package must not require rasterio, PyTorch, GDAL, a GPU runtime, or a network connection.

## 11. Error model

Errors should identify the object, parameter, expected condition, and actual value. Invalid shapes, non-finite states, unsupported units, unstable parameter regimes, missing dependencies, and incompatible process graphs should fail early with actionable messages. Silent clipping or coercion is prohibited unless explicitly requested and recorded.

## 12. Compatibility strategy

Public contracts are versioned. Experimental APIs are marked as such. Configuration manifests carry a schema version. Breaking changes require migration notes and deprecation windows once the project reaches stable releases. Internal implementation may evolve freely while public behavior remains tested.


## 13. Integrated Synth module

`terraforge.synth` is the platform's integrated synthetic remote-sensing workflow module. It is not a separate product or a second simulation framework. Synth composes the shared platform capabilities:
- WorldFoundry constructs the scenario's world and spatial initial conditions.
- ProcessForge evolves hidden physical states and event histories.
- ObservationForge hosts physical observation and sensor execution contracts.
- DataForge packages observations, independent truth, masks, and provenance.
- ExperimentForge owns reproducible runs, sweeps, and scenario manifests.
- EvidenceForge owns verification, fidelity evaluation, and benchmark reporting.
- NativeForge may accelerate profiled kernels without changing scientific contracts.

Synth owns remote-sensing-specific scenario recipes, model adapters, orchestration, truth extraction rules, and validation profiles. It must not implement parallel copies of the world builder, process scheduler, dataset registry, or benchmark framework.

The first operational Synth workflow is multispectral optical. The first executable recipe is a generic land-cover mosaic with a vegetation canopy model; agriculture is the first detailed process domain. Contracts remain domain-neutral for later worlds. Hyperspectral, SAR, thermal, lidar, SCOPE, and LESS integrations are future extensions unless a separately reviewed phase makes them operational.

The canonical scientific direction is:

```text
Scenario -> World -> Hidden State Trajectory
         -> Physical Observation -> Sensor Observation
         -> Dataset + Independent Truth + Provenance
         -> Validation / Benchmark
```

Ground truth is read from the latent world/process state and event history, never inverted from the generated observation. Spatial support must distinguish latent cells, field/object support, and sensor pixel footprints. Sensor noise, clouds, shadows, and missingness affect observation validity, not latent truth.

The detailed contracts, required variables, adapter policy, modality boundaries, and acceptance criteria are specified in [Synth Module Specification](SYNTH_MODULE_SPECIFICATION.md). The phased delivery proposal is in [Synth Implementation Proposal](SYNTH_IMPLEMENTATION_PROPOSAL.md).
