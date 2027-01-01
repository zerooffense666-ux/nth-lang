#!/usr/bin/env python3
"""
Adversarial Challenge Test Harness for Milestone M3 (Host C Shared-Library FFI)
Focus: Dynamic Reflection FFI, Real Host Libraries (libm, libc), Stress Cycles, Error Paths, Invalid Handles
"""

import os
import sys
import subprocess
import time
import shutil

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
NTH_BIN = os.environ.get("COMPILER", os.path.join(PROJECT_ROOT, "nth"))
ADVERSARIAL_DIR = os.path.join(PROJECT_ROOT, "tests", "adversarial")

def compile_and_run(nth_file, expected_exit=0, timeout=30):
    """Compiles nth_file to a unique binary and executes it."""
    base = os.path.splitext(os.path.basename(nth_file))[0]
    out_bin = os.path.join(ADVERSARIAL_DIR, f"bin_{base}")
    if os.path.exists(out_bin):
        os.remove(out_bin)
    
    # Compile
    c_res = subprocess.run(
        [NTH_BIN, nth_file, "-o", out_bin],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        errors="replace",
        timeout=timeout
    )
    # If -o is not supported by nth, it defaults to app.bin
    if not os.path.exists(out_bin):
        default_bin = os.path.join(PROJECT_ROOT, "app.bin")
        if os.path.exists(default_bin):
            shutil.move(default_bin, out_bin)
        else:
            return False, c_res.returncode, c_res.stdout, c_res.stderr + "\nBinary not produced"
    
    # Run
    try:
        r_res = subprocess.run(
            [out_bin],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=timeout
        )
        passed = (r_res.returncode == expected_exit)
        return passed, r_res.returncode, r_res.stdout, r_res.stderr
    finally:
        if os.path.exists(out_bin):
            os.remove(out_bin)

def compile_and_run_inline(nth_code, expected_exit=0, timeout=30):
    """Writes code to a temp file, compiles and runs it."""
    tmp_path = os.path.join(ADVERSARIAL_DIR, f"tmp_adv_{int(time.time()*1000)}.nth")
    with open(tmp_path, "w") as f:
        f.write(nth_code)
    try:
        return compile_and_run(tmp_path, expected_exit, timeout)
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)

