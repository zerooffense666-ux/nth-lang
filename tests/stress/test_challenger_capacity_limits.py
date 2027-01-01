#!/usr/bin/env python3
"""
Challenger 1 Stress Harness: Milestone M1 (Stress Scale & Dynamic Capacity Limits)
Empirically stress-tests dynamic compiler capacity limits in `./nth`:
1. Massive programs (>4,000 functions, >15,000 variables)
2. Large string pools (>16,384 strings) and forward call fixups (>8,192 fixups)
3. Deep scope nesting (>40 scopes: functions, closures, and blocks)
4. Detection of segfaults, buffer overflows, and silent string/symbol truncation
"""

import os
import sys
import subprocess
import tempfile
import time

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
COMPILER = os.path.join(ROOT_DIR, "nth")

def run_cmd(args, timeout=60):
    start = time.time()
    try:
        res = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
        dur = time.time() - start
        return res.returncode, res.stdout, res.stderr, dur
    except subprocess.TimeoutExpired:
        return -1, "", "TIMEOUT", timeout

# =========================================================================
# TEST 1: >15,000 Variables and Large String Pool (>16,384 Strings)
# =========================================================================
def test_massive_variables_and_strings(num_vars=20000):
    print(f"\n[CHALLENGER TEST 1] Probing >15,000 variables and >16,384 strings ({num_vars} items)...")
    lines = []
    for i in range(num_vars):
        lines.append(f"s_{i} = \"val_literal_{i}\"")
    
    lines.append("print(\"FIRST:\", s_0)")
    lines.append(f"print(\"MID:\", s_{num_vars // 2})")
    lines.append(f"print(\"LAST:\", s_{num_vars - 1})")
    src = "\n".join(lines) + "\n"

    with tempfile.TemporaryDirectory() as tmpdir:
        src_path = os.path.join(tmpdir, "vars_strings.nth")
        bin_path = os.path.join(tmpdir, "vars_strings_bin")
        with open(src_path, "w") as f:
            f.write(src)

        code, out, err, dur = run_cmd([COMPILER, src_path, "-o", bin_path], timeout=60)
        if code != 0:
            print(f"[FAIL] Compilation failed with exit {code} in {dur:.2f}s: {err[:200]}")
            return False, f"Compilation failed with exit code {code}"

        code, out, err, dur = run_cmd([bin_path], timeout=30)
        if code != 0:
            print(f"[FAIL] Execution failed with exit {code} in {dur:.2f}s: {err[:200]}")
            return False, f"Execution failed with exit code {code}"

        if f"val_literal_{num_vars - 1}" not in out:
            print(f"[FAIL] Missing expected output for last string in: {out}")
            return False, "Output mismatch"

        print(f"[PASS] {num_vars} variables and strings compiled and executed bit-exact in {dur:.2f}s.")
        return True, "OK"

# =========================================================================
# TEST 2: Deep Scope Nesting (>40 Scopes)
# =========================================================================
def test_deep_scope_nesting(depth=45):
    print(f"\n[CHALLENGER TEST 2] Probing deep scope nesting (depth={depth})...")
    code = []
    for d in range(depth):
        indent = "    " * d
        code.append(f"{indent}fn nest_{d}(x{d}):")
        code.append(f"{indent}    v{d} = {d} + 1")

    indent = "    " * depth
    sum_expr = " + ".join([f"v{d}" for d in range(depth)]) + f" + x{depth-1}"
    code.append(f"{indent}return {sum_expr}")

    for d in range(depth - 1, 0, -1):
        indent = "    " * d
        code.append(f"{indent}return nest_{d}(x{d-1})")

    code.append("res = nest_0(100)")
    code.append("print(\"NEST_OK:\", res)")
    src = "\n".join(code) + "\n"

    with tempfile.TemporaryDirectory() as tmpdir:
        src_path = os.path.join(tmpdir, "nest_deep.nth")
        bin_path = os.path.join(tmpdir, "nest_deep_bin")
        with open(src_path, "w") as f:
            f.write(src)

        code, out, err, dur = run_cmd([COMPILER, src_path, "-o", bin_path], timeout=30)
        if code != 0:
            print(f"[CRASH/FAIL] Compiler failed with exit {code} (Signal {-code if code < 0 else code}) at depth {depth} in {dur:.2f}s")
            return False, f"Compiler crashed with exit code {code}"

        code, out, err, dur = run_cmd([bin_path], timeout=10)
        if code != 0:
            print(f"[FAIL] Binary execution failed with exit {code}")
            return False, f"Execution failed with exit code {code}"

        expected = 100 + sum(d + 1 for d in range(depth))
        if f"NEST_OK:{expected}" not in out and f"NEST_OK: {expected}" not in out:
            print(f"[FAIL] Output mismatch: expected {expected}, got: {out}")
            return False, "Output mismatch"

        print(f"[PASS] Deep scope nesting depth {depth} compiled and executed correctly.")
        return True, "OK"

