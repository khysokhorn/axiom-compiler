# Axiom v0.22 — native function-local output (2026-11-17)

## Provenance
Unpacked the newest mounted archive `axiom_v21_early_returns_iteration.zip` and preserved its source and test history. No earlier baseline was substituted.

## Actual changes
- `axiomc.c`: add `print` (u32) and `print_bits` (f64) statements inside typed native functions, including nested conditional and loop blocks. Reuse existing native Linux write-syscall formatters and supervisor stdout policy. Preserve System V AMD64 callee-saved RBX around the integer formatter with push/pop. No decimal f64 formatting, array parameters, or optimizer advance in this iteration.
- `tests_fn_output.py`: add 32 deterministic randomized mixed integer/f64-bit-output programs, each compared bytewise against GCC -O3 and Clang -O3 on the same runtime, plus 3 invalid-type/policy rejections.

## Verification actually completed
- `gcc -std=c11 -O2 -Wall -Wextra -Werror -o axiomc axiomc.c`: PASS.
- New function-output suite: 67 checks PASS (64 GCC/Clang comparisons, 3 rejections).
- Existing `tests_fn_early_return.py`: 83 PASS.
- `tests_multidim.py`: 218 PASS, including 380 GCC/Clang comparisons. This completes the multidimensional regression interrupted in v0.21.
- Existing break/continue 99 PASS; else-if 82 PASS; if 124 PASS; while 104 PASS; mutation 67 PASS; function locals 76 PASS; mixed args 82 PASS; two-u32-args 62 PASS; two-f64-args 161 PASS; zero-args 42 PASS; print-bits 214 output comparisons plus 3 rejections PASS; scalar f64 137 PASS.
- A longer historical test batch timed out while executing `tests_f64_arrays.py`. Therefore the entire historical regression was **not** completed in this run; no certification claim for the unexecuted tests.

## Benchmark and blocker
`git ls-remote https://github.com/MatthiasJReisinger/PolyBenchC-4.2.1.git HEAD` failed with `fatal: unable to access 'https://github.com/MatthiasJReisinger/PolyBenchC-4.2.1.git/': Could not resolve host: github.com`. The unmodified official commit `3e872547cef7e5c9909422ef1e6af03cf4e56072` was not available locally. No official PolyBench output comparisons, timings, or independent hand-written assembly comparisons were performed. No new custom microbenchmark measurements were performed. No performance advantage is established.

## Next
Finish the remaining historical tests; implement ABI-safe array parameters and decimal f64 output; retrieve and verify the exact upstream commit; validate identical output and hardware conditions before randomized repeated timings with confidence intervals. A compiler cannot universally beat optimal machine code on identical hardware.