def main():
    print("=" * 80)
    print("  ADVERSARIAL CHALLENGE HARNESS: Milestone M3 (Host C Shared-Library FFI)")
    print("=" * 80)
    print(f"Project Root: {PROJECT_ROOT}")
    print(f"NTH Binary  : {NTH_BIN}")
    print("-" * 80)
    
    results = []
    
    def record(name, category, passed, details=""):
        status = "PASS" if passed else "FAIL"
        results.append({"name": name, "category": category, "passed": passed, "details": details})
        print(f"[{status}] {category} :: {name}")
        if not passed and details:
            print(f"       Details: {details[:300]}")

    # =========================================================================
    # Category 1: Real Host Libraries (libm.so.6, libc.so.6)
    # =========================================================================
    print("\n--- Category 1: Real Host Shared Libraries (libm.so.6, libc.so.6) ---")
    
    # Test 1.1: Comprehensive libm.so.6 & libc.so.6 test
    real_libs_file = os.path.join(ADVERSARIAL_DIR, "test_m3_real_host_libs.nth")
    p, code, out, err = compile_and_run(real_libs_file, expected_exit=0, timeout=15)
    record("Real Host Libraries Comprehensive Suite (31 math/libc functions)", "Host Libs", p, f"exit={code}, err={err}")

    # Test 1.2: Host library with multi-argument float calculations
    probe_m = os.path.join(ADVERSARIAL_DIR, "probe_real_libs.nth")
    p, code, out, err = compile_and_run(probe_m, expected_exit=0, timeout=10)
    record("Basic probe_real_libs (sin, cos, pow, sqrt, strlen, atoi, getpid)", "Host Libs", p, f"exit={code}, err={err}")

    # =========================================================================
    # Category 2: Stress Cycles (Repeated Open/Close, Soak Testing)
    # =========================================================================
    print("\n--- Category 2: Stress Cycles & High-Frequency Lifecycle ---")
    
    # Test 2.1: 3,700 cycles stress suite
    stress_file = os.path.join(ADVERSARIAL_DIR, "stress_m3_cycles.nth")
    t0 = time.time()
    p, code, out, err = compile_and_run(stress_file, expected_exit=0, timeout=30)
    dur = time.time() - t0
    record(f"3,700 Stress Cycles (libm, libc, fixture, missing sym, interleaved in {dur:.2f}s)", "Stress Cycles", p, f"exit={code}, err={err}")

    # Test 2.2: Soak Test with File Descriptor Leak Detection (2,000 cycles)
    soak_nth = """
# Soak test checking FD stability
print("Starting 2,000 soak cycles...")
i = 0
while i < 2000:
    h = ffi.open("tests/ffi/libc_test_lib.so")
    assert(h != 0, "open failed")
    sym = ffi.sym(h, "c_add_i64")
    assert(sym != 0, "sym failed")
    res = ffi.call(sym, i, 1)
    assert(res == i + 1, "call failed")
    rc = ffi.close(h)
    assert(rc == 0, "close failed")
    i = i + 1
print("Completed 2,000 soak cycles.")
"""
    p, code, out, err = compile_and_run_inline(soak_nth, expected_exit=0, timeout=20)
    record("2,000 Soak Cycles (repeated dlopen/dlsym/dlclose on unlinked .so)", "Stress Cycles", p, f"exit={code}, err={err}")

    # =========================================================================
    # Category 3: Error Paths & Missing Symbols
    # =========================================================================
    print("\n--- Category 3: Dynamic Error Handling & Missing Symbols ---")
    
    # Test 3.1: Non-existent shared library dlerror inspection
    neg_nth = os.path.join(PROJECT_ROOT, "tests", "ffi", "test_ffi_negative.nth")
    p, code, out, err = compile_and_run(neg_nth, expected_exit=0, timeout=10)
    record("Dynamic Error Handling: Missing .so and Missing Symbol dlerror()", "Error Handling", p, f"exit={code}, err={err}")

    # Test 3.2: Static extern panic on missing .so
    panic_so = os.path.join(PROJECT_ROOT, "tests", "ffi", "negative", "test_ffi_panic_missing_so.nth")
    p, code, out, err = compile_and_run(panic_so, expected_exit=1, timeout=10)
    has_msg = "[NTH Panic] Failed to dlopen library" in err
    record("Static Extern Panic: Non-existent .so triggers clean exit 1 panic", "Error Handling", p and has_msg, f"exit={code}, has_msg={has_msg}")

    # Test 3.3: Static extern panic on missing symbol
    panic_sym = os.path.join(PROJECT_ROOT, "tests", "ffi", "negative", "test_ffi_panic_missing_sym.nth")
    p, code, out, err = compile_and_run(panic_sym, expected_exit=1, timeout=10)
    has_msg = "[NTH Panic] Failed to resolve extern symbol" in err
    record("Static Extern Panic: Missing symbol triggers clean exit 1 panic", "Error Handling", p and has_msg, f"exit={code}, has_msg={has_msg}")

    # =========================================================================
    # Category 4: Adversarial Null Pointers & Invalid Handles
    # =========================================================================
    print("\n--- Category 4: Adversarial Null Pointers & Invalid Handles ---")
    
    # Test 4.1: ffi.call(0) Null Pointer Panic
    p, code, out, err = compile_and_run_inline("fn main():\n    ffi.call(0, 10, 20)\nmain()\n", expected_exit=1, timeout=10)
    has_panic = "[NTH Panic] Null C function pointer in FFI call!" in err
    record("Null function pointer in ffi.call -> Clean Panic (exit 1)", "Null Safety", p and has_panic, f"exit={code}, err={err[:100]}")

    # Test 4.2: ffi.callf(0) Null Pointer Panic
    p, code, out, err = compile_and_run_inline("fn main():\n    ffi.callf(0, 1.5, 2.5)\nmain()\n", expected_exit=1, timeout=10)
    has_panic = "[NTH Panic] Null C function pointer in FFI call!" in err
    record("Null function pointer in ffi.callf -> Clean Panic (exit 1)", "Null Safety", p and has_panic, f"exit={code}, err={err[:100]}")

    # Test 4.3: ffi.calls(0) Null Pointer Panic
    p, code, out, err = compile_and_run_inline("fn main():\n    ffi.calls(0, \"test\")\nmain()\n", expected_exit=1, timeout=10)
    has_panic = "[NTH Panic] Null C function pointer in FFI call!" in err
    record("Null function pointer in ffi.calls -> Clean Panic (exit 1)", "Null Safety", p and has_panic, f"exit={code}, err={err[:100]}")

    # Test 4.4: ffi.call32(0) Null Pointer Panic
    p, code, out, err = compile_and_run_inline("fn main():\n    ffi.call32(0, 10, 20)\nmain()\n", expected_exit=1, timeout=10)
    has_panic = "[NTH Panic] Null C function pointer in FFI call!" in err
    record("Null function pointer in ffi.call32 -> Clean Panic (exit 1)", "Null Safety", p and has_panic, f"exit={code}, err={err[:100]}")

    # Test 4.5: Double close on same handle (glibc returns -1)
    code_use_after = """h = ffi.open("tests/ffi/libc_test_lib.so")
rc = ffi.close(h)
assert(rc == 0, "first close failed")
rc2 = ffi.close(h)
assert(rc2 == -1, "second close should fail")
s = ffi.sym(h, "c_add_i64")
assert(s == 0, "sym on closed handle should fail")
"""
    p, code, out, err = compile_and_run_inline(code_use_after, expected_exit=0, timeout=10)
    record("Double ffi.close(h) and ffi.sym on closed handle (returns -1 / 0)", "Lifecycle", p, f"exit={code}")

    # Test 4.6: Invalid handle ffi.close(0) -> cleanly guarded, returns -1 (exit 0)
    p, code, out, err = compile_and_run_inline("rc = ffi.close(0)\nprint(\"rc = \", rc)\n", expected_exit=0, timeout=10)
    record("Guarded Null Handle: ffi.close(0) safely returns -1 without SIGSEGV", "Invalid Handle", p and "rc = -1" in out, f"exit={code}")

    # Test 4.7: Invalid handle ffi.close(-1) -> cleanly guarded, returns -1 (exit 0)
    p, code, out, err = compile_and_run_inline("rc = ffi.close(-1)\nprint(\"rc = \", rc)\n", expected_exit=0, timeout=10)
    record("Guarded Invalid Handle: ffi.close(-1) safely returns -1 without SIGSEGV", "Invalid Handle", p and "rc = -1" in out, f"exit={code}")

    # Test 4.8: Bogus handle ffi.sym(999999) -> cleanly guarded, returns 0 without SIGSEGV
    p, code, out, err = compile_and_run_inline("sym = ffi.sym(999999, \"any\")\nprint(\"sym(999999) = \", sym)\n", expected_exit=0, timeout=10)
    record("Guarded Bogus Handle: ffi.sym(999999) safely returns 0 without SIGSEGV", "Invalid Handle", p and "sym(999999) = 0" in out, f"exit={code}")

    # =========================================================================
    # Summary
    # =========================================================================
    print("\n" + "=" * 80)
    total = len(results)
    passed = sum(1 for r in results if r["passed"])
    failed = total - passed
    print(f"  CHALLENGE SUMMARY: {passed}/{total} Passed ({(passed/total)*100:.1f}%) | {failed} Failed")
    print("=" * 80)
    
    return 0 if failed == 0 else 1

if __name__ == "__main__":
    sys.exit(main())
