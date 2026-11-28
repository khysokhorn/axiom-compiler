# Architecture snapshot

- **Frontend:** Parses a limited statically typed Axiom syntax from `.ax` files.
- **Native code generation:** `axiomc.c` emits Linux x86-64 ELF files with CPU instruction bytes, without invoking GCC/LLVM for Axiom input.
- **Compiler bootstrap:** `axiomc.c` itself is compiled by an existing C compiler.
- **Supervisor policy:** The compiler checks requested capabilities such as CLI arguments and stdout. This is not yet isolation for untrusted code.
- **Tests:** Correctness and GCC/Clang differential comparisons under `tests/`.
- **Benchmarks:** `official/run_polybench.py` is a wrapper around the original upstream PolyBench/C C sources (not a benchmarking implementation authored by this project).

The planned AI-agent supervisor workflow remains largely a design goal, not a production security system.
