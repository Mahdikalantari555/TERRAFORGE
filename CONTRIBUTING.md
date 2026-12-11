# Contributing

Contributions are welcome. Please keep changes reproducible, tested and scientifically explicit.

## Development
~~~bash
python -m pip install -e '.[test]'
pytest -q
cargo test --manifest-path rust/terraforge-kernels/Cargo.toml
~~~

## Guidelines
- Add deterministic tests for every new numerical behavior.
- Document units, ranges, assumptions and boundary conditions.
- Keep optional dependencies optional.
- Do not claim physical realism without independent validation.
- Benchmark before adding native complexity.
- Keep Python and Rust implementations covered by equivalent behavioral tests when both implement the same kernel.

Please open an issue before large API or architecture changes.
