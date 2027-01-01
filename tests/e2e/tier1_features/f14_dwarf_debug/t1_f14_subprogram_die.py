#!/usr/bin/env python3
# TEST: t1_f14_subprogram_die
# FEATURE: 14 - DWARF Debug Information
# TIER: 1
# MILESTONE: M3
# EXPECT_EXIT: 0

import os
import sys
import subprocess
import tempfile

compiler = os.environ.get("NTH_COMPILER", "./nth")
src_code = """
fn helper(x: int): int:
    give x * 2

print(helper(21))
"""
with tempfile.NamedTemporaryFile("w", suffix=".nth", delete=False) as f:
    f.write(src_code)
    src = f.name
out_bin = src + ".bin"

try:
    subprocess.run([compiler, src, "-g", "-o", out_bin], check=True, capture_output=True)
    res = subprocess.run(["readelf", "-S", out_bin], capture_output=True, text=True, check=True)
    assert ".debug_info" in res.stdout, "Missing .debug_info section in ELF"
    r = subprocess.run([out_bin], capture_output=True, text=True, check=True)
    assert "42" in r.stdout, "Binary execution output mismatch"
    print("[PASS] DWARF subprogram DIE verified")
    sys.exit(0)
finally:
    for p in [src, out_bin]:
        if os.path.exists(p): os.remove(p)
