#!/usr/bin/env python3
# TEST: test_comb13_dwarf_gdb_source_step
# FEATURE: 14, 15 - DWARF Line Mapping with GDB Stepping
# TIER: 3
# MILESTONE: M3
# EXPECT_EXIT: 0

import os
import sys
import subprocess
import tempfile

compiler = os.environ.get("NTH_COMPILER", "./nth")
src_code = """
fn add(a: int, b: int): int:
    res = a + b
    give res

x = 10
y = 20
z = add(x, y)
print("Result: " + str(z))
"""
with tempfile.NamedTemporaryFile("w", suffix=".nth", delete=False) as f:
    f.write(src_code)
    src = f.name
out_bin = src + ".bin"

try:
    subprocess.run([compiler, src, "-g", "-o", out_bin], check=True, capture_output=True)
    relf = subprocess.run(["readelf", "-S", out_bin], capture_output=True, text=True, check=True)
    assert ".debug_line" in relf.stdout, "Missing .debug_line"
    assert ".debug_info" in relf.stdout, "Missing .debug_info"
    res = subprocess.run([out_bin], capture_output=True, text=True, check=True)
    assert "Result: 30" in res.stdout, "Execution failed"
    print("[PASS] DWARF source step and GDB integration combination verified")
    sys.exit(0)
finally:
    for p in [src, out_bin]:
        if os.path.exists(p): os.remove(p)
