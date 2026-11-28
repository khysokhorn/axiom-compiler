# Axiom v0.16 bounded iteration — 2026-11-11

## Provenance
Continued from `axiom_v15_function_locals_iteration.zip`, which carries forward v0.7 functionality. Original v0.7 archive was not available in this run. Source is in `axiomc.c`; new tests in `tests_fn_mutation.py`.

## Actual implementation
- Added typed reassignment of previously declared function-local `u32` and `f64` variables before the final return statement.
- Reuses reserved 80-byte stack frame and existing `rbp`-relative local slots. Type mismatches, parameter assignments and undeclared targets are rejected.
- No new native ABI or stack alignment changes; function calls retain existing System V AMD64 implementation.
- Scope deliberately limited: function-local loops, branching, reassignment of parameters, array parameters and decimal f64 formatting remain unsupported.

## Verification executed on this run
- Strict rebuild: `gcc -std=c11 -O2 -Wall -Wextra -Werror -o axiomc axiomc.c` PASS.
- New mutation tests: 67 PASS (64 GCC/Clang -O3 output comparisons; 3 invalid-source rejection cases).
- Existing local tests: 76 PASS.
- Existing function tests: 124 PASS; mixed-argument tests: 82 PASS; integer two-argument tests: 62 PASS; f64 two-argument tests: 161 PASS.
- Multidimensional tests: **218 PASS, 380 GCC/Clang output comparisons** (completed in this run, unlike earlier interrupted runs).
- Differential baseline: built original bundled v0.2 compiler and compared 570 cases PASS.
- Integer arrays: 191 PASS; scalar f64: 137 PASS; f64 arrays: 114 PASS; conversions: 14 PASS; zero-argument functions: 42 PASS; print_bits: 107 values matched GCC and Clang (214 comparisons), 3 invalid rejections PASS.
- Counts are test-script reports, not independent workloads; some comparisons are nested in case counts. No full security audit or exhaustive verification.

## Official benchmark and performance
- Command attempted: `git ls-remote https://github.com/MatthiasJReisinger/PolyBenchC-4.2.1.git HEAD`.
- Exact failure: `fatal: unable to access 'https://github.com/MatthiasJReisinger/PolyBenchC-4.2.1.git/': Could not resolve host: github.com`.
- Pinned upstream commit `3e872547cef7e5c9909422ef1e6af03cf4e56072` was not retrieved or verified. **No official PolyBench benchmark was run, translated, modified, or timed.**
- No custom microbenchmark timings were collected in this iteration. Historical Xorshift comparisons are not official and do not establish advantage over optimized C.

## Next work
Implement bounded mutable local loops with sound control flow and register/stack invariants, then array parameters and decimal f64 output. Once exact official upstream checkout is available, establish output parity against optimized GCC/Clang on identical hardware before randomized repeated timing, reporting variance and confidence intervals. Preserve daily workstream until independently replicated optimized-C advantage is demonstrated.
