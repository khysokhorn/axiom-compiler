# Axiom v0.20 — function-local break/continue (2026-11-15)

## Provenance
Continued from the newest mounted source archive `axiom_v19_else_if_iteration.zip` (not from an older baseline). The original v0.7 archive was not mounted. All v0.19 source and test files were retained; the v0.19 compiler was modified rather than rewritten.

## Implementation
`axiomc.c`: added a bounded per-nesting-level function-loop context (32 nested loops, up to 1024 breaks per level), with patch lists for forward `break` jumps and direct backward `continue` jumps to the innermost loop guard. Nested `if`/`else if` branches and loops reuse the existing stack frame and scalar ABI. `break`/`continue` outside a function-local loop are rejected. This does not add top-level break/continue, arrays as parameters, or decimal f64 printing.

`tests_fn_break_continue.py`: 48 seeded randomized nested-loop programs compared byte-for-byte against both GCC -O3 and Clang -O3 on this host (96 comparisons), plus 3 invalid-input rejection checks. During test development, initial comparisons revealed a test-generator mismatch between `>` in Axiom and `==` in C; the test generator was corrected to use equivalent `>` conditions, then all 99 checks passed. No compiler output mismatch remains in this suite.

## Verification actually performed
- Strict rebuild: `gcc -std=c11 -O2 -Wall -Wextra -Werror -o axiomc axiomc.c`: PASS.
- New break/continue: 99 checks PASS (96 optimized-C output comparisons, 3 rejection checks).
- Existing else-if: 82 PASS.
- Existing function while: 104 PASS.
- Existing function if: 124 PASS.
- Existing mutable locals: 67 PASS.
- Existing function locals: 76 PASS.
- Existing mixed args: 82 PASS.
- Existing two u32 args: 62 PASS.
- Existing two f64 args: 161 PASS.
- Existing zero args: 42 PASS.
- Existing print_bits: 107 values matched GCC and Clang (214 output comparisons), 3 rejection checks PASS.
- Existing multidimensional: 218 cases PASS, including 380 GCC/Clang output comparisons (separate run after first combined run timed out).
- Other historical test suites were retained but NOT rerun in this iteration. Counts are heterogeneous checks, not independent benchmark workloads.

## Performance and official benchmarks
No performance trials were performed. Attempted `git ls-remote https://github.com/MatthiasJReisinger/PolyBenchC-4.2.1.git HEAD`; it failed:
`fatal: unable to access 'https://github.com/MatthiasJReisinger/PolyBenchC-4.2.1.git/': Could not resolve host: github.com`
The pristine upstream revision `3e872547cef7e5c9909422ef1e6af03cf4e56072` was not checked out or run. Therefore there are NO official PolyBench results, no timing variance or confidence intervals, and no credible independent hand-optimized Assembly comparison. Historical custom Xorshift data is separate and not rerun. No claim of being faster than C or assembly is justified.

## Next work
Array parameters with ABI-safe stack frames, decimal f64 output, robust returns/blocks, and optimizer work. First acquire exact official upstream source, then verify output parity against optimized GCC/Clang before randomized repeated timing trials. Ideal machine code cannot be universally outperformed by a higher-level language on the same hardware.
