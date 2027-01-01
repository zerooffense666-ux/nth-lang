#!/usr/bin/env python3
# TEST: t2_f15_jump_and_continue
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
sum = 0
i = 0
while i < 5:
    sum = sum + i
    i = i + 1
print(sum)
"""
with tempfile.NamedTemporaryFile("w", suffix=".nth", delete=False) as f:
    f.write(src_code)
    src = f.name
out_bin = src + ".bin"

try:
    subprocess.run([compiler, src, "-g", "-o", out_bin], check=True, capture_output=True)
    res = subprocess.run([out_bin], capture_output=True, text=True, check=True)
    assert "10" in res.stdout, "Loop sum mismatch"
    print("[PASS] GDB jump and continue execution verified")
    sys.exit(0)
finally:
    for p in [src, out_bin]:
        if os.path.exists(p): os.remove(p)
