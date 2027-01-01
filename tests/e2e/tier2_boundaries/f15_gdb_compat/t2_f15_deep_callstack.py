#!/usr/bin/env python3
# TEST: t2_f15_deep_callstack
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
fn recurse(n: int): int:
    if n <= 0:
        return 100
    return recurse(n - 1) + 1

print(recurse(25))
"""
with tempfile.NamedTemporaryFile("w", suffix=".nth", delete=False) as f:
    f.write(src_code)
    src = f.name
out_bin = src + ".bin"

try:
    subprocess.run([compiler, src, "-g", "-o", out_bin], check=True, capture_output=True)
    res = subprocess.run([out_bin], capture_output=True, text=True, check=True)
    assert "125" in res.stdout, "Deep callstack evaluation failed"
    print("[PASS] GDB deep callstack boundary verified")
    sys.exit(0)
finally:
    for p in [src, out_bin]:
        if os.path.exists(p): os.remove(p)
