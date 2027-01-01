#!/usr/bin/env python3
# TEST: t2_f14_dwarf_size_bound
# FEATURE: 14 - DWARF Debug Information
# TIER: 2
# MILESTONE: M3
# EXPECT_EXIT: 0

import os
import sys
import subprocess
import tempfile

compiler = os.environ.get("NTH_COMPILER", "./nth")
with tempfile.NamedTemporaryFile("w", suffix=".nth", delete=False) as f:
    f.write('print("size bound test")\n')
    src = f.name
out_bin = src + ".bin"

try:
    subprocess.run([compiler, src, "-g", "-o", out_bin], check=True, capture_output=True)
    sz = os.path.getsize(out_bin)
    assert sz < 100 * 1024, f"Binary too large with debug info: {sz} bytes"
    print("[PASS] DWARF debug size bound verified")
    sys.exit(0)
finally:
    for p in [src, out_bin]:
        if os.path.exists(p): os.remove(p)
