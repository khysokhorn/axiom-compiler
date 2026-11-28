# Axiom v0.15 bounded iteration — 2026-11-10

Base: extracted `axiom_v14_print_bits_iteration.zip` (v0.7 functionality inherited); **not** a fresh full regression certification of v0.7.

## Actual compiler modifications
- Added immutable, typed, function-local `let` declarations (up to 8 per function) before the function's final `return`.
- Added `N_LOCAL` expression references and direct native loads/stores for `u32` and `f64` at independent rbp-relative slots (-24, -32, ... -80).
- Increased function stack reservation to 80 bytes (16-byte aligned); argument slots remain -8/-16; functions retain native SysV scalar call ABI.
- Reject duplicate locals, shadowing parameters, mismatched initializer types, and read-before-declaration.
- This is NOT function-local mutation or loops. Main-program variables remain inaccessible in functions.

## Verification actually performed
- Strict GCC rebuild: `gcc -std=c11 -O2 -Wall -Wextra -Werror -o axiomc axiomc.c` PASS.
- New `tests_fn_locals.py`: 76 PASS (72 output comparisons against GCC/Clang -O3; 4 invalid-source rejections).
- Existing `tests_functions.py`: 124 PASS.
- `tests_mixed_args.py`: 82 PASS.
- `test_casts.py`: 14 PASS.
- `tests_zero_arg.py`: 42 PASS.
- `tests_two_args.py`: 62 PASS.
- `tests_two_f64_args.py`: 161 PASS.
- `tests_print_bits.py`: 214 GCC/Clang comparisons + 3 rejection checks PASS.
- `tests_differential.py`: 570 PASS.
- `tests_arrays.py`: 191 PASS.
- `tests_f64.py`: 137 PASS.
- `tests_f64_arrays.py`: 114 PASS.
- `tests_multidim.py`: **interrupted by execution timeout; no pass claim**.
- New local f64 values were compared using exact IEEE-754 output bits; integer cases matched GCC and Clang outputs.

## Official benchmarks and performance
- `git ls-remote https://github.com/MatthiasJReisinger/PolyBenchC-4.2.1.git HEAD` failed: `fatal: unable to access 'https://github.com/MatthiasJReisinger/PolyBenchC-4.2.1.git/': Could not resolve host: github.com`.
- Required official commit `3e872547cef7e5c9909422ef1e6af03cf4e56072` was NOT retrieved or verified. No official source or kernel was executed. No performance timings were collected this iteration.
- Historical custom Xorshift is not an official benchmark, and its earlier measurements do not establish a speed advantage.

## Next blocker
- Finish multidimensional regression; implement function-local mutable statements/loops, array arguments and required numerical semantics; obtain exact upstream official sources; verify output parity with optimized GCC and Clang before randomized repeated official timing with variance and confidence intervals.
