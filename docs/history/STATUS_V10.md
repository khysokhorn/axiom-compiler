# Axiom v0.10 bounded compiler iteration — 2026-11-05

Starting from the v0.9 source archive (the latest available compiler; v0.7 is older), added **zero-argument typed functions** returning `u32` or `f64`. Existing one-argument function support remains. Function metadata now tracks arity, call parsing rejects incorrect argument counts, codegen omits argument setup for zero-argument calls, and zero-argument prologues do not save a nonexistent parameter. Native System V AMD64 call/ret and stack alignment code is reused. This is incremental, not general multi-parameter functions.

## Verified this run

- GCC -std=c11 -O2 -Wall -Wextra -Werror compiler build: PASS.
- Existing shell compiler tests: PASS.
- New zero-argument function tests: 42 PASS (40 valid executions, 2 rejected wrong-arity calls).
- Existing typed-function tests: 124 PASS.
- Existing GCC/Clang optimized function output comparisons: 72 PASS.
- Numeric conversion tests: 14 PASS.
- Other historical differential/array/multidimensional suites were NOT rerun this iteration. Historical counts must not be represented as current verification.

## Performance and official suite

No execution timing experiment performed this iteration. No new performance comparison or confidence interval exists. Historical Xorshift measurements are a custom microbenchmark, not PolyBench.

`git ls-remote https://github.com/MatthiasJReisinger/PolyBenchC-4.2.1.git HEAD` failed with `Could not resolve host: github.com`. Required pinned revision: `3e872547cef7e5c9909422ef1e6af03cf4e56072`. No official source checkout, parity check or official timing. Do not infer any speed advantage.

## Next blocker

Support multiple typed arguments, local variables, loops, array parameters and f64 output; verify full regression; obtain original pinned PolyBench/C 4.2.1 beta source; only then compare equivalent outputs and randomized repeated timings on identical hardware.
