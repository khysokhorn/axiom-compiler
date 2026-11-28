# Axiom v0.18 — bounded verified function-conditional iteration (2026-11-13)

## Provenance
Unpacked `/mnt/data/axiom_v17_function_loops_iteration.zip`, the newest mounted compiler archive. The v0.7 original archive is not mounted, so no unsupported claim of direct rebasing on it. The v0.17 source and historical tests are preserved.

## Actual source changes
- `axiomc.c`: added recursive function-local `if u32_expression { statements } else { statements }` and optional `else`, supporting nesting inside existing function-local while loops. Native x86-64 emission uses `test eax,eax`, conditional near jump, and patched branch-end jumps; retains rbp-relative local slots and existing System V AMD64 function prologue/epilogue.
- `tests_fn_if.py`: added 60 deterministic randomized custom correctness programs with nested branches inside loops, compared byte-for-byte against GCC and Clang `-O3` on this host; four malformed/type-invalid programs rejected.
- Existing restrictions remain: functions require a trailing return, no early returns, no branch-local declarations, no array arguments, no decimal f64 formatting. This is not a general C-compatible compiler.

## Verification executed
- `gcc -std=c11 -O2 -Wall -Wextra -Werror -o axiomc axiomc.c`: PASS.
- `python tests_fn_if.py`: 124 checks (120 GCC/Clang `-O3` output comparisons, 4 invalid-source rejections): PASS.
- `python tests_fn_while.py`: 104 checks: PASS.
- `python tests_fn_mutation.py`: 67 checks: PASS.
- `python tests_fn_locals.py`: 76 checks: PASS.
- `python tests_mixed_args.py`: 82 checks: PASS.
- `python tests_multidim.py`: 218 cases, including 380 GCC/Clang comparisons: PASS. First attempt was interrupted by overall tool timeout; second attempt finished successfully.
- `python tests_two_args.py`: 62 checks: PASS.
- `python tests_two_f64_args.py`: 161 checks: PASS.
- `python tests_print_bits.py`: 107 values compared to GCC and Clang (214 output comparisons), 3 invalid-source rejections: PASS.
- Not every historical script was rerun. Counts are script-specific and may overlap; not a claim of independent benchmark workloads.

## Official benchmark / performance
`git ls-remote https://github.com/MatthiasJReisinger/PolyBenchC-4.2.1.git HEAD` failed: `fatal: unable to access 'https://github.com/MatthiasJReisinger/PolyBenchC-4.2.1.git/': Could not resolve host: github.com`.
Pinned commit `3e872547cef7e5c9909422ef1e6af03cf4e56072` could not be fetched or verified. No official PolyBench sources modified, benchmarked, translated, executed or timed. No performance measurements were collected, and no comparison with expert hand-written assembly was made. Historical custom Xorshift is not official PolyBench and does not establish a speed advantage.

## Next
Implement array parameters with ABI-safe representation, branch-local declarations/early returns as needed, decimal f64 output, improve native codegen and add sanitizer/fuzz regression. Obtain exact upstream PolyBench source and verify parity before any timed randomized repeated comparison with confidence intervals. No compiler can universally outperform optimal assembly/machine code on identical hardware.
