#!/usr/bin/env python3
"""
Automated Test Runner for NTH Pure-Modular Compiler (M6) Standalone ELF64 Verification Suite
--------------------------------------------------------------------------------------------
Verifies:
  1. Standalone ELF64 binary generation (NX-stack, authentic byte-array synthesis)
  2. Recursive user functions (SysV AMD64 argument passing)
  3. String constant pool and console print (sys_write syscall 1)
  4. Heap dynamic arrays (sys_mmap syscall 9) with indexing, len, and mutation
  5. Struct instantiation, member access, and mutation
"""

import os
import sys
import time
import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
COMPILER = REPO_ROOT / "nth-modular"
BIN_DIR = REPO_ROOT / "tests" / "modular" / ".bin"
BIN_DIR.mkdir(parents=True, exist_ok=True)

TESTS = [
    {
        "name": "simple_arithmetic",
        "file": REPO_ROOT / "tests" / "modular" / "simple.nth",
        "expect_rc": 30,
        "expect_stdout": None,
    },
    {
        "name": "user_functions_sysv",
        "file": REPO_ROOT / "tests" / "modular" / "test_fn.nth",
        "expect_rc": 42,
        "expect_stdout": None,
    },
    {
        "name": "recursive_fibonacci",
        "file": REPO_ROOT / "tests" / "modular" / "test_fib.nth",
        "expect_rc": 55,
        "expect_stdout": None,
    },
    {
        "name": "string_pool_print",
        "file": REPO_ROOT / "tests" / "modular" / "test_print.nth",
        "expect_rc": 0,
        "expect_stdout": "Fib(10) is: \n55",
    },
    {
        "name": "dynamic_array_mmap",
        "file": REPO_ROOT / "tests" / "modular" / "test_array_unit.nth",
        "expect_rc": 0,
        "expect_stdout": "Length: \n3\nElement 1: \n20\nMutated element 1: \n99",
    },
    {
        "name": "struct_member_access",
        "file": REPO_ROOT / "tests" / "modular" / "test_struct_unit.nth",
        "expect_rc": 0,
        "expect_stdout": "p.x is: \n15\np.y is: \n25\nMutated p.y is: \n50",
    },
    {
        "name": "string_variables_print",
        "file": REPO_ROOT / "tests" / "modular" / "test_strings_print.nth",
        "expect_rc": 0,
        "expect_stdout": "Pure-NTH Modular Compiler M6\nOutput count: \n42",
    },
    {
        "name": "advanced_parser_features_stress",
        "file": REPO_ROOT / "tests" / "stress" / "test_stress_parser_features.nth",
        "expect_rc": 0,
        "expect_stdout": "[STRESS TEST] Starting Advanced Parser Features Stress Suite...\n[STRESS TEST PASS] 10000/10000 iterations completed successfully! Accum=5308669",
    },
    {
        "name": "builtin_runtime_emitters_stress",
        "file": REPO_ROOT / "tests" / "stress" / "test_stress_runtime_emitters.nth",
        "expect_rc": 0,
        "expect_stdout": "=== 10,000-ITERATION RUNTIME EMITTERS STRESS TEST COMPLETE: 100% SUCCESS! ===",
    },
    {
        "name": "multios_crafters_stress",
        "file": REPO_ROOT / "tests" / "stress" / "test_stress_multios_crafters.nth",
        "expect_rc": 0,
        "expect_stdout": "=== ALL MULTI-OS BINARY CRAFTERS STRESS TESTS 100% SUCCESS! ===",
    },
    {
        "name": "dwarf_debug_stress",
        "file": REPO_ROOT / "tests" / "stress" / "test_stress_dwarf.nth",
        "expect_rc": 0,
        "expect_stdout": "=== DWARF 4 DEBUG GENERATOR STRESS TEST: 100% SUCCESS! ===",
    },
    {
        "name": "static_verifiers_stress",
        "file": REPO_ROOT / "tests" / "stress" / "test_stress_static_verifiers.nth",
        "expect_rc": 0,
        "expect_stdout": "ALL STATIC VERIFIER STRESS TESTS (BORROW/SMT/PGO) PASSED! [100%]",
    },
    {
        "name": "lsp_daemon_stress",
        "file": REPO_ROOT / "tests" / "stress" / "test_stress_lsp.nth",
        "expect_rc": 0,
        "expect_stdout": "=== LSP SERVER DAEMON (JSON-RPC 2.0) STRESS TEST: 100% SUCCESS! ===",
    },
    {
        "name": "pkg_and_test_tools_stress",
        "file": REPO_ROOT / "tests" / "stress" / "test_stress_pkg_and_test_tools.nth",
        "expect_rc": 0,
        "expect_stdout": "=== PACKAGE MANAGER & TEST TOOLS STRESS TEST: 100% SUCCESS! ===",
    },
    {
        "name": "lexer_and_symbols_stress",
        "file": REPO_ROOT / "tests" / "stress" / "test_stress_lexer_and_symbols.nth",
        "expect_rc": 0,
        "expect_stdout": "=== 1,000-CYCLE LEXER & SYMBOL TABLE STRESS TEST COMPLETE: 100% SUCCESS! ===",
    },
    {
        "name": "milestone_b_opt",
        "file": REPO_ROOT / "tests" / "modular" / "test_milestone_b_opt.nth",
        "expect_rc": 0,
        "expect_stdout": "[Milestone B] All Optimization, RegAlloc, Inliner & AVX2 Tests PASSED!",
    },
    {
        "name": "milestone_c_safety",
        "file": REPO_ROOT / "tests" / "modular" / "test_milestone_c_safety.nth",
        "expect_rc": 0,
        "expect_stdout": "[Milestone C] All Rust-Style Memory, Unsafe & Concurrency Safety Tests PASSED!",
    },
    {
        "name": "milestone_d_security",
        "file": REPO_ROOT / "tests" / "modular" / "test_milestone_d_security.nth",
        "expect_rc": 0,
        "expect_stdout": "[Milestone D] All SPARK-Inspired Overflow, Capability & Contract Tests PASSED!",
    },
]

