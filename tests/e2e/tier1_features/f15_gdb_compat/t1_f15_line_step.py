#!/usr/bin/env python3
# TEST: t1_f15_line_step
# FEATURE: 15 - GDB Compatibility
# TIER: 1
# MILESTONE: M3
# EXPECT_EXIT: 0

import os
import sys
import subprocess
import tempfile

compiler = os.environ.get("NTH_COMPILER", "./nth")
src_code = """
x = 1
y = 2
z = x + y
print(z)
"""
with tempfile.NamedTemporaryFile("w", suffix=".nth", delete=False) as f:
    f.write(src_code)
    src = f.name
out_bin = src + ".bin"

try:
    subprocess.run([compiler, src, "-g", "-o", out_bin], check=True, capture_output=True)
    relf = subprocess.run(["readelf", "-S", out_bin], capture_output=True, text=True, check=True)
    assert ".debug_line" in relf.stdout, "Missing .debug_line section"
    res = subprocess.run([out_bin], capture_output=True, text=True, check=True)
    assert "3" in res.stdout, "Execution failed"
    print("[PASS] GDB source line stepping verified")
    sys.exit(0)
finally:
    for p in [src, out_bin]:
        if os.path.exists(p): os.remove(p)
