# Axiom v0.25 — compact native f64 bit formatter
Date: 2026-11-20

## Baseline and change
Unpacked the newest available verified v0.24 archive. Preserved all source, tests, and historical reports. Changed `axiomc.c`'s native `print_bits` emitter from 16 compile-time-unrolled nibble converters to one compact native runtime loop. The loop rotates the full 64-bit IEEE-754 payload four bits per iteration and writes exactly 16 lowercase hexadecimal digits after `0x`, followed by newline. This is a general code-size optimization, not a change to output semantics or a decimal f64 formatter. No performance advantage is claimed.

## Verification actually executed
- `gcc -std=c11 -O2 -Wall -Wextra -Werror axiomc.c -o axiomc`: PASS.
- `tests_print_bits.py`: PASS, 107 values compared with GCC and Clang -O3 (214 comparisons) and 3 rejection checks.
- `tests_fn_output.py`: PASS, 67 checks including 64 GCC/Clang -O3 comparisons.
- `tests_fn_explicit_blocks.py`: PASS 66.
- `tests_fn_block_locals.py`: PASS 50.
- `tests_fn_early_return.py`: PASS 83.
- `tests_fn_while.py`: PASS 104.
- `tests_fn_if.py`: PASS 124.
- `tests_fn_break_continue.py`: PASS 99.
- `tests_fn_else_if.py`: PASS 82.
- `tests_multidim.py`: interrupted by execution timeout, NOT certified for v0.25.
- Remaining historical tests not rerun; no complete regression certification.

## Benchmark
Pinned official PolyBench/C 4.2.1 beta commit required: `3e872547cef7e5c9909422ef1e6af03cf4e56072`. No official kernels or hand-written assembly benchmarks run, no timings or speedup evidence. Earlier custom Xorshift is not an independent benchmark. Universal superiority over ideal machine code is impossible.

## Next
Complete interrupted regressions, implement ABI-safe array parameters and decimal f64 output, then official pinned PolyBench parity and fair GCC/Clang/credible hand-written assembly repeated randomized comparisons.
