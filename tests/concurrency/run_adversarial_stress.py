#!/usr/bin/env python3
"""
Adversarial Stress Test Suite for NTH Concurrency Engine (M5)
Challenger 1 Empirical Verification Harness
Tests MPMC contention, buffer wrap, channel close, Barrier/WaitGroup scaling under load.
"""

import os
import sys
import time
import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
COMPILER = REPO_ROOT / "nth"
BIN_DIR = REPO_ROOT / "tests" / "concurrency" / ".stress_bin"
BIN_DIR.mkdir(parents=True, exist_ok=True)

STRESS_TESTS = [
    {
        "name": "stress_mpmc_channel",
        "file": REPO_ROOT / "tests" / "concurrency" / "stress_mpmc_channel.nth",
        "expect_stdout": "[PASS] stress_mpmc_channel verified successfully",
        "repeat": 3,
    },
    {
        "name": "stress_buffer_wrap",
        "file": REPO_ROOT / "tests" / "concurrency" / "stress_buffer_wrap.nth",
        "expect_stdout": "[PASS] stress_buffer_wrap verified successfully",
        "repeat": 3,
    },
    {
        "name": "stress_channel_close",
        "file": REPO_ROOT / "tests" / "concurrency" / "stress_channel_close.nth",
        "expect_stdout": "[PASS] stress_channel_close verified successfully",
        "repeat": 3,
    },
    {
        "name": "stress_barrier_multigen",
        "file": REPO_ROOT / "tests" / "concurrency" / "stress_barrier_multigen.nth",
        "expect_stdout": "[PASS] stress_barrier_multigen verified successfully",
        "repeat": 3,
    },
    {
        "name": "stress_waitgroup_scaling",
        "file": REPO_ROOT / "tests" / "concurrency" / "stress_waitgroup_scaling.nth",
        "expect_stdout": "[PASS] stress_waitgroup_scaling verified successfully",
        "repeat": 3,
    },
    {
        "name": "test_channel_edge_cases",
        "file": REPO_ROOT / "tests" / "concurrency" / "test_channel_edge_cases.nth",
        "expect_stdout": "[PASS] test_channel_edge_cases verified successfully",
        "repeat": 2,
    },
]

def run_stress_test(test):
    test_name = test["name"]
    source_file = test["file"]
    expect_str = test["expect_stdout"]
    repeats = test.get("repeat", 1)
    
    out_bin = BIN_DIR / f"{test_name}.bin"
    if out_bin.exists():
        try:
            out_bin.unlink()
        except Exception:
            pass

    print(f"--> Building {test_name} ({source_file.name})...", end=" ", flush=True)
    t0 = time.time()
    build_proc = subprocess.run(
        [str(COMPILER), str(source_file), "-o", str(out_bin)],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        timeout=30,
    )
    if build_proc.returncode != 0:
        print(f"BUILD FAILED [{time.time() - t0:.2f}s]")
        print("STDOUT:\n", build_proc.stdout)
        print("STDERR:\n", build_proc.stderr)
        return False
    print(f"OK [{time.time() - t0:.2f}s]")

    for r in range(1, repeats + 1):
        print(f"    [Iteration {r}/{repeats}] Running {test_name}...", end=" ", flush=True)
        t_run = time.time()
        try:
            run_proc = subprocess.run(
                [str(out_bin)],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                timeout=30,
            )
            elapsed = time.time() - t_run
            if run_proc.returncode != 0:
                print(f"FAILED (exit code {run_proc.returncode}) [{elapsed:.2f}s]")
                print("STDOUT:\n", run_proc.stdout)
                print("STDERR:\n", run_proc.stderr)
                return False
            if expect_str not in run_proc.stdout:
                print(f"FAILED (missing expected output: {expect_str}) [{elapsed:.2f}s]")
                print("STDOUT:\n", run_proc.stdout)
                return False
            print(f"PASSED [{elapsed:.2f}s]")
        except subprocess.TimeoutExpired:
            print("FAILED (Timeout > 30s - Deadlock Detected!)")
            return False
        except Exception as e:
            print(f"ERROR: {e}")
            return False

    if out_bin.exists():
        try:
            out_bin.unlink()
        except Exception:
            pass
    return True

def main():
    print("=" * 75)
    print("  NTH CONCURRENCY EMPIRICAL ADVERSARIAL STRESS SUITE (CHALLENGER 1 - M5)")
    print("=" * 75)

    total_suites = len(STRESS_TESTS)
    passed_suites = 0

    t_all_start = time.time()
    for test in STRESS_TESTS:
        if run_stress_test(test):
            passed_suites += 1
        else:
            print(f"[FAIL] Stress test {test['name']} failed!")
            break

    total_time = time.time() - t_all_start
    print("=" * 75)
    print(f"Summary: {passed_suites}/{total_suites} stress suites passed in {total_time:.2f}s")
    print("=" * 75)

    try:
        BIN_DIR.rmdir()
    except Exception:
        pass

    if passed_suites == total_suites:
        print("[ALL PASS] All concurrency stress tests passed empirically with zero defects.")
        sys.exit(0)
    else:
        print("[REJECT] Concurrency stress test failures observed.")
        sys.exit(1)

if __name__ == "__main__":
    main()
