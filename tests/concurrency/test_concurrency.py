#!/usr/bin/env python3
"""
Test Suite: Concurrency & Multi-Core Synchronization Matrix (M5)
Feature: R5 - Multi-Core Concurrency, Thread-Safe Ring-Buffer Channels, Barriers & WaitGroups
"""

import os
import sys
import time
import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
COMPILER = REPO_ROOT / "nth"
BIN_DIR = REPO_ROOT / "tests" / "concurrency" / ".bin"
BIN_DIR.mkdir(parents=True, exist_ok=True)

TESTS = [
    {
        "name": "test_channel_multiworker",
        "file": REPO_ROOT / "tests" / "concurrency" / "test_channel_multiworker.nth",
        "expect_stdout": "[PASS] test_channel_multiworker verified",
    },
    {
        "name": "test_barrier",
        "file": REPO_ROOT / "tests" / "concurrency" / "test_barrier.nth",
        "expect_stdout": "[PASS] test_barrier verified",
    },
    {
        "name": "test_waitgroup",
        "file": REPO_ROOT / "tests" / "concurrency" / "test_waitgroup.nth",
        "expect_stdout": "[PASS] test_waitgroup verified",
    },
    {
        "name": "test_super_channel_regression",
        "file": REPO_ROOT / "tests" / "test_super_channel.nth",
        "expect_stdout": "[SUCCESS] NTH Go-Style CSP Concurrency Channels 100% Verified!",
    },
]

def run_test(test):
    print(f"[RUN] {test['name']} ({test['file'].name})...", end=" ", flush=True)
    t0 = time.time()
    out_bin = BIN_DIR / f"{test['name']}.bin"
    if out_bin.exists():
        try:
            out_bin.unlink()
        except Exception:
            pass

    try:
        # 1. Compile to distinct output binary
        build_proc = subprocess.run(
            [str(COMPILER), str(test["file"]), "-o", str(out_bin)],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            timeout=30,
        )
        if build_proc.returncode != 0:
            elapsed = time.time() - t0
            print(f"BUILD FAILED [{elapsed:.2f}s]")
            print("STDOUT:\n", build_proc.stdout)
            print("STDERR:\n", build_proc.stderr)
            return False

        # 2. Execute compiled binary
        run_proc = subprocess.run(
            [str(out_bin)],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            timeout=30,
        )
        elapsed = time.time() - t0
        if run_proc.returncode != 0:
            print(f"FAILED (exit code {run_proc.returncode}) [{elapsed:.2f}s]")
            print("STDOUT:\n", run_proc.stdout)
            print("STDERR:\n", run_proc.stderr)
            return False
            
        if test["expect_stdout"] not in run_proc.stdout:
            print(f"FAILED (missing expected output: {test['expect_stdout']}) [{elapsed:.2f}s]")
            print("STDOUT:\n", run_proc.stdout)
            return False
            
        print(f"PASSED [{elapsed:.2f}s]")
        return True
    except subprocess.TimeoutExpired:
        print("FAILED (Timeout > 30s - Deadlock Detected!)")
        return False
    except Exception as e:
        print(f"ERROR: {e}")
        return False
    finally:
        if out_bin.exists():
            try:
                out_bin.unlink()
            except Exception:
                pass

def main():
    if not COMPILER.exists():
        print(f"Error: Compiler binary not found at {COMPILER}")
        sys.exit(1)
        
    print("=" * 70)
    print("  NTH CONCURRENCY & MULTI-CORE SYNCHRONIZATION TEST SUITE (M5)")
    print("=" * 70)
    
    passed = 0
    total = len(TESTS)
    
    for t in TESTS:
        if run_test(t):
            passed += 1
            
    print("-" * 70)
    print(f"Results: {passed}/{total} tests passed ({passed/total*100:.1f}%)")
    print("=" * 70)
    
    # Clean up temp bin dir
    try:
        BIN_DIR.rmdir()
    except Exception:
        pass

    if passed == total:
        print("[ALL PASS] Concurrency test matrix 100% verified.")
        sys.exit(0)
    else:
        print("[FAIL] Some concurrency tests failed.")
        sys.exit(1)

if __name__ == "__main__":
    main()