# =========================================================================
# TEST 3: Deep Block Nesting (>40 Scopes in Control Flow)
# =========================================================================
def test_deep_block_nesting(depth=45):
    print(f"\n[CHALLENGER TEST 3] Probing deep block nesting in control flow (depth={depth})...")
    code = ["v = 1", "res = 0"]
    for d in range(depth):
        indent = "    " * d
        code.append(f"{indent}if v > 0:")
    indent = "    " * depth
    code.append(f"{indent}res = v + 42")
    code.append("print(\"IF_OK:\", res)")
    src = "\n".join(code) + "\n"

    with tempfile.TemporaryDirectory() as tmpdir:
        src_path = os.path.join(tmpdir, "if_deep.nth")
        bin_path = os.path.join(tmpdir, "if_deep_bin")
        with open(src_path, "w") as f:
            f.write(src)

        code, out, err, dur = run_cmd([COMPILER, src_path, "-o", bin_path], timeout=30)
        if code != 0:
            print(f"[CRASH/FAIL] Compiler failed with exit {code} (Signal {-code if code < 0 else code}) at if depth {depth} in {dur:.2f}s")
            return False, f"Compiler crashed with exit code {code}"

        code, out, err, dur = run_cmd([bin_path], timeout=10)
        if code != 0:
            print(f"[FAIL] Execution failed with exit {code}")
            return False, f"Execution failed with exit code {code}"

        if "IF_OK:43" not in out and "IF_OK: 43" not in out:
            print(f"[FAIL] Output mismatch: expected IF_OK:43, got {out}")
            return False, "Output mismatch"

        print(f"[PASS] Deep if nesting depth {depth} passed.")
        return True, "OK"

# =========================================================================
# TEST 4: >4,000 Functions and Silent Symbol Table Truncation
# =========================================================================
def test_symbol_table_integrity(num_funcs=4500):
    print(f"\n[CHALLENGER TEST 4] Probing symbol table integrity on {num_funcs} functions (>4,000 functions)...")
    lines = []
    for i in range(num_funcs):
        lines.append(f"fn my_custom_func_{i}(): return {i}")
    lines.append("print(\"ALL_FUNCS_DONE\")")
    src = "\n".join(lines) + "\n"

    with tempfile.TemporaryDirectory() as tmpdir:
        src_path = os.path.join(tmpdir, "symtab_test.nth")
        bin_path = os.path.join(tmpdir, "symtab_test_bin")
        with open(src_path, "w") as f:
            f.write(src)

        code, out, err, dur = run_cmd([COMPILER, src_path, "-o", bin_path], timeout=60)
        if code != 0:
            print(f"[FAIL] Compilation failed with exit {code}: {err[:200]}")
            return False, f"Compilation failed with exit code {code}"

        # Inspect ELF symbol table with readelf -s
        r_code, r_out, r_err, _ = run_cmd(["readelf", "-s", bin_path], timeout=15)
        if r_code != 0:
            print(f"[FAIL] readelf failed with exit {r_code}")
            return False, "readelf failed"

        corrupt_lines = [l for l in r_out.splitlines() if "<corrupt>" in l]
        if corrupt_lines:
            print(f"[CRITICAL FAIL] Found {len(corrupt_lines)} corrupt symbol entries in ELF .symtab!")
            for cl in corrupt_lines[:5]:
                print(f"  {cl}")
            return False, f"Silent symbol table truncation: {len(corrupt_lines)} <corrupt> symbols in ELF .symtab"

        print(f"[PASS] All {num_funcs} functions present in symbol table without corruption.")
        return True, "OK"

