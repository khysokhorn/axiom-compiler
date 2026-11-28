# Axiom v0.12 bounded iteration — 2026-11-07

Base: actual v0.11 source from `axiom_v11_two_arg_iteration.zip` (retains v0.7 2D/3D arrays). This iteration implements homogeneous two-parameter f64 functions using the System V AMD64 floating-point ABI (xmm0/xmm1). This is NOT general mixed-type parameter support.

## Changes
- Parse and type-check two f64 arguments; reject mixed u32/f64 pairs (homogeneous-only restriction).
- Save second f64 argument from xmm1 into independent callee frame slot [rbp-16]. Read second parameter from that slot.
- Preserve first f64 argument across evaluation of second (including nested function calls) via 16-byte stack spill, move evaluated second into xmm1, restore first into xmm0; existing aligned call-site machinery retained.
- Add `tests_two_f64_args.py`: 80 randomized valid cases compared separately to GCC -O3 and Clang -O3 (160 parity checks) plus 2 invalid-program checks.

## Verification performed
- Strict `gcc -std=c11 -O2 -Wall -Wextra -Werror` compiler build PASS.
- New f64 two-arg checks 162 PASS.
- Existing two-u32-arg checks 63 PASS.
- Typed-function checks 124 PASS.
- Conversion checks 14 PASS.
- Differential tests 570 PASS.
- u32 array tests 191 PASS.
- scalar f64 tests 137 PASS.
- f64 array tests 114 PASS.
- multidimensional array tests 218 PASS.
- These are individual script-reported counts, not all independent unique programs. No formal proof of ABI correctness.

## Independent benchmarking
- Official PolyBench/C 4.2.1 beta pinned commit: `3e872547cef7e5c9909422ef1e6af03cf4e56072`.
- `git ls-remote https://github.com/MatthiasJReisinger/PolyBenchC-4.2.1.git HEAD` failed: `Could not resolve host: github.com`.
- No official source checkout, kernel execution, or benchmark timing performed. No performance comparison or confidence interval available this iteration. Existing Xorshift is a custom microbenchmark only; not rerun.
- No claim of performance advantage over optimized C.

## Next blocker
Implement general typed multi-parameter signatures (mixed u32/f64 with correct independent integer and SSE register assignment), local declarations/loops, array arguments, and floating-point output. Obtain unmodified official upstream source and verify matching outputs before randomized repeated benchmark timings.
