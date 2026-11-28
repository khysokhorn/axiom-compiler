#!/usr/bin/env python3
"""Run UNMODIFIED public PolyBench/C 4.2.1 programs with their own timers.

This is a benchmark *runner*, not a new benchmark. It never interprets
Axiom results as comparable without equivalent benchmark implementations.
"""
import argparse
import csv
import hashlib
import math
import platform
import json
import os
import random
from pathlib import Path
import re
import shutil
import statistics
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent.parent
PIN = "3e872547cef7e5c9909422ef1e6af03cf4e56072"
URL = "https://github.com/MatthiasJReisinger/PolyBenchC-4.2.1.git"


def call(cmd, cwd=None, timeout=300, check=True):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                          timeout=timeout, check=check)


def prepare(root, fetch):
    if not root.exists() and fetch:
        root.parent.mkdir(parents=True, exist_ok=True)
        print(f"Downloading external benchmark suite (not authored by this project): {URL}")
        try:
            call(["git", "clone", "--quiet", URL, str(root)], timeout=180)
        except subprocess.CalledProcessError as exc:
            raise RuntimeError("Could not retrieve the pinned official benchmark checkout: " +
                               (exc.stderr or str(exc)).strip()) from exc
    if not (root / ".git").exists():
        raise RuntimeError("Official PolyBench/C checkout is missing. Run with --fetch on a machine with Internet, or pass --source to an existing checkout.")
    rev = call(["git", "rev-parse", "HEAD"], cwd=root).stdout.strip()
    if rev != PIN:
        if not fetch:
            raise RuntimeError(f"Revision {rev} != pinned {PIN}. Check out the pinned revision first or use --fetch.")
        call(["git", "fetch", "--quiet", "origin", PIN], cwd=root, timeout=180)
        call(["git", "checkout", "--quiet", PIN], cwd=root)
    # Refuse changes to tracked benchmark code. This protects the original workload.
    dirty = call(["git", "status", "--porcelain", "--untracked-files=no"], cwd=root).stdout.strip()
    if dirty:
        raise RuntimeError("Official benchmark files have changed. Restore the pristine pinned checkout before benchmarking.")
    return root


def paired_median_ratio_ci(numerator, denominator, seed=20261123, draws=4000):
    """Round-paired bootstrap, descriptive only; no independence claim."""
    if len(numerator) != len(denominator) or len(numerator) < 5:
        raise ValueError("At least five paired rounds are required")
    if any(not math.isfinite(x) or x <= 0 for x in numerator + denominator):
        raise ValueError("Paired timings must be positive and finite")
    ratios = [a / b for a, b in zip(numerator, denominator)]
    rng = random.Random(seed)
    boot = sorted(statistics.median(rng.choices(ratios, k=len(ratios)))
                  for _ in range(draws))
    return {"median_ratio": statistics.median(ratios),
            "bootstrap_95pct_ratio": [boot[int(draws * 0.025)], boot[int(draws * 0.975) - 1]],
            "method": "round-paired median ratio percentile bootstrap",
            "interpretation": "descriptive C-to-C comparison; not an Axiom speedup"}