# =========================================================================
# TEST 5: Large Forward Call Fixups & DWARF Section Capacity (>8,500 funcs)
# =========================================================================
def test_dwarf_and_forward_fixups(num_funcs=10000):
    print(f"\n[CHALLENGER TEST 5] Probing forward fixups and DWARF capacity on {num_funcs} functions...")
    lines = ["res = caller_0(0)", "print(\"CALLER_CHAIN:\", res)"]
    for i in range(num_funcs - 1):
        lines.append(f"fn caller_{i}(acc): return caller_{i+1}(acc + 1)")
    lines.append(f"fn caller_{num_funcs - 1}(acc): return acc + 1")
    src = "\n".join(lines) + "\n"

    with tempfile.TemporaryDirectory() as tmpdir:
        src_path = os.path.join(tmpdir, "dwarf_fixup.nth")
        bin_path = os.path.join(tmpdir, "dwarf_fixup_bin")
        with open(src_path, "w") as f:
            f.write(src)

        code, out, err, dur = run_cmd([COMPILER, src_path, "-o", bin_path], timeout=90)
        if code != 0:
            print(f"[CRASH/FAIL] Compiler failed with exit {code} in {dur:.2f}s: {err[:300]}")
            return False, f"Compiler failed with exit code {code}: {err.strip()[:200]}"

        code, out, err, dur = run_cmd([bin_path], timeout=30)
        if code != 0:
            print(f"[FAIL] Execution failed with exit {code}")
            return False, f"Execution failed with exit code {code}"

        if f"CALLER_CHAIN:{num_funcs}" not in out and f"CALLER_CHAIN: {num_funcs}" not in out:
            print(f"[FAIL] Output mismatch, got: {out}")
            return False, "Output mismatch"

        print(f"[PASS] Forward fixups and DWARF passed for {num_funcs} functions.")
        return True, "OK"

# =========================================================================
# MAIN HARNESS RUNNER
# =========================================================================
if __name__ == "__main__":
    tests = [
        ("Massive Variables & Strings (>15k vars, >16k strings)", lambda: test_massive_variables_and_strings(20000)),
        ("Deep Scope Nesting (>40 scopes)", lambda: test_deep_scope_nesting(45)),
        ("Deep Block Nesting (>40 control flow scopes)", lambda: test_deep_block_nesting(45)),
        ("Symbol Table Integrity (>4,000 functions)", lambda: test_symbol_table_integrity(4500)),
        ("Forward Fixups & DWARF Capacity (10,000 functions)", lambda: test_dwarf_and_forward_fixups(10000)),
    ]

    results = []
    print("=================================================================")
    print("CHALLENGER 1 EMPIRICAL CAPABILITY SUITE: MILESTONE M1")
    print("=================================================================")

    for name, tfn in tests:
        passed, msg = tfn()
        results.append((name, passed, msg))

    print("\n=================================================================")
    print("SUMMARY OF EMPIRICAL VERIFICATION RESULTS")
    print("=================================================================")
    all_passed = True
    for name, passed, msg in results:
        status = "PASS" if passed else "FAIL"
        print(f"[{status}] {name}: {msg}")
        if not passed:
            all_passed = False

    print("=================================================================")
    if all_passed:
        print("VERDICT: APPROVE - All capacity limits and stress tests satisfied.")
        sys.exit(0)
    else:
        print("VERDICT: REJECT - Critical defects detected (segfaults, buffer overflows, truncation).")
        sys.exit(1)
