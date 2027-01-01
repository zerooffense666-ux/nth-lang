#!/usr/bin/env python3
"""
EMPIRICAL CHALLENGER STRESS SUITE (Milestone 1)
Author: Challenger 1 (critic, specialist)
Workspace: /home/zero/Documents/NTH/NTH-binary

Systematically tests:
1. Deeply nested expressions (exact crash boundary identification)
2. Unified English keyword programs (syntax & execution correctness)
3. Complex f-strings with escaped quotes & format specifiers
4. Multi-file recursive, circular, and diamond imports
5. Modular core pipeline (src_nth/core) execution & memory safety
"""

import os
import sys
import subprocess
import tempfile
import time

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
NTH_BIN = os.path.join(PROJECT_ROOT, "nth")

def run_cmd(cmd, timeout=10):
    start = time.time()
    try:
        p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=timeout, cwd=PROJECT_ROOT)
        dur = time.time() - start
        return p.returncode, p.stdout, p.stderr, dur
    except subprocess.TimeoutExpired:
        return -999, "", "TIMEOUT", timeout

results = []

def record(category, test_name, passed, details):
    status = "PASS" if passed else "FAIL"
    results.append({
        "category": category,
        "name": test_name,
        "passed": passed,
        "details": details
    })
    print(f"[{status}] {category} :: {test_name} - {details}")

print("==================================================================")
print("  EMPIRICAL CHALLENGER TEST SUITE: MILESTONE 1 CORE HARDENING     ")
print("==================================================================")

# -------------------------------------------------------------------------
# Test 1: Deeply Nested Expressions
# -------------------------------------------------------------------------
print("\n--- Test Suite 1: Deeply Nested Expressions ---")
for depth in [10, 20, 30, 40, 45, 46, 47, 50, 100]:
    expr = "0"
    for i in range(1, depth + 1):
        expr = f"({i} + {expr})"
    code = f"v = {expr}\nassert(v == {sum(range(1, depth + 1))}, 'match')\nprint('OK')\n"
    tmp_src = f"/tmp/adversarial_nest_{depth}.nth"
    tmp_bin = f"/tmp/adversarial_nest_{depth}.bin"
    with open(tmp_src, "w") as f:
        f.write(code)

    rc, stdout, stderr, dur = run_cmd([NTH_BIN, tmp_src, "-o", tmp_bin], timeout=5)
    if depth <= 46:
        if rc == 0:
            record("Deep Nesting", f"Depth_{depth}", True, f"Compiled cleanly in {dur*1000:.1f}ms")
        else:
            record("Deep Nesting", f"Depth_{depth}", False, f"Failed with rc={rc}")
    else:
        # Depth >= 47
        if rc == -11 or rc == 139:
            record("Deep Nesting Boundary", f"Depth_{depth}_Crash", False, f"CONFIRMED CRASH: SIGSEGV (rc={rc}) at depth {depth}")
        elif rc == 0:
            record("Deep Nesting", f"Depth_{depth}", True, f"Unexpectedly passed at depth {depth}")
        else:
            record("Deep Nesting", f"Depth_{depth}", False, f"Exited with error rc={rc}")

# Unbalanced nested parens
unbalanced_code = "v = (((((1 + 2 * 3))))\nprint(v)\n"
tmp_unbal = "/tmp/adversarial_unbalanced.nth"
with open(tmp_unbal, "w") as f:
    f.write(unbalanced_code)
rc, stdout, stderr, dur = run_cmd([NTH_BIN, tmp_unbal, "-o", "/tmp/unbal.bin"], timeout=5)
if rc != 0 and rc != -11 and rc != 139:
    record("Deep Nesting Error Handling", "Unbalanced_Parens", True, f"Clean compile error without crash (rc={rc})")
else:
    record("Deep Nesting Error Handling", "Unbalanced_Parens", False, f"Failed or crashed: rc={rc}")

# -------------------------------------------------------------------------
# Test 2: Unified English Keyword Programs
# -------------------------------------------------------------------------
print("\n--- Test Suite 2: Unified English Keywords ---")
test_mixed_path = os.path.join(PROJECT_ROOT, "tests/adversarial/test_mixed_hindi_english.nth")
rc, stdout, stderr, dur = run_cmd([NTH_BIN, test_mixed_path, "-run"], timeout=5)
if rc == 0 and "[PASS]" in stdout:
    record("English Keywords", "Basic_Control_Flow_And_Identifiers", True, "Successfully compiled and executed arithmetic/loops/branches and unreserved bad/do")
else:
    record("English Keywords", "Basic_Control_Flow_And_Identifiers", False, f"Failed: rc={rc}, err={stderr}")

test_adv_path = os.path.join(PROJECT_ROOT, "tests/adversarial/test_mixed_advanced.nth")
rc, stdout, stderr, dur = run_cmd([NTH_BIN, test_adv_path, "-run"], timeout=5)
if rc == 0 and "[PASS]" in stdout:
    record("English Keywords", "Advanced_Struct_Enum_Match_Defer_TryCatch", True, "struct, enum, match, case, defer, try/catch executed perfectly")
else:
    record("English Keywords", "Advanced_Struct_Enum_Match_Defer_TryCatch", False, f"Failed: rc={rc}, err={stderr}")

# -------------------------------------------------------------------------
# Test 3: Complex f-strings with Escapes & Format Specifiers
# -------------------------------------------------------------------------
print("\n--- Test Suite 3: Complex f-strings ---")
test_fstr_path = os.path.join(PROJECT_ROOT, "tests/adversarial/test_fstrings.nth")
rc, stdout, stderr, dur = run_cmd([NTH_BIN, test_fstr_path, "-run"], timeout=5)
if rc == 0 and "[PASS]" in stdout:
    record("f-strings (Native Compiler)", "Interpolation_Escapes_Hex_Binary_Float", True, "Quotes, braces, hex, binary, float specifiers verified")
