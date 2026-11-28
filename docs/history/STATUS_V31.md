# Axiom v0.31 — 2026-11-27
Baseline: v0.30 writable array parameters ZIP, integrity checked; rebuilt and mutation suite passed before changes.

Compiler: fixed-shape rank 1–3 array parameters for u32 and f64; exact rank and axis matching for calls and forwarding; shared row-major checked offset generator for ordinary arrays and parameter reads/writes. Each axis is checked separately, and partial offsets survive nested calls. Parameter shape products are limited to existing storage capacity. Existing tests preserved.

Verification: strict make -B all passed; new tests_fn_multidim_params.py passed two GCC/Clang -O3 bytewise comparisons (four outputs each), eight compile rejections and four runtime bounds rejections. Existing array parameter tests passed two comparisons (six outputs each), four compile rejections and one bounds rejection; mutation tests passed two comparisons (eight outputs each), five compile rejections and one bounds rejection. Function output 67, multidimensional arrays 218 (380 GCC/Clang comparisons), early returns 83, break/continue 99, statistics 4 and runner validation 6 passed. Full historical suite not rerun.

Official runner attempted --fetch --runs 5; exit 2, DNS could not resolve github.com. Pinned SHA 3e872547cef7e5c9909422ef1e6af03cf4e56072. No official timings, no assembly baseline, no speedup claim. Xorshift rebuilt only. Runner status note corrected to reflect array parameter support. Synthetic runner test timings are not benchmark evidence.

Next: decimal f64 formatting, larger/dynamic array storage and more general function signatures, remaining regressions, pinned upstream retrieval and equivalent kernel-only timing. Require randomized warmups and repeated independent sessions, output equality, variance and confidence intervals excluding parity before claiming a win. No language can universally outperform ideal machine code on identical hardware.
