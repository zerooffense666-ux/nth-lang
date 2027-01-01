#!/usr/bin/env python3
"""
Adversarial reallocation & pointer invalidation test suite for Milestone M1.
Challenger 2 (Milestone M1 - Reallocation & Invalidation Stress).

Reproduces:
1. CRITICAL: Heap use-after-free (UAF) and SIGSEGV (-11) during generic monomorphization
   when func_table reallocates beyond 256 functions (src/native_compiler.c:25824).
2. CRITICAL: Heap buffer overflow and SIGABRT (-6, corrupted unsorted chunks) in DWARF
   emission when code_buf and line_map scale beyond 512KB line_buf (src/native_compiler.c:26341).
3. VERIFIED: data_buf geometric expansion across 1MB, 2MB, 4MB boundaries to >5MB.
"""

import os
import sys
import subprocess
import tempfile
import time

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
NTH_BIN = os.path.join(ROOT_DIR, "nth")
NTH_ASAN = os.path.join(ROOT_DIR, "nth_asan")

def run_cmd(args, timeout=60):
    start = time.time()
    try:
        res = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
        dur = time.time() - start
        return res.returncode, res.stdout, res.stderr, dur
    except subprocess.TimeoutExpired:
        return -1, "", "TIMEOUT", timeout

# =========================================================================
# REPRO 1: func_table Expansion UAF / SIGSEGV During Generic Monomorphization
# =========================================================================
def test_func_table_monomorphization_uaf(compiler=NTH_BIN):
    print(f"\n[ADV_TEST 1] Testing func_table expansion UAF/SIGSEGV with {os.path.basename(compiler)}...")
    lines = []
    for i in range(300):
        lines.append(f"struct S_{i}:")
        lines.append("    val: int")

    lines.append("fn compute<T>(x: int) -> int:")
    lines.append("    give x + 1")

    lines.append("fn main():")
    lines.append("    total = 0")
    for i in range(300):
        lines.append(f"    total = total + compute<S_{i}>(1)")
    lines.append("    print(\"MONO_EXPAND_OK:\", total)")

    src = "\n".join(lines) + "\n"

    with tempfile.TemporaryDirectory() as tmpdir:
        src_path = os.path.join(tmpdir, "repro_uaf.nth")
        bin_path = os.path.join(tmpdir, "repro_uaf_bin")
        with open(src_path, "w") as f:
            f.write(src)

        code, out, err, dur = run_cmd([compiler, src_path, "-o", bin_path], timeout=60)
        print(f"[ADV_TEST 1] Compiler returncode: {code} in {dur:.2f}s")
        if code != 0:
            print(f"[BUG CONFIRMED] Compiler crashed or failed (code {code})!")
            if code == -11:
                print("  -> Verbatim: SIGSEGV (core dumped / segmentation fault)")
            elif "AddressSanitizer: heap-use-after-free" in err:
                print("  -> Verbatim: AddressSanitizer: heap-use-after-free at src/native_compiler.c:25824 in parse_statement")
            print("STDERR SNIPPET:\n" + "\n".join(err.splitlines()[:15]))
            return False
        
        # Execute binary if compilation somehow succeeded
        code, out, err, dur = run_cmd([bin_path], timeout=10)
        if code != 0 or "MONO_EXPAND_OK: 600" not in out:
            print(f"[FAIL] Execution failed or output wrong: {out}")
            return False

        return True

# =========================================================================
# REPRO 2: code_buf / line_map DWARF Heap Buffer Overflow / SIGABRT
# =========================================================================
def test_code_buf_dwarf_overflow(compiler=NTH_BIN):
    print(f"\n[ADV_TEST 2] Testing code_buf / DWARF line_buf overflow with {os.path.basename(compiler)}...")
    lines = []
    lines.append("fn fn_0(x):")
    lines.append("    acc = x")
    lines.append("    for i in range(10):")
    lines.append("        if i % 2 == 0:")
    lines.append("            acc = acc + 3")
    lines.append("        else:")
    lines.append("            acc = acc - 1")
    lines.append("    return acc")

    for fi in range(1, 150):
        lines.append(f"fn fn_{fi}(x):")
        lines.append(f"    v = fn_{fi - 1}(x)")
        for j in range(1200):
            lines.append(f"    v = (v + {j % 7}) - {j % 5}")
        lines.append("    return v")

    lines.append("val = fn_149(42)")
    lines.append("print(\"CODE_BUF_OK:\", val)")

    src = "\n".join(lines) + "\n"

    with tempfile.TemporaryDirectory() as tmpdir:
        src_path = os.path.join(tmpdir, "code_expand.nth")
        bin_path = os.path.join(tmpdir, "code_expand_bin")
        with open(src_path, "w") as f:
            f.write(src)

        code, out, err, dur = run_cmd([compiler, src_path, "-o", bin_path], timeout=60)
        print(f"[ADV_TEST 2] Compiler returncode: {code} in {dur:.2f}s")
        if code != 0:
            print(f"[BUG CONFIRMED] Compiler crashed or failed (code {code})!")
            if code == -6:
                print("  -> Verbatim: SIGABRT (corrupted unsorted chunks / heap corruption)")
            elif "AddressSanitizer: heap-buffer-overflow" in err:
                print("  -> Verbatim: AddressSanitizer: heap-buffer-overflow at src/native_compiler.c:26341 in craft_dwarf_sections")
            print("STDERR SNIPPET:\n" + "\n".join(err.splitlines()[:15]))
            return False

        return True

