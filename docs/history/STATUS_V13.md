# Axiom v0.13 bounded implementation — 2026-11-08

Base: actual `axiom_v12_f64_two_arg_iteration.zip` source (superset of v0.7). Compiler rebuilt with `gcc -std=c11 -O2 -Wall -Wextra -Werror`.

## Changes
- Function signature stores independent types for up to two scalar parameters, allowing `(u32,f64)` and `(f64,u32)` in addition to existing homogeneous pairs.
- Parser type-checks each parameter and each call argument separately.
- Native System V AMD64 argument lowering assigns integer arguments independently to `edi`/`esi` and floating arguments independently to `xmm0`/`xmm1`, including mixed pairs. Callee stores parameters in independent `[rbp-8]`/`[rbp-16]` homes.
- Nested call arguments use a 16-byte stack spill for the first argument before evaluating the second. This preserves first argument values and stack alignment in both integer and SSE cases.
- New `tests_mixed_args.py` tests 40 deterministic randomized programs, each checked against GCC -O3 and Clang -O3, plus two rejection tests.
- Existing `tests_two_args.py` and `tests_two_f64_args.py` updated ONLY to remove obsolete assertions that mixed signatures must be rejected; valid workload cases remain unchanged. Their printed total strings are now outdated; see actual output.

## Verification performed
- Strict GCC rebuild PASS.
- New mixed checks: 82 PASS (80 GCC/Clang output comparisons, 2 rejections).
- Existing two-u32: 62 PASS; existing two-f64: 161 PASS; typed function: 124 PASS; conversions: 14 PASS; zero-arg: 42 PASS.
- Differential: 570 PASS; u32 arrays: 191 PASS; scalar f64: 137 PASS; f64 arrays: 114 PASS.
- Multidimensional suite was started but interrupted by execution timeout, therefore no full v0.13 regression certification. Historical v0.7 multidimensional 218/218 is not a v0.13 result.

## Performance / independent benchmark
- No new timings collected. Existing custom Xorshift regression remains custom only; no performance claim.
- Official PolyBench/C 4.2.1 beta pinned SHA `3e872547cef7e5c9909422ef1e6af03cf4e56072` not available: `git ls-remote` failed with `Could not resolve host: github.com` (see `../upstream_attempt.log`). No official kernel compiled, executed, or timed; no official output parity or confidence intervals.
- No official benchmark sources or datasets were modified or recreated.

## Next blocker
- Complete interrupted multidimensional regression; implement function-local variables/loops and array parameters; add correct f64 output; obtain official pinned sources. Once original kernels are executable, verify output parity before randomized same-hardware repeated timing with uncertainty.
