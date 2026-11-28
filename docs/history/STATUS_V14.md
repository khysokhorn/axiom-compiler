# Axiom v0.14 bounded iteration — 2026-11-09

Base: v0.13 source from `axiom_v13_mixed_functions_iteration.zip` (superset of verified v0.7). This is a bounded addition, not full decimal f64 formatting or official benchmark support.

## Actual source changes
- Added `print_bits <f64 expression>;` as exact IEEE-754 binary64 hexadecimal output (`0x` + 16 hex digits + newline). The native emitter transfers xmm0 to a general register and uses directly encoded x86-64 integer instructions plus Linux `write`; no C runtime or textual assembly is emitted for Axiom programs.
- Enforced f64 type checking and the existing supervisor stdout capability for `print_bits`.
- Added `tests_print_bits.py` for deterministic numerical differential tests and negative cases.
- This is a diagnostic output primitive, **not decimal f64 print**. General function-local variables/loops/array parameters remain unsupported.

## Actual verification
- `gcc -std=c11 -O2 -Wall -Wextra -Werror -o axiomc axiomc.c`: PASS.
- `tests_print_bits.py`: 107 floating values (including -0.0, small/large magnitudes) matched GCC -O3 and Clang -O3 bitwise output: 214 comparisons; three negative cases rejected.
- `tests_mixed_args.py`: 82 PASS.
- `tests_two_args.py`: 62 PASS.
- `tests_two_f64_args.py`: 161 PASS.
- `tests_functions.py`: 124 PASS.
- `test_casts.py`: 14 PASS.
- `tests_multidim.py`: started but did not finish within 200-second execution limit; **not certified in this run**.
- Other historical regression suites were not rerun; prior results cannot be counted as v0.14 checks.

## Performance / official benchmark
- No timing trials collected this iteration; no speed claim.
- Official PolyBench/C 4.2.1 beta pinned revision `3e872547cef7e5c9909422ef1e6af03cf4e56072` could not be retrieved: `git ls-remote` returned `Could not resolve host: github.com` (see `../upstream_attempt.log`). No official kernels compiled or timed; no output parity verified. No official benchmark sources were recreated or altered.
- Earlier Xorshift32 results are custom regression measurements only and do not establish a speedup.

## Next blocker
Obtain original pinned official sources; implement typed function-local variables and loops, array arguments, and decimal f64 output. Re-run complete multidimensional regression and all historical tests. Only after equivalent official workloads pass output verification should randomized same-hardware repeated GCC/Clang/Axiom timing and uncertainty be reported.