def verify_elf_nx_stack(bin_path: Path) -> bool:
    res = subprocess.run(["readelf", "-l", str(bin_path)], capture_output=True, text=True)
    if res.returncode != 0:
        return False
    # In readelf, GNU_STACK is on one line and its flags (RW) are on the next line
    lines = res.stdout.splitlines()
    for i, line in enumerate(lines):
        if "GNU_STACK" in line:
            # check current and next line for RW and no E
            stack_text = line + " " + (lines[i+1] if i + 1 < len(lines) else "")
            if "RW" in stack_text and "RWE" not in stack_text:
                return True
    return False

def verify_standalone_elf(bin_path: Path) -> bool:
    res = subprocess.run(["readelf", "-h", str(bin_path)], capture_output=True, text=True)
    if res.returncode != 0:
        return False
    return "EXEC (Executable file)" in res.stdout

def main():
    if not COMPILER.exists():
        print(f"[-] Compiler not found: {COMPILER}")
        print("    Building via 'make modular'...")
        subprocess.run(["make", "modular"], cwd=str(REPO_ROOT), check=True)

    print("=" * 70)
    print("NTH Milestone M6: Pure-Modular Compiler Verification Suite")
    print("=" * 70)

    passed = 0
    failed = 0

    for t in TESTS:
        test_file = t["file"]
        test_name = t["name"]
        out_bin = BIN_DIR / f"{test_name}.bin"
        print(f"[RUN] {test_name:25} ({test_file.name})...", end=" ", flush=True)

        if not test_file.exists():
            print(f"FAILED (source file missing: {test_file})")
            failed += 1
            continue

        # 1. Compile
        comp = subprocess.run([str(COMPILER), str(test_file), "-o", str(out_bin)],
                              capture_output=True, text=True)
        if comp.returncode != 0:
            print(f"FAILED (compilation error, rc={comp.returncode})")
            print("--- Compiler Output ---")
            print(comp.stdout)
            print(comp.stderr)
            failed += 1
            continue

        # 2. Check Standalone ELF64 & NX-Stack
        if not verify_standalone_elf(out_bin):
            print("FAILED (not an authentic standalone ELF64 executable)")
            failed += 1
            continue

        if not verify_elf_nx_stack(out_bin):
            print("FAILED (ELF64 missing NX-Stack protection)")
            failed += 1
            continue

        # 3. Execute
        run = subprocess.run([str(out_bin)], capture_output=True, text=True)
        if run.returncode != t["expect_rc"]:
            print(f"FAILED (expected exit code {t['expect_rc']}, got {run.returncode})")
            failed += 1
            continue

        if t["expect_stdout"] is not None:
            actual = run.stdout.strip()
            expected = t["expect_stdout"].strip()
            if expected not in actual:
                print(f"FAILED (stdout mismatch)")
                print(f"Expected fragment:\n{expected}\nActual stdout:\n{actual}")
                failed += 1
                continue

        print("PASS")
        passed += 1

    print("=" * 70)
    print(f"Result: {passed} passed, {failed} failed out of {len(TESTS)} tests")
    print("=" * 70)
    sys.exit(0 if failed == 0 else 1)

if __name__ == "__main__":
    main()
