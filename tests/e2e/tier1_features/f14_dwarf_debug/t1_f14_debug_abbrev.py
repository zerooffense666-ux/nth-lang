#!/usr/bin/env python3
# TEST: t1_f14_debug_abbrev
# FEATURE: 14 - DWARF Debug Information
# TIER: 1
# MILESTONE: M3
# EXPECT_EXIT: 0

import os
import sys
import subprocess
import tempfile

compiler = os.environ.get("NTH_COMPILER", "./nth")
with tempfile.NamedTemporaryFile("w", suffix=".nth", delete=False) as f:
    f.write('print("dwarf abbrev test")\n')
    src = f.name
out_bin = src + ".bin"

try:
    subprocess.run([compiler, src, "-g", "-o", out_bin], check=True, capture_output=True)
    res = subprocess.run(["readelf", "-S", out_bin], capture_output=True, text=True, check=True)
    assert ".debug_abbrev" in res.stdout, "Missing .debug_abbrev section in ELF"
    print("[PASS] DWARF abbreviation table verified")
    sys.exit(0)
finally:
    for p in [src, out_bin]:
        if os.path.exists(p): os.remove(p)
