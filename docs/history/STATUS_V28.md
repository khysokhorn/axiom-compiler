# Axiom v0.28 — 2026-11-23

Baseline: verified v0.27 archive, extracted and preserved (all original source and tests retained).

## Source changes
- `official/run_polybench.py`: added round-paired GCC/Clang median timing ratio and seeded percentile-bootstrap 95% descriptive intervals, clearly labeled C-to-C (never Axiom performance); report OS, CPU model and compiler versions for provenance. The original PolyBench/C sources, datasets and kernel timers are not modified.
- `official/test_paired_statistics.py`: four deterministic synthetic unit tests, explicitly not benchmark evidence.
- `official/test_runner_validation.py`: updated unpacking for new runner return signature, preserving six preexisting scenarios.

## Concrete verification
- `python -m py_compile official/*.py`: passed.
- `python official/test_paired_statistics.py`: four tests passed.
- `python official/test_runner_validation.py`: six scenarios passed (mocked; not real benchmark runs).
- `make -s`: passed.
- `python tests_fn_output.py`: 67 checks passed.
- `python tests_fn_explicit_blocks.py`: 66 checks passed.
- `python tests_multidim.py`: 218 checks passed, including 380 GCC/Clang output comparisons.
- `python tests_fn_early_return.py`: 83 checks passed.
- Full historical regression suite not run. No detected regression in executed tests.

## Benchmark evidence and blockers
- Attempted `python official/run_polybench.py --fetch --runs 5` for unmodified PolyBench/C 4.2.1 beta pinned to `3e872547cef7e5c9909422ef1e6af03cf4e56072`.
- BLOCKED: `Could not resolve host: github.com`. `reports/status.json` records blocked status.
- No original kernels executed; no official GCC/Clang timings or Axiom-vs-C/assembly results. Synthetic unit-test timing values are not measurements.
- No independently sourced hand-optimized assembly baseline found or tested. No claimed performance win.
- Array parameters and decimal f64 output remain unimplemented; no compiler language feature added this iteration.
- Paired bootstrap intervals are descriptive and do not guarantee independent observations; require independent sessions and hardware controls before inferential speedup claims.

## Next priorities
1. ABI-safe array parameters and decimal f64 output; complete historical regressions.
2. Obtain pristine pinned PolyBench/C checkout; compare identical outputs with original algorithms and timing conventions.
3. Run optimized GCC/Clang and separately identified genuine hand-tuned assembly, with warmup, randomized repeated order, independent sessions, variance and confidence intervals.
4. Universal superiority over ideal assembly is impossible; target specified workloads with fair equivalent implementations.
