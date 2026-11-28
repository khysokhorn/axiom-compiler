# Axiom v0.23 — scoped declarations in native function blocks
Date: 2026-11-18

## Baseline and change
Started from `axiom_v22_function_output_iteration.zip` (the newest available artifact). Changed `axiomc.c` to accept typed `let` declarations inside nested function `while`/`if`/`else` blocks. Stack homes remain frame-relative; nested lexical scopes restore their symbol count on exit, allowing names to be reused in sibling branches while preventing access outside the block. Added `tests_fn_block_locals.py` (24 randomized programs, compared with GCC and Clang `-O3`; two rejection tests). No official benchmark source was modified.

## Executed checks
Strict GCC rebuild (`-std=c11 -O2 -Wall -Wextra -Werror`) passed. New suite: 50 checks, 48 optimized-C output comparisons and two invalid-program rejections. Existing suites passed: function output 67, early returns 83, function loops 104, conditionals 124, break/continue 99, else-if 82, mutable locals 67, local declarations 76, mixed arguments 82, integer two-argument 62, f64 two-argument 161, zero-argument 42, floating bit output 107 values / 214 GCC/Clang comparisons. Existing f64 arrays passed in a separate earlier execution (114 cases); integer arrays 191 and scalar f64 137 passed in earlier execution. The multidimensional suite was started but interrupted by execution limits, so complete v0.23 regression certification is NOT claimed. New block declarations use a shared maximum of eight stack slots along each lexical nesting path. This iteration does not implement array parameters or decimal f64 output.

## Performance and official source blocker
`git ls-remote https://github.com/MatthiasJReisinger/PolyBenchC-4.2.1.git HEAD` failed: `fatal: unable to access 'https://github.com/MatthiasJReisinger/PolyBenchC-4.2.1.git/': Could not resolve host: github.com`. Pinned commit: `3e872547cef7e5c9909422ef1e6af03cf4e56072`. No official PolyBench run, optimized-C timing, independent hand-written assembly timing, or new custom microbenchmark timing was performed. No speedup claim.

## Next
Complete multidimensional/full regressions, implement ABI-safe array parameters and decimal f64 formatting, acquire and verify exact upstream benchmark source, then establish output parity before randomized repeated timings with confidence intervals.