else:
    record("f-strings (Native Compiler)", "Interpolation_Escapes_Hex_Binary_Float", False, f"Failed: rc={rc}, err={stderr}")

# Check modular lexer implementation of f-strings
lexer_path = os.path.join(PROJECT_ROOT, "src_nth/core/lexer.nth")
with open(lexer_path, "r") as f:
    lexer_src = f.read()

has_fstring_scan = "f\"" in lexer_src or "F\"" in lexer_src or "fstring" in lexer_src.lower() or "TOK_FSTRING" in lexer_src
if not has_fstring_scan:
    record("f-strings (Modular Core src_nth)", "Modular_Lexer_Missing_FString", False, "DEFICIT: src_nth/core/lexer.nth completely lacks f-string scanning & interpolation logic")
else:
    record("f-strings (Modular Core src_nth)", "Modular_Lexer_Missing_FString", True, "f-string scanning present in modular lexer")

# -------------------------------------------------------------------------
# Test 4: Multi-File Recursive Imports
# -------------------------------------------------------------------------
print("\n--- Test Suite 4: Multi-File Recursive & Circular Imports ---")
rec_a_path = os.path.join(PROJECT_ROOT, "tests/adversarial/imports/rec_a.nth")
rc, stdout, stderr, dur = run_cmd([NTH_BIN, rec_a_path, "-run"], timeout=5)
if rc == 0 and "rec_a running" in stdout and "rec_b running" in stdout:
    record("Import Engine (Native)", "Mutual_Recursion_A_B", True, "A imports B and B imports A executed cleanly")
else:
    record("Import Engine (Native)", "Mutual_Recursion_A_B", False, f"Failed: rc={rc}, err={stderr}")

cycle_1_path = os.path.join(PROJECT_ROOT, "tests/adversarial/imports/cycle_1.nth")
rc, stdout, stderr, dur = run_cmd([NTH_BIN, cycle_1_path, "-run"], timeout=5)
if rc == 0 and "cycle_1 done" in stdout:
    record("Import Engine (Native)", "3_Way_Circular_Cycle", True, "A -> B -> C -> A deduplicated and resolved without infinite loop")
else:
    record("Import Engine (Native)", "3_Way_Circular_Cycle", False, f"Failed: rc={rc}, err={stderr}")

self_imp_path = os.path.join(PROJECT_ROOT, "tests/adversarial/imports/self_imp.nth")
rc, stdout, stderr, dur = run_cmd([NTH_BIN, self_imp_path, "-run"], timeout=5)
if rc == 0 and "self_imp passed" in stdout:
    record("Import Engine (Native)", "Self_Import_Deduplication", True, "File importing itself deduplicated cleanly")
else:
    record("Import Engine (Native)", "Self_Import_Deduplication", False, f"Failed: rc={rc}, err={stderr}")

diamond_path = os.path.join(PROJECT_ROOT, "tests/adversarial/imports/diamond_top.nth")
rc, stdout, stderr, dur = run_cmd([NTH_BIN, diamond_path, "-run"], timeout=5)
if rc == 0 and "[PASS]" in stdout:
    record("Import Engine (Native)", "Diamond_Import_Resolution", True, "Top -> Left/Right -> Base resolved without symbol collisions")
else:
    record("Import Engine (Native)", "Diamond_Import_Resolution", False, f"Failed: rc={rc}, err={stderr}")

# Check modular import engine connectivity in src_nth/core/parser.nth and main.nth
parser_path = os.path.join(PROJECT_ROOT, "src_nth/core/parser.nth")
with open(parser_path, "r") as f:
    parser_src = f.read()

has_import_engine_call = "import_engine_load_file" in parser_src or "import_engine_resolve" in parser_src
if not has_import_engine_call:
    record("Import Engine (Modular Core)", "Modular_ImportEngine_Disconnected", False, "DEFICIT: src_nth/core/import_engine.nth is not wired into parser.nth or main.nth (imports parsed as dummy expressions)")
else:
    record("Import Engine (Modular Core)", "Modular_ImportEngine_Disconnected", True, "Import engine properly integrated in modular parser")

# -------------------------------------------------------------------------
# Test 5: Modular Core Lexer ord() Pointer Bug
# -------------------------------------------------------------------------
print("\n--- Test Suite 5: Modular Core Runtime & Memory Safety ---")
# Check line 23 of src_nth/core/lexer.nth
with open(lexer_path, "r") as f:
    lines = f.readlines()

has_ord_bug = any("give ord(lex.src[idx])" in line for line in lines)
if has_ord_bug:
    record("Memory Safety (Modular Core)", "Lexer_Ord_Pointer_Dereference_Bug", False, "CRITICAL DEFICIT: src_nth/core/lexer.nth line 23 calls ord(lex.src[idx]) on an integer, causing SIGSEGV upon tokenizing any source file")
else:
    record("Memory Safety (Modular Core)", "Lexer_Ord_Pointer_Dereference_Bug", True, "Lexer string indexing is safe")

# Summary
print("\n==================================================================")
total = len(results)
passed_cnt = sum(1 for r in results if r["passed"])
failed_cnt = total - passed_cnt
print(f"  TOTAL TESTS: {total} | PASSED: {passed_cnt} | DEFICITS/BUGS: {failed_cnt}")
print("==================================================================")

sys.exit(0 if failed_cnt == 0 else 1)
