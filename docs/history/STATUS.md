# Axiom v0.9 — bounded typed-functions iteration (2026-11-04)

## Implementation

Starting from the v0.8 source (which contains v0.7 multidimensional arrays plus explicit u32/f64 conversions), added **restricted native typed scalar functions**:

```
fn twice(x: u32) -> u32 { return x + x; }
fn sq(x: f64) -> f64 { return x * x; }
print twice(21);
```

Functions must be declared before top-level statements, take exactly one scalar parameter, and have a single expression `return`. They may call previously declared functions. They cannot access globals, declare local variables, contain statements/loops, or take array parameters. These limitations are deliberate and should not be mistaken for full PolyBench readiness.

Generated machine code uses real x86-64 `call`/`ret` instructions, per-invocation RBP stack frames, SysV AMD64 scalar parameter/return registers (EDI/EAX for u32, XMM0 for f64), 16-byte stack alignment at call sites, and preservation of main's home registers across calls. Call arguments and returns are statically type checked. Fixed a constant-folding recursion issue for parameter and call expression nodes during development.

## Verified results

- Compiler: GCC `-std=c11 -O2 -Wall -Wextra -Werror` **passed**.
- Existing shell compiler tests: **passed**.
- v0.2 differential tests: **570 passed**, after recovering the original baseline compiler source from the v0.7 archive.
- Integer array tests: **191 passed**.
- Scalar f64 tests: **137 passed**.
- f64 array tests: **114 passed**.
- Multidimensional array tests: **218 passed**, including **380 GCC/Clang output comparisons**.
- Explicit conversion tests: **14 passed**.
- New typed function tests: **124 passed** (120 runtime cases, four rejection cases).
- New typed-function optimized C comparisons: **72 passed** (36 inputs × GCC/Clang).

All results above were executed in this iteration. Test categories are reported separately rather than asserting a new aggregate that might double-count cases.

## Official PolyBench/C 4.2.1 beta

Pinned upstream commit: `3e872547cef7e5c9909422ef1e6af03cf4e56072`.

Attempted `git ls-remote https://github.com/MatthiasJReisinger/PolyBenchC-4.2.1.git HEAD`; failed with `Could not resolve host: github.com` in the execution container. No official source checkout, no official PolyBench output parity, **zero official kernel timings**, and no C-versus-Axiom speedup result. Do not substitute custom Xorshift results for official benchmarks.

## Performance

No new timing experiment was performed. The existing Xorshift program compiles, but its binary differs from v0.8 because the new compiler inserts a five-byte jump over the function-definition section; no performance inference is made. No claim of being faster than optimized C.

## Next engineering blocker

Implement general typed functions with multiple arguments, local variable scopes, loops and array parameters/references, preserving stack isolation and SysV calling conventions. Add f64 output and complete numerical semantics. Then fetch the original pinned official PolyBench sources and validate output parity before any timing.
