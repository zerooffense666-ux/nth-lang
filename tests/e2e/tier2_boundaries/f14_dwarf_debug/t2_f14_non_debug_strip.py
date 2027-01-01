#!/usr/bin/env python3
# TEST: t2_f14_non_debug_strip
# FEATURE: 14 - DWARF Debug Information
# TIER: 2
# MILESTONE: M3
# EXPECT_EXIT: 0

import os
import sys
import subprocess
import tempfile
import shutil

compiler = os.environ.get("NTH_COMPILER", "./nth")
src_code = 'print("strip test")\n'
with tempfile.NamedTemporaryFile("w", suffix=".nth", delete=False) as f:
    f.write(src_code)
    src = f.name
bin_g = src + ".g.bin"
bin_no_g = src + ".nog.bin"

try:
    subprocess.run([compiler, src, "-o", bin_g], check=True, capture_output=True)
    shutil.copyfile(bin_g, bin_no_g)
    subprocess.run(["strip", "--strip-debug", bin_no_g], check=True, capture_output=True)
    
    r_g = subprocess.run(["readelf", "-S", bin_g], capture_output=True, text=True, check=True)
    r_nog = subprocess.run(["readelf", "-S", bin_no_g], capture_output=True, text=True, check=True)
    
    assert ".debug_line" in r_g.stdout, "Debug binary missing .debug_line"
    assert ".debug_line" not in r_nog.stdout, "Non-debug stripped binary should not have .debug_line"
    print("[PASS] DWARF non-debug binary strip verified")
    sys.exit(0)
finally:
    for p in [src, bin_g, bin_no_g]:
        if os.path.exists(p): os.remove(p)
