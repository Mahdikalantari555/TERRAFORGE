---
name: terraforge-performance
description: Profile TERRAFORGE workloads and improve CPU, memory, and native-kernel performance without sacrificing reproducibility or API behavior.
---

# Performance Engineering

1. Define a representative workload and baseline: dimensions, steps, seed, hardware, Python/Rust versions, wall time, and peak memory.
2. Profile end-to-end before optimizing. Identify algorithmic, allocation, memory-layout, or interpreter bottlenecks.
3. Prefer algorithmic and NumPy improvements before adding native complexity.
4. Add Rust only when repeated measurements show meaningful improvement; keep Python fallback and parity tests.
5. Re-run the exact same workload after changes and report speedup, memory change, variance, and trade-offs.
6. Keep CPU-only use first-class. GPU remains optional and must not become a hidden dependency.
