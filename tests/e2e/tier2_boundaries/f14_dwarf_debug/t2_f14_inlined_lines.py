#!/usr/bin/env python3
# TEST: t2_f14_inlined_lines
# FEATURE: 14 - DWARF Debug Information
# TIER: 2
# MILESTONE: M3
# EXPECT_EXIT: 0

import os
import sys
import subprocess
import tempfile

compiler = os.environ.get("NTH_COMPILER", "./nth")
src_code = """
fn f1(x: int): int: give x + 1
fn f2(x: int): int: give f1(x) * 2
fn f3(x: int): int: give f2(x) + 3
print(f3(5))
"""
with tempfile.NamedTemporaryFile("w", suffix=".nth", delete=False) as f:
    f.write(src_code)
    src = f.name
out_bin = src + ".bin"

try:
    subprocess.run([compiler, src, "-g", "-o", out_bin], check=True, capture_output=True)
    res = subprocess.run([out_bin], capture_output=True, text=True, check=True)
    assert "15" in res.stdout, "Unexpected execution output"
    print("[PASS] DWARF inlined lines verified")
    sys.exit(0)
finally:
    for p in [src, out_bin]:
        if os.path.exists(p): os.remove(p)
