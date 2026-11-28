# Axiom v0.21 — typed early return in nested function blocks (2026-11-16)

## Provenance
Continued from the newest available `axiom_v20_break_continue_iteration.zip` archive. Preserved the full source/test archive; only `axiomc.c`, two legacy tests, and one new test changed, plus this report. Original v0.7 archive was not present, but v0.20 incorporates its subsequent workstream.

## Real implementation
`axiomc.c`: allow typed early `return expression;` in nested `if`, `else if`, `else`, and `while` function blocks. Enforce function result type; emit expression into the System V AMD64 return register (EAX or XMM0) and `leave; ret` to restore the current stack frame. Existing mandatory trailing return remains; top-level function returns are still limited to the trailing position. No array parameters or decimal f64 formatter were implemented.

`tests_fn_early_return.py`: 40 seeded randomized nested-return programs compared byte-for-byte against GCC -O3 and Clang -O3 on the same machine (80 comparisons), plus three type-invalid rejection checks. A separate f64 early return smoke test produced IEEE-754 0x400c000000000000 (3.5).

`tests_fn_if.py` and `tests_fn_while.py`: changed one old negative test each that rejected nested returns (now legal) into an equivalent invalid return-type test. Historical tests retained, not silently deleted.

## Verification actually run
- `gcc -std=c11 -O2 -Wall -Wextra -Werror -o axiomc axiomc.c`: PASS.
- New early returns: 83 checks PASS (80 GCC/Clang comparisons, 3 rejections).
- Existing conditional: 124 PASS; while: 104 PASS; break/continue: 99 PASS; else-if: 82 PASS.
- Mutable locals: 67 PASS; local declarations: 76 PASS; mixed args: 82 PASS; two u32 args: 62 PASS; two f64 args: 161 PASS; zero args: 42 PASS; print_bits: 214 GCC/Clang comparisons + 3 rejections PASS.
- Multidimensional regression started but timed out before completion in this run; no claim of v0.21 full regression certification. Historical 218 cases passed in v0.20, not reconfirmed here.

## Performance / upstream
No timings collected; no speed advantage established. `git ls-remote https://github.com/MatthiasJReisinger/PolyBenchC-4.2.1.git HEAD` failed exactly: `fatal: unable to access 'https://github.com/MatthiasJReisinger/PolyBenchC-4.2.1.git/': Could not resolve host: github.com`. The unmodified official pinned commit `3e872547cef7e5c9909422ef1e6af03cf4e56072` was unavailable. No official PolyBench or independent hand-optimized assembly results; historical custom Xorshift is separate.

## Next
Complete the v0.21 multidimensional regression, add ABI-safe array parameters and decimal f64 output, obtain official pinned upstream sources, establish output parity before statistically controlled timing. No compiler can universally beat ideal machine code on identical hardware.
