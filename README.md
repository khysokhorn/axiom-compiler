# Axiom — experimental native-code compiler

Axiom is an **experimental programming language and native x86-64 Linux compiler**. The compiler (`axiomc`) is currently bootstrapped in C and emits x86-64 machine code directly for Axiom programs. The project explores typed language semantics, machine-code generation, and a future human-supervised AI-native programming workflow.

**Status:** v0.32 development snapshot (November 28, 2026). Not production-ready. No validated independent evidence that Axiom is faster than optimized C or hand-written assembly.

## Quick start

Requirements: Linux x86-64 (or WSL2 x86-64), GCC, make, Python 3. Clang is recommended for differential tests.

```bash
make
./axiomc --policy supervisor.policy xorshift.ax xorshift
./xorshift 10000 123456789
# expected: 3885381284
make smoke
```

Native C compiler source: [`axiomc.c`](axiomc.c). The Axiom program used above: [`xorshift.ax`](xorshift.ax).

## Testing

```bash
make smoke
make test                 # longer historical regression suite
python3 official/test_runner_validation.py
python3 official/test_paired_statistics.py
```

All historical test sources are preserved in the repository root. Some suites generate equivalent C programs and invoke GCC/Clang for output comparisons. They are **correctness checks, not official performance comparisons**. The CI configuration runs smoke and benchmark-runner tests; full regressions can take substantially longer.

## Official independent benchmark

The pinned external benchmark is **PolyBench/C 4.2.1 beta**, SHA `3e872547cef7e5c9909422ef1e6af03cf4e56072`. Upstream: https://github.com/MatthiasJReisinger/PolyBenchC-4.2.1

The original benchmark sources are not vendored or modified here. Run its GCC/Clang C baselines with:

```bash
python3 official/run_polybench.py --fetch
```

**Important:** This runner currently benchmarks the published C kernels, not Axiom equivalents. Axiom doesn't yet execute equivalent complete official PolyBench workloads. Do not report any `Axiom/C` benchmark speedup until output parity and controlled independent timing have been established. Historical custom Xorshift timing is not an independent benchmark.

## Current limitations

- Linux x86-64 only.
- No self-hosting yet: `axiomc.c` uses C for bootstrap.
- Numeric types and functions are limited; decimal `f64` formatting is incomplete.
- The compiler and generated native programs are experimental, not a secure sandbox. Supervisor policy checks at compilation time are **not** a complete security boundary.
- No supported universal performance claim over optimized C or assembly.

For development history and caveats see `docs/history/`.

## License

No license has been selected. Public availability alone does **not** grant a license to redistribute or reuse the source. The repository owner can choose an open-source license before accepting contributions.
