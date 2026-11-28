# Axiom v0.19 — verified else-if chains (2026-11-14)

## Provenance
Unpacked `/mnt/data/axiom_v18_function_conditionals_iteration.zip`, newest mounted archive; preserved its source and historical test files. The original v0.7 archive was not mounted, so this is not a claimed direct v0.7 rebase.

## Actual implementation
`axiomc.c`: refactored function-local `if`/`else` emission into recursive `fn_if_statement` and added `else if` chains, including inside nested while loops. Each guard remains u32-typed and emits its own conditional jump; end jumps are patched to the common chain end. Existing rbp-relative stack frames and System V AMD64 function call ABI are unchanged.
`tests_fn_else_if.py`: 40 seeded randomized programs comparing output bytes against both GCC and Clang `-O3` on this host, plus 2 type-invalid rejection checks. This is custom correctness testing, not a benchmark.

## Verification performed
Strict rebuild: `gcc -std=c11 -O2 -Wall -Wextra -Werror -o axiomc axiomc.c`: PASS.
- New else-if: 82 checks (80 optimized GCC/Clang comparisons + 2 rejections): PASS.
- Existing function if: 124: PASS.
- Function while: 104: PASS.
- Mutation: 67: PASS.
- Function locals: 76: PASS.
- Mixed args: 82: PASS.
- Two u32 args: 62: PASS.
- Two f64 args: 161: PASS.
- Zero args: 42: PASS.
- print_bits: 107 values, 214 comparisons, 3 rejections: PASS.
- Scalar f64: 137: PASS.
- f64 arrays: 114: PASS.
- Integer arrays: 191: PASS.
- Differential: 570: PASS (after compiling preserved v0.2 reference compiler).
- Multidimensional: 218 cases, 380 GCC/Clang comparisons: PASS (rerun with sufficient timeout after earlier combined command timed out).
Counts have different meanings across suites and should not be presented as independent workloads.

## Performance and official benchmark blocker
No timing trials were performed; no performance advantage over optimized C or expert hand-written assembly is established.
Official repository retrieval attempted with `git ls-remote https://github.com/MatthiasJReisinger/PolyBenchC-4.2.1.git HEAD` and failed exactly:
`fatal: unable to access 'https://github.com/MatthiasJReisinger/PolyBenchC-4.2.1.git/': Could not resolve host: github.com`
Thus the pinned commit `3e872547cef7e5c9909422ef1e6af03cf4e56072` was not checked out or run. No official PolyBench result or timing claim. No independent hand-tuned assembly baseline available or tested. Historical custom Xorshift numbers remain separate and are not rerun here.

## Remaining work
Array parameters with safe ABI handling; decimal f64 output; more general local control flow and declarations; optimization. Obtain pristine pinned official PolyBench sources, verify output parity against optimized GCC and Clang before randomized repeated timings and confidence intervals. Compare to an independently sourced credible hand-tuned assembly implementation when one exists for the same workload. Universal superiority over optimal assembly is impossible.
