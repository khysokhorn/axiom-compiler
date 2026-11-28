# Axiom v0.24 — explicit lexical blocks in native functions
Date: 2026-11-19

## Source baseline and change
Extracted the latest available v0.23 archive `axiom_v23_block_scoped_locals_iteration.zip`, preserving its source, tests and historical reports. Modified `axiomc.c` to parse standalone `{ ... }` lexical blocks within typed functions and reuse existing scoped-local management. Added `tests_fn_explicit_blocks.py` with 32 seeded randomized programs and two rejection checks. This enables nested standalone blocks, sibling block name reuse, and rejects out-of-scope references and duplicate names within a block. No benchmark or output semantics were changed.

## Verification executed
`gcc -std=c11 -O2 -Wall -Wextra -Werror axiomc.c -o axiomc`: PASS.
New explicit-block suite: 66 checks, including 64 byte-for-byte comparisons against GCC and Clang -O3, and 2 invalid-program rejection checks.
Existing suites rerun successfully: block locals 50; function output 67; early returns 83; function loops 104; function if 124; break/continue 99; else-if 82; mutable locals 67; function locals 76; multidimensional arrays 218 (380 GCC/Clang comparisons). The first combined regression command timed out while running break/continue, so that and subsequent suites were rerun separately and passed. Other historical suites remain preserved but were not rerun; full regression certification is not claimed.

## Official benchmark and performance
`git ls-remote https://github.com/MatthiasJReisinger/PolyBenchC-4.2.1.git HEAD` failed: `Could not resolve host: github.com`. Required official commit: `3e872547cef7e5c9909422ef1e6af03cf4e56072`. No official PolyBench run, performance timing, optimized-C performance baseline, or independently hand-optimized assembly comparison. No new custom Xorshift timing. No speed advantage established.

## Next work
Implement ABI-safe array parameters, decimal f64 output, complete full historical regression, and obtain official unmodified upstream sources before verified randomized performance trials. No language can universally beat ideal machine code for the same work on the same hardware.
