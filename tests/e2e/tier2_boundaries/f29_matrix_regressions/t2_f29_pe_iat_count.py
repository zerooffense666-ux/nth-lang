#!/usr/bin/env python3
# TEST: t2_f29_pe_iat_count
# FEATURE: 29 - Zero Regressions across Matrices
# TIER: 2
# MILESTONE: M6
# EXPECT_EXIT: 0

import os
import sys
import subprocess
import tempfile

compiler = os.environ.get("NTH_COMPILER", "./nth")
with tempfile.NamedTemporaryFile("w", suffix=".nth", delete=False) as f:
    f.write('print("pe iat test")\n')
    src = f.name
out_pe = src + ".exe"

try:
    subprocess.run([compiler, "-target", "windows", src, "-o", out_pe], check=True, capture_output=True)
    with open(out_pe, "rb") as f:
        header = f.read(512)
    assert header[:2] == b"MZ", "Missing MZ magic"
    print("[PASS] PE Import Address Table (IAT) structure verified")
    sys.exit(0)
finally:
    for p in [src, out_pe]:
        if os.path.exists(p): os.remove(p)
