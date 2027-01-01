#!/usr/bin/env python3
"""
Stress test for dynamic compiler capacity in NTH.
Generates and compiles a program with >3,000 functions and >10,000 variables,
verifying that dynamic table expansion works correctly under scale.
"""

import os
import sys
import subprocess
import tempfile
import time

def generate_stress_source(num_funcs=3500, num_vars=10500):
    lines = []
    # 1. Generate global variables (>10,000 variables)
    for i in range(num_vars):
        lines.append(f"g_var_{i} = {i % 100}")
    
    # 2. Generate functions (>3,000 functions) with local variables
    for i in range(num_funcs):
        lines.append(f"fn f_{i}(x):")
        lines.append(f"    v_{i} = x + 1")
        lines.append(f"    return v_{i}")
    
    # 3. Main driver invoking functions and accessing global variables
    lines.append("total = 0")
    lines.append("total = total + f_0(g_var_0)")
    lines.append(f"total = total + f_{num_funcs - 1}(g_var_{num_vars - 1})")
    lines.append("print(\"STRESS_OK:\", total)")
    return "\n".join(lines) + "\n"

def run_stress_test(compiler_path=None, num_funcs=3500, num_vars=10500):
    if not compiler_path:
        root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
        compiler_path = os.path.join(root_dir, "nth")

    if not os.path.exists(compiler_path):
        print(f"[FAIL] Compiler not found at: {compiler_path}")
        return False

    print(f"[STRESS] Generating test program ({num_funcs} functions, {num_vars} variables)...")
    start_gen = time.time()
    source_code = generate_stress_source(num_funcs, num_vars)
    gen_time = time.time() - start_gen
    print(f"[STRESS] Source generated ({len(source_code)} bytes, {len(source_code.splitlines())} lines) in {gen_time:.2f}s")

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, "stress_scale.nth")
        bin_file = os.path.join(tmpdir, "stress_scale_bin")

        with open(src_file, "w") as f:
            f.write(source_code)

        print(f"[STRESS] Compiling with {compiler_path}...")
        start_compile = time.time()
        compile_res = subprocess.run(
            [compiler_path, src_file, "-o", bin_file],
            capture_output=True,
            text=True
        )
        compile_time = time.time() - start_compile

        if compile_res.returncode != 0:
            print(f"[FAIL] Compilation failed (exit code {compile_res.returncode}) in {compile_time:.2f}s")
            print("--- STDOUT ---")
            print(compile_res.stdout)
            print("--- STDERR ---")
            print(compile_res.stderr)
            return False

        print(f"[STRESS] Compilation succeeded in {compile_time:.2f}s")
        if not os.path.exists(bin_file):
            print(f"[FAIL] Output binary {bin_file} was not generated")
            return False

        print(f"[STRESS] Executing compiled binary...")
        start_exec = time.time()
        exec_res = subprocess.run(
            [bin_file],
            capture_output=True,
            text=True
        )
        exec_time = time.time() - start_exec

        if exec_res.returncode != 0:
            print(f"[FAIL] Binary execution failed (exit code {exec_res.returncode}) in {exec_time:.2f}s")
            print("--- STDOUT ---")
            print(exec_res.stdout)
            print("--- STDERR ---")
            print(exec_res.stderr)
            return False

        out = exec_res.stdout.strip()
        print(f"[STRESS] Binary executed in {exec_time:.2f}s, stdout: {out}")
        
        # In NTH print("STRESS_OK:", total) produces STRESS_OK:101
        expected_total = (0 + 1) + (((num_vars - 1) % 100) + 1)
        expected_str1 = f"STRESS_OK: {expected_total}"
        expected_str2 = f"STRESS_OK:{expected_total}"
        if expected_str1 not in out and expected_str2 not in out:
            print(f"[FAIL] Output mismatch: expected '{expected_str2}', got '{out}'")
            return False

        print(f"[PASS] Stress scale test passed! {num_funcs} functions, {num_vars} variables verified.")
        return True

def test_stress_scale():
    assert run_stress_test(num_funcs=3500, num_vars=10500) is True

if __name__ == "__main__":
    funcs = 3500
    vars_ = 10500
    if len(sys.argv) > 1:
        funcs = int(sys.argv[1])
    if len(sys.argv) > 2:
        vars_ = int(sys.argv[2])
    success = run_stress_test(num_funcs=funcs, num_vars=vars_)
    sys.exit(0 if success else 1)
