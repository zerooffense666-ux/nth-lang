#!/usr/bin/env python3
# TEST: t2_f23_win32_pe_target
# FEATURE: 23 - Cross-OS Window System
# TIER: 2
# MILESTONE: M5
# EXPECT_EXIT: 0

import os
import sys
import subprocess
import tempfile

compiler = os.environ.get("NTH_COMPILER", "./nth")
with tempfile.NamedTemporaryFile("w", suffix=".nth", delete=False) as f:
    f.write('print("win32 test")\n')
    src = f.name
out_pe = src + ".exe"

try:
    subprocess.run([compiler, "-target", "windows", src, "-o", out_pe], check=True, capture_output=True)
    with open(out_pe, "rb") as f:
        magic = f.read(2)
    assert magic == b"MZ", f"Expected MZ PE magic, got {magic}"
    print("[PASS] Win32 PE executable header emission verified")
    sys.exit(0)
finally:
    for p in [src, out_pe]:
        if os.path.exists(p): os.remove(p)
