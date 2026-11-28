# Axiom v0.29 — 2026-11-25

Recovered v0.28 from axiom_v28_paired_baseline_iteration.zip; no older baseline used. Original source and tests retained, with axiomc.c extended and tests_fn_array_params.py added.

## Implementation
Fixed-length rank-one read-only u32/f64 array parameters, e.g. `fn sum(a: [u32; 3], n: u32) -> u32`. Exact shape/type checking at call sites, full-width pointer arguments in System V AMD64 integer registers, pointer stack homes, checked indexed reads. Supports mixed scalar/array and two array arguments. No array forwarding, writes through parameters, multidimensional parameters or decimal f64 output yet.

## Verification
Strict forced rebuild passed. New test: two whole-program GCC/Clang -O3 bytewise comparisons (six outputs each), four compile rejections, one runtime bounds rejection. Existing two-argument (62), mixed (82), f64 two-argument (161), function output (67), early return (83), explicit blocks (66), multidimensional (218; 380 C comparisons), function while (104) passed. Four statistics and six runner validation tests passed; their synthetic values are not benchmark measurements. Full regression suite not run. Combined regression command timed out after while suite; break/continue rerun separately (see run log).

## Benchmarks
Official runner --fetch --runs 5 failed with DNS resolution of github.com, exit 2. Pinned commit 3e872547cef7e5c9909422ef1e6af03cf4e56072 not retrieved; no official kernel execution, timings, or hand-tuned assembly comparison. Xorshift built, not timed. No speedup claim. Need pristine source, equivalent outputs, independent controlled sessions, randomized rounds, warmups, variance and confidence intervals excluding parity. No language universally beats ideal machine code.

## Next
Add array forwarding and mutation with aliasing tests, multidimensional parameters, decimal f64 formatting, remaining regressions, official benchmark checkout and independent assembly baseline.