def run_suite(src, output, compilers, runs, maximum, timeout, warmups):
    items = [x.strip() for x in (src / "utilities" / "benchmark_list").read_text().splitlines() if x.strip() and not x.startswith("#")]
    results = []
    build = output / "native"
    build.mkdir(parents=True, exist_ok=True)
    rng = random.Random(20261102)
    for rel in items[:maximum or len(items)]:
        original = src / rel
        if not original.is_file():
            raise RuntimeError(f"Invalid official manifest path: {rel}")
        executables = {}
        for compiler in compilers:
            exe = build / f"{compiler}_{original.stem}"
            cmd = [compiler, "-O3", "-std=c99", "-I", str(src / "utilities"),
                   "-I", str(original.parent), str(original),
                   str(src / "utilities/polybench.c"),
                   "-DPOLYBENCH_TIME", "-DPOLYBENCH_DUMP_ARRAYS", "-lm", "-o", str(exe)]
            try:
                call(cmd, timeout=timeout)
            except (FileNotFoundError, subprocess.CalledProcessError) as exc:
                err = getattr(exc, "stderr", "") or str(exc)
                raise RuntimeError(f"Official C build failed for {rel} ({compiler}): {err[:1000]}") from exc
            executables[compiler] = exe
        reference_outputs = {}
        # Warm up each executable without recording timings. This does not
        # modify upstream PolyBench source or its built-in kernel timer.
        for _ in range(warmups):
            order = list(compilers)
            rng.shuffle(order)
            for compiler in order:
                try:
                    warm = call([str(executables[compiler])], timeout=timeout)
                except subprocess.CalledProcessError as exc:
                    raise RuntimeError(f"Warmup failed: {rel} ({compiler}): {exc.stderr[:1000]}") from exc
                if len(warm.stdout.strip().split()) != 1:
                    raise RuntimeError(f"Invalid warmup timing format for {rel} ({compiler})")
                try:
                    warm_seconds = float(warm.stdout.strip())
                except ValueError as exc:
                    raise RuntimeError(f"Non-numeric warmup timing for {rel} ({compiler})") from exc
                if not math.isfinite(warm_seconds) or warm_seconds < 0:
                    raise RuntimeError(f"Invalid warmup timing for {rel} ({compiler})")
                if compiler in reference_outputs and reference_outputs[compiler] != warm.stderr:
                    raise RuntimeError(f"Warmup output mismatch for {rel} ({compiler})")
                reference_outputs[compiler] = warm.stderr
        samples = {cc: [] for cc in compilers}
        hashes = {cc: [] for cc in compilers}
        # Randomize compiler execution order for each measurement round while
        # leaving the upstream source, dataset and kernel timing untouched.
        for _ in range(runs):
            order = list(compilers)
            rng.shuffle(order)
            for compiler in order:
                try:
                    p = call([str(executables[compiler])], timeout=timeout)
                except subprocess.CalledProcessError as exc:
                    raise RuntimeError(f"Official program failed: {rel} ({compiler}): {exc.stderr[:1000]}") from exc
                tokens = p.stdout.strip().split()
                if len(tokens) != 1:
                    raise RuntimeError(f"Unexpected official timing format for {rel}: {p.stdout[:400]!r}")
                seconds = float(tokens[0])
                if not math.isfinite(seconds) or seconds < 0:
                    raise RuntimeError(f"Invalid timing: {seconds}")
                if p.stderr != reference_outputs[compiler]:
                    raise RuntimeError(f"Measured output differs from warmup for {rel} ({compiler})")
                samples[compiler].append(seconds)
                hashes[compiler].append(hashlib.sha256(p.stderr.encode()).hexdigest())
        if len({reference_outputs[cc] for cc in compilers}) != 1:
            raise RuntimeError(f"Different observable outputs between C compilers for {rel}")
        for compiler in compilers:
            if len(set(hashes[compiler])) != 1:
                raise RuntimeError(f"Different output hashes across repeated trials for {rel} ({compiler})")
            vals = samples[compiler]
            # Percentile bootstrap for the median; descriptive only and not
            # a claim of statistical independence or an Axiom speedup.
            bootstrap_rng = random.Random(20261102 + len(results))
            boot = sorted(statistics.median(bootstrap_rng.choices(vals, k=len(vals)))
                          for _ in range(4000))
            item = {"kernel": rel, "compiler": compiler, "data_set": "STANDARD_DATASET",
                    "repetitions": runs, "median_kernel_seconds": statistics.median(vals),
                    "stddev_kernel_seconds": statistics.stdev(vals),
                    "median_bootstrap_95pct_seconds": [boot[100], boot[3899]],
                    "output_sha256": hashes[compiler][0], "samples_seconds": vals,
                    "verified_original_revision": PIN,
                    "randomized_compiler_order": True, "order_seed": 20261102, "warmup_rounds": warmups}
            results.append(item)
            print(f"{compiler:5} {rel:58} median={statistics.median(vals):.6f}s")
    by_kernel = {}
    for item in results:
        by_kernel.setdefault(item["kernel"], []).append(item)
    for rel, group in by_kernel.items():
        if len({x["output_sha256"] for x in group}) != 1:
            raise RuntimeError(f"Mismatch between C compilers on {rel}; cannot report fair baseline.")
    comparisons = []
    if "gcc" in compilers and "clang" in compilers:
        for rel, group in by_kernel.items():
            pair = {entry["compiler"]: entry for entry in group}
            comparison = paired_median_ratio_ci(pair["gcc"]["samples_seconds"],
                                                pair["clang"]["samples_seconds"])
            comparisons.append({"kernel": rel, "numerator": "gcc", "denominator": "clang", **comparison})
    return results, len(items), comparisons


