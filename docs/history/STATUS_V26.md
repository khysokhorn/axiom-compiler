# Axiom v0.26 — Official benchmark harness warmups
Date: 2026-11-21

## Baseline
Continued from the newest available v0.25 ZIP, preserving all source and tests. Strict GCC compiler rebuild passed.

## Source changes
Updated `official/run_polybench.py` to execute two randomized-order warmup rounds per compiler/kernel before collecting measured samples; configurable `--warmups` (minimum one). Warmup output timing format and exit status are checked; warmup timings are discarded. Raw measurement count, original upstream algorithms, datasets, flags, and kernel timer remain unchanged. Report records warmup count. Updated stale compiler-capability note. No native compiler code generation change; no array parameter or decimal f64 implementation this iteration.

## Verification actually run
- GCC `-std=c11 -O2 -Wall -Wextra -Werror` rebuild: PASS.
- Python `py_compile` benchmark harness: PASS.
- `tests_fn_explicit_blocks.py`: 66 PASS.
- `tests_print_bits.py`: 110 PASS (107 input values against GCC/Clang; 3 rejections).
- `tests_fn_output.py`: 67 PASS.
- `tests_fn_early_return.py`: 83 PASS.
- `tests_fn_break_continue.py`: 99 PASS.
- `tests_fn_while.py`: 104 PASS.
- `tests_fn_if.py`: 124 PASS.
- `tests_fn_else_if.py`: 82 PASS.
- `tests_fn_block_locals.py`: 50 PASS.
- `tests_multidim.py`: 218 PASS (380 optimized C comparisons).
- Not all historical suites rerun. New warmup path was syntax-checked but could not be exercised against official benchmarks due to DNS failure.

## Benchmark
Attempted `python3 official/run_polybench.py --fetch --max-kernels 1` at pinned commit `3e872547cef7e5c9909422ef1e6af03cf4e56072`. BLOCKED before source checkout: `Could not resolve host: github.com`. `reports/status.json` records blocked state. No C, Axiom, or hand-optimized Assembly timings or speedup claims. Custom Xorshift remains separate.

## Next
Implement ABI-safe array parameters and decimal f64 output, test harness warmups with pinned official sources when network works, and perform full correctness/benchmark certification. No compiler can universally beat optimal machine code on identical hardware.
