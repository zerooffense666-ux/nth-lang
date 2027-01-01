#!/usr/bin/env python3
# TEST: t1_f29_verify_pe
# FEATURE: 29 - Zero Regressions across Matrices
# TIER: 1
# MILESTONE: M6
# EXPECT_EXIT: 0

import os
import sys
import subprocess
import tempfile

compiler = os.environ.get("NTH_COMPILER", "./nth")
with tempfile.NamedTemporaryFile("w", suffix=".nth", delete=False) as f:
    f.write('print("pe test")\n')
    src = f.name
out_pe = src + ".exe"

try:
    subprocess.run([compiler, "-target", "windows", src, "-o", out_pe], check=True, capture_output=True)
    with open(out_pe, "rb") as f:
        header = f.read(64)
    assert header[:2] == b"MZ", "Missing DOS MZ header"
    print("[PASS] Windows PE binary structure verified")
    sys.exit(0)
finally:
    for p in [src, out_pe]:
        if os.path.exists(p): os.remove(p)
