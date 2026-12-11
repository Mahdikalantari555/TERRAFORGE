# TERRAFORGE — Performance, Rust, and Native Computing Strategy

## 1. Objective

Deliver reliable performance on commodity CPUs without sacrificing a transparent reference implementation or making native compilation mandatory.

## 2. Optimization sequence

1. Establish a correct Python reference implementation.
2. Add representative benchmarks and memory measurements.
3. Profile real end-to-end workloads.
4. Identify a bounded kernel with a stable contract.
5. Implement an optional Rust version.
6. test edge cases and numerical parity.
7. benchmark across representative sizes.
8. retain the native path only if evidence supports its maintenance cost.

## 3. Python responsibilities

Python remains responsible for experiment orchestration, configuration, process composition, high-level algorithms, dataset APIs, extension points, and reference implementations. Favor readable NumPy operations and explicit memory behavior.

## 4. Rust responsibilities

Rust is appropriate for:
- repeated stencil and neighborhood kernels;
- large elementwise transformations;
- deterministic procedural generation kernels;
- spatial indexing or geometry primitives after profiling;
- memory-sensitive streaming operations;
- parallel kernels with well-defined ownership.

The existing standalone Rust crate is the first native component. Keep it independently testable and free from unnecessary dependencies. Avoid premature bindings until public contracts stabilize.

## 5. C and ABI interoperability

C may be useful for stable ABI integration, existing scientific libraries, or external language interoperability. It is not a default second native backend. If introduced, define ownership, error handling, buffer layout, ABI versioning, and memory lifetime explicitly. Prefer a small C ABI over exposing internal Rust structures.

## 6. Numerical parity

Native kernels must document whether they promise bitwise equality or tolerance-based numerical equivalence. Floating-point reduction order, SIMD, parallel execution, and compiler settings can change results. Tests must reflect the declared guarantee.

## 7. Memory and scaling

Plan for:
- tiled/chunked processing;
- streaming time series;
- avoiding unnecessary copies;
- bounded history and checkpoint policies;
- explicit dtype selection;
- optional memory-mapped or chunked storage;
- graceful refusal when estimated memory exceeds configured limits.

## 8. Threading

Avoid uncontrolled nested parallelism. Expose a clear thread policy and record it in experiment metadata when it affects reproducibility. A serial deterministic mode should remain available.

## 9. GPU policy

GPU support is a future optional backend. It must not complicate installation or API use for CPU workflows. A GPU path is justified only by demonstrated workloads and a maintainable backend contract.

## 10. Benchmark acceptance

A native kernel should include:
- correctness tests and invalid-input tests;
- parity tests against Python;
- benchmarks at small, medium, and large sizes;
- peak memory measurements;
- documented hardware and compiler;
- clear fallback behavior when the extension is unavailable.
