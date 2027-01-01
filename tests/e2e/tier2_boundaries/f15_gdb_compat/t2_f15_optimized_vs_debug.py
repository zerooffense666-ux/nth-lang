#!/usr/bin/env python3
# TEST: t2_f15_optimized_vs_debug
# FEATURE: 15 - GDB Compatibility
# TIER: 2
# MILESTONE: M3
# EXPECT_EXIT: 0

import os
import sys
import subprocess
import tempfile

compiler = os.environ.get("NTH_COMPILER", "./nth")
src_code = """
fn fib(n: int): int:
    if n <= 1: return n
    return fib(n - 1) + fib(n - 2)

print(fib(10))
"""
with tempfile.NamedTemporaryFile("w", suffix=".nth", delete=False) as f:
    f.write(src_code)
    src = f.name
bin_opt = src + ".opt.bin"
bin_dbg = src + ".dbg.bin"

try:
    subprocess.run([compiler, src, "-O2", "-o", bin_opt], check=True, capture_output=True)
    subprocess.run([compiler, src, "-g", "-o", bin_dbg], check=True, capture_output=True)
    
    res_opt = subprocess.run([bin_opt], capture_output=True, text=True, check=True)
    res_dbg = subprocess.run([bin_dbg], capture_output=True, text=True, check=True)
    
    assert res_opt.stdout == res_dbg.stdout == "55\n", "Optimized vs Debug result discrepancy"
    print("[PASS] GDB optimized vs debug fidelity verified")
    sys.exit(0)
finally:
    for p in [src, bin_opt, bin_dbg]:
        if os.path.exists(p): os.remove(p)
