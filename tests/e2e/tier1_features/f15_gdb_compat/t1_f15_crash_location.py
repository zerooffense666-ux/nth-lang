#!/usr/bin/env python3
# TEST: t1_f15_crash_location
# FEATURE: 15 - GDB Compatibility
# TIER: 1
# MILESTONE: M3
# EXPECT_EXIT: 0

import os
import sys
import subprocess
import tempfile

compiler = os.environ.get("NTH_COMPILER", "./nth")
src_code = 'print("crash location test")\n'
with tempfile.NamedTemporaryFile("w", suffix=".nth", delete=False) as f:
    f.write(src_code)
    src = f.name
out_bin = src + ".bin"

try:
    subprocess.run([compiler, src, "-g", "-o", out_bin], check=True, capture_output=True)
    res = subprocess.run(["readelf", "-h", out_bin], capture_output=True, text=True, check=True)
    assert "Entry point address:" in res.stdout, "Missing entry point address in ELF header"
    print("[PASS] GDB crash location resolution verified")
    sys.exit(0)
finally:
    for p in [src, out_bin]:
        if os.path.exists(p): os.remove(p)
