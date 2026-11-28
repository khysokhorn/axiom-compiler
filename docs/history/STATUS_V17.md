# Axiom v0.17 bounded iteration — 2026-11-12

## Provenance
Unpacked the actual available `axiom_v16_mutable_locals_iteration.zip`, which contains `axiom_v09/axiomc.c` and prior tests. The original v0.7 zip was not present in the current runtime; v0.16 is the newest available compiler artifact. Source was not rebased onto a hypothetical archive.

## Source changes
- `axiomc.c`: added `fn_local_statements` to compile typed local assignments and nested `while u32_condition { ... }` inside functions, with runtime guard reevaluation, patched forward exit and backward jumps, and existing rbp-relative local slots. Preserves the existing System V AMD64 function entry/exit and stack alignment. Functions still require a trailing `return` and locals declared before loop bodies. No `break`, `continue`, `if`, or loop-local declarations yet.
- `tests_fn_while.py`: 35 randomized nested integer loop programs, 15 randomized floating-point accumulation loops with exact IEEE-754 output, each compared to GCC and Clang `-O3` on this host; four invalid-source rejection tests. Test algorithms are custom correctness checks, NOT PolyBench benchmarks.

## Executed verification
- `gcc -std=c11 -O2 -Wall -Wextra -Werror -o axiomc axiomc.c`: passed.
- New `tests_fn_while.py`: 104 checks passed (100 GCC/Clang output comparisons, 4 rejection tests).
- `tests_fn_mutation.py`: 67 passed.
- `tests_fn_locals.py`: 76 passed.
- `tests_mixed_args.py`: 82 passed.
- `tests_two_args.py`: 62 passed.
- `tests_two_f64_args.py`: 161 passed.
- `tests_zero_arg.py`: 42 passed.
- `tests_print_bits.py`: 107 exact values matched GCC and Clang (214 output comparisons), plus 3 rejection tests.
- `tests_multidim.py`: 218 cases passed, 380 GCC/Clang output comparisons.
- Other historical tests were not rerun. These are script-reported checks, not independent workloads. No full audit, sanitizer run, or general regression certification.

## Official benchmark status
Attempted `git ls-remote https://github.com/MatthiasJReisinger/PolyBenchC-4.2.1.git HEAD`; failed exactly: `fatal: unable to access 'https://github.com/MatthiasJReisinger/PolyBenchC-4.2.1.git/': Could not resolve host: github.com`.
The official pinned commit `3e872547cef7e5c9909422ef1e6af03cf4e56072` was not fetched or verified. No official source modified, translated, executed, or timed. No new custom performance measurements. No performance advantage over optimized C or hand-tuned assembly established.

## Next work
Function-local conditionals, array parameters, decimal f64 formatting, richer typed signatures, robustness testing, and availability of original official PolyBench source. Only after exact output parity on identical hardware should randomized repeated performance comparisons with confidence intervals begin. No universal advantage over optimal machine code is possible.