def main():
    ap = argparse.ArgumentParser(description="Official PolyBench/C benchmark: original source, built-in timing and output validation")
    ap.add_argument("--source", type=Path, default=ROOT / "third_party" / "PolyBenchC-4.2.1")
    ap.add_argument("--fetch", action="store_true", help="Download and pin the official public repository")
    ap.add_argument("--runs", type=int, default=9)
    ap.add_argument("--warmups", type=int, default=2)
    ap.add_argument("--compilers", nargs="+", choices=["gcc", "clang"], default=["gcc", "clang"])
    ap.add_argument("--max-kernels", type=int, default=0, help="For debugging only; official eligibility requires all kernels")
    ap.add_argument("--timeout", type=int, default=240)
    args = ap.parse_args()
    output = ROOT / "reports"
    output.mkdir(parents=True, exist_ok=True)
    report = {"suite": "PolyBench/C 4.2.1 beta", "source": URL, "pinned_sha": PIN,
              "status": "NOT_RUN", "axiom_status": "UNSUPPORTED", "axiom_speedup": None,
              "notes": ["Axiom has typed scalar native functions and bounded arrays, but still lacks decimal f64 output and full C/PolyBench semantics; official Axiom workloads remain unsupported.",
                        "Do not quote any performance ratio until Axiom implementation has verified equivalent results and matched kernel-only timing."]}
    try:
        if args.warmups < 1:
            raise RuntimeError("Require at least one warmup per compiler/kernel")
        if args.runs < 5:
            raise RuntimeError("Require at least five measured runs for each kernel")
        src = prepare(args.source.resolve(), args.fetch)
        results, kernel_count, comparisons = run_suite(src, output, args.compilers, args.runs, args.max_kernels, args.timeout, args.warmups)
        with (output / "official_c_raw.csv").open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["kernel", "compiler", "sample", "kernel_seconds", "output_sha256"])
            for entry in results:
                for i, secs in enumerate(entry["samples_seconds"], 1):
                    w.writerow([entry["kernel"], entry["compiler"], i, secs, entry["output_sha256"]])
        report["status"] = "C_BASELINE_VERIFIED" if len(results) == kernel_count * len(args.compilers) else "PARTIAL_C_BASELINE"
        report["official_kernel_count"] = kernel_count
        report["measured_kernel_count"] = len(results) // len(args.compilers)
        report["results"] = results
        report["c_baseline_paired_comparisons"] = comparisons
        report["environment"] = {"platform": platform.platform(),
                                 "machine": platform.machine(),
                                 "python": platform.python_version(),
                                 "compilers": {cc: call([cc, "--version"]).stdout.splitlines()[0]
                                               for cc in args.compilers},
                                 "cpu_model": next((line.split(":", 1)[1].strip()
                                                    for line in Path("/proc/cpuinfo").read_text().splitlines()
                                                    if line.startswith("model name")), "unknown")
                                               if Path("/proc/cpuinfo").exists() else "unknown"}
        print("C baseline collected. Axiom is NOT YET ELIGIBLE for a speedup comparison.")
    except Exception as exc:
        report["status"] = "BLOCKED"
        report["reason"] = str(exc)
        print(f"BLOCKED: {exc}", file=sys.stderr)
    (output / "status.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"Saved: {output / 'status.json'}")
    return 0 if report["status"] == "C_BASELINE_VERIFIED" else 2


if __name__ == "__main__":
    sys.exit(main())