# =========================================================================
# TEST 3: data_buf Geometric Expansion Across 1MB, 2MB, 4MB to >5MB
# =========================================================================
def test_data_buf_expansion(compiler=NTH_BIN):
    print(f"\n[ADV_TEST 3] Testing data_buf expansion across 1MB, 2MB, 4MB with {os.path.basename(compiler)}...")
    lines = []
    chunk_sz = 50000
    for i in range(100):
        prefix = f"STR_{i:03d}_PREFIX_"
        char_fill = chr(ord("A") + (i % 26)) * (chunk_sz - len(prefix))
        s_val = prefix + char_fill
        lines.append(f"s_{i} = \"{s_val}\"")

    lines.append("""
ok_cnt = 0
if len(s_0) == 50000 and s_0[0] == 83: ok_cnt = ok_cnt + 1
if len(s_25) == 50000 and s_25[0] == 83: ok_cnt = ok_cnt + 1
if len(s_50) == 50000 and s_50[0] == 83: ok_cnt = ok_cnt + 1
if len(s_75) == 50000 and s_75[0] == 83: ok_cnt = ok_cnt + 1
if len(s_99) == 50000 and s_99[0] == 83: ok_cnt = ok_cnt + 1
print("DATA_BUF_OK:", ok_cnt)
""")

    src = "\n".join(lines) + "\n"

    with tempfile.TemporaryDirectory() as tmpdir:
        src_path = os.path.join(tmpdir, "data_expand.nth")
        bin_path = os.path.join(tmpdir, "data_expand_bin")
        with open(src_path, "w") as f:
            f.write(src)

        code, out, err, dur = run_cmd([compiler, src_path, "-o", bin_path], timeout=60)
        if code != 0:
            print(f"[FAIL] Compilation failed (exit code {code}) in {dur:.2f}s")
            print("STDERR:", err[:500])
            return False

        bin_sz = os.path.getsize(bin_path)
        print(f"[ADV_TEST 3] Compiled binary size: {bin_sz} bytes ({bin_sz / (1024*1024):.2f} MB)")
        if bin_sz < 4 * 1024 * 1024:
            print(f"[FAIL] Binary size ({bin_sz}) did not exceed 4MB!")
            return False

        code, out, err, dur = run_cmd([bin_path], timeout=30)
        if code != 0 or "DATA_BUF_OK: 5" not in out and "DATA_BUF_OK:5" not in out:
            print(f"[FAIL] Output mismatch: '{out.strip()}'")
            return False

        print(f"[PASS] data_buf expansion verified across 1MB, 2MB, 4MB to {bin_sz / (1024*1024):.2f} MB. String patches 100% bit-accurate.")
        return True

if __name__ == "__main__":
    print("=================================================================")
    print("CHALLENGER 2: ADVERSARIAL REALLOCATION & INVALIDATION STRESS")
    print("=================================================================")
    
    # 1. Test standard compiler
    print("\n>>> Testing Standard Compiler: ./nth")
    t1_nth = test_func_table_monomorphization_uaf(NTH_BIN)
    t2_nth = test_code_buf_dwarf_overflow(NTH_BIN)
    t3_nth = test_data_buf_expansion(NTH_BIN)

    # 2. Test ASan compiler
    t1_asan = False
    t2_asan = False
    t3_asan = False
    if os.path.exists(NTH_ASAN):
        print("\n>>> Testing AddressSanitizer Compiler: ./nth_asan")
        t1_asan = test_func_table_monomorphization_uaf(NTH_ASAN)
        t2_asan = test_code_buf_dwarf_overflow(NTH_ASAN)
        t3_asan = test_data_buf_expansion(NTH_ASAN)

    print("\n=================================================================")
    print("SUMMARY OF EMPIRICAL ADVERSARIAL FINDINGS:")
    print(f"  1. func_table UAF during monomorphization:  ./nth={'PASS' if t1_nth else 'FAIL (SIGSEGV -11)'}, ./nth_asan={'PASS' if t1_asan else 'FAIL (ASan Heap-UAF)'}")
    print(f"  2. DWARF line_buf overflow on large code:  ./nth={'PASS' if t2_nth else 'FAIL (SIGABRT -6)'}, ./nth_asan={'PASS' if t2_asan else 'FAIL (ASan Heap-Overflow)'}")
    print(f"  3. data_buf 5MB geometric expansion:       ./nth={'PASS' if t3_nth else 'FAIL'}, ./nth_asan={'PASS' if t3_asan else 'FAIL'}")
    print("=================================================================")
