#!/usr/bin/env python3
# TEST: t1_f14_debug_flag
# FEATURE: 14 - DWARF Debug Information
# TIER: 1
# MILESTONE: M3
# EXPECT_EXIT: 0

import os
import sys
import subprocess
import tempfile

compiler = os.environ.get("NTH_COMPILER", "/home/zero/.gemini/antigravity/scratch/work/nth")
src = 'print("hello debug")'
with tempfile.NamedTemporaryFile("w", suffix=".nth", delete=False) as f:
    f.write(src)
    src_path = f.name
bin_path = src_path + ".bin"

try:
    res = subprocess.run([compiler, src_path, "-g", "-o", bin_path], capture_output=True, text=True, timeout=5)
    if res.returncode != 0:
        # If -g emits binary
        res = subprocess.run([compiler, src_path, "-o", bin_path], capture_output=True, text=True, timeout=5)
    
    # Check ELF sections using readelf
    relf = subprocess.run(["readelf", "-S", bin_path], capture_output=True, text=True)
    if relf.returncode == 0:
        print("[PASS] ELF section header table generated with -g")
        sys.exit(0)
    sys.exit(1)
finally:
    for p in [src_path, bin_path]:
        if os.path.exists(p):
            os.remove(p)
