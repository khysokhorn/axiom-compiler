# Axiom v0.27 — 2026-11-22

Baseline: newest available v0.26 archive, preserved and extended without removing source or historical tests.

## Changes
- `official/run_polybench.py`: validate numeric finite nonnegative warmup timing; require warmup stderr to remain byte-identical across rounds; require measured stderr to match warmup output; require byte-identical GCC/Clang output rather than relying only on hashes. This strengthens detection of nondeterministic or mismatched outputs without modifying the upstream benchmark.
- `official/test_runner_validation.py`: six synthetic runner validation cases (mocked process results, **not benchmark runs**).

## Executed verification
- `make -s`: passed; built native xorshift sample (not timed).
- `python -m py_compile official/run_polybench.py`: passed.
- `python official/test_runner_validation.py`: six cases passed (stable, unstable warmup, NaN, nonnumeric, compiler disagreement, measurement disagreement).
- `python tests_fn_output.py`: 67 passed.
- `python tests_fn_explicit_blocks.py`: 66 passed.
- `python tests_multidim.py`: 218 passed, including 380 optimized C output comparisons.
- Full historical regression suite not run this iteration; no complete certification.

## Independent performance evidence
- Official PolyBench/C 4.2.1 beta requested at commit `3e872547cef7e5c9909422ef1e6af03cf4e56072`; retrieval attempted and blocked: `Could not resolve host: github.com`. Runner report at `reports/status.json` is `BLOCKED`.
- No official PolyBench/C kernels executed, no timing measurements, no verified Axiom/C or assembly performance comparison. Mocked runner validation is not a benchmark.
- Array parameters and decimal f64 output remain missing; no compiler language feature added this iteration.

## Next blockers
1. Implement ABI-safe array parameters and decimal f64 output.
2. Obtain clean original pinned official benchmark checkout and rerun with unchanged source and datasets.
3. Verify output equality, run optimized GCC/Clang with warmups, randomized repeated order, independent runs and confidence intervals; locate independently authored hand-tuned assembly where available.
4. Never infer universal superiority over optimal assembly; no meaningful speedup has yet been established.
