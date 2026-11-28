# Axiom v0.11 bounded iteration — 2026-11-06

Starting from the actual v0.10 source archive, added **two-argument u32 functions** using the System V AMD64 `edi` and `esi` argument registers. Existing zero-argument functions and single-argument u32/f64 functions are preserved. The parser rejects duplicate parameter names, unsupported two-argument f64 signatures, wrong argument counts and wrong argument types. Native code stores parameters at [rbp-8] and [rbp-16]; call-site evaluation saves the first argument on the stack while evaluating the second, then restores it into `edi` and places the second in `esi`. The existing call-site alignment code is retained.

## Verification actually performed

- `gcc -std=c11 -O2 -Wall -Wextra -Werror axiomc.c -o axiomc -lm`: PASS.
- `python tests_two_args.py`: 63 PASS, including 60 output comparisons to independently compiled GCC -O3 C programs, 3 negative cases.
- `python tests_zero_arg.py`: 42 PASS.
- `python tests_functions.py`: 124 PASS.
- `python test_casts.py`: 14 PASS.
- **Total checks in this run: 243.** Full historical differential, array and multidimensional suites were not rerun. No complete regression claim.

## Performance / official benchmark

No execution timing experiment was performed in this iteration; there are no new performance results or confidence intervals. Prior Xorshift measurements are custom and not independent PolyBench results. Official upstream retrieval attempt: `git ls-remote https://github.com/MatthiasJReisinger/PolyBenchC-4.2.1.git HEAD` failed: `Could not resolve host: github.com`. Required upstream commit: `3e872547cef7e5c9909422ef1e6af03cf4e56072`. Zero official kernels compiled or benchmarked. No faster-than-C claim is supported.

## Next blockers

Add mixed-type/more-than-two function parameters, locals and loops in functions, array arguments, floating-point output, complete regression tests, and obtain original pinned upstream PolyBench sources. Never substitute recreated kernels for official benchmarks.
