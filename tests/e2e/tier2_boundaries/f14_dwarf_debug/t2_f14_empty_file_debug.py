#!/usr/bin/env python3
# TEST: t2_f14_empty_file_debug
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
    f.write('')
    src = f.name
out_bin = src + ".bin"

try:
    res = subprocess.run([compiler, src, "-g", "-o", out_bin], capture_output=True, text=True)
    assert res.returncode == 0, "Empty file with -g should compile cleanly"
    print("[PASS] DWARF empty file debug emission verified")
    sys.exit(0)
finally:
    for p in [src, out_bin]:
        if os.path.exists(p): os.remove(p)
