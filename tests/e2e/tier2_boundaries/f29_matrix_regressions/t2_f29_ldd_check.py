#!/usr/bin/env python3
# TEST: t2_f29_ldd_check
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
    f.write('print("ldd check")\n')
    src = f.name
out_bin = src + ".bin"

try:
    subprocess.run([compiler, src, "-o", out_bin], check=True, capture_output=True)
    res = subprocess.run(["readelf", "-l", out_bin], capture_output=True, text=True, check=True)
    assert "INTERP" not in res.stdout, "NTH binary must be statically self-contained without INTERP"
    print("[PASS] Zero shared library dependency ldd contract verified")
    sys.exit(0)
finally:
    for p in [src, out_bin]:
        if os.path.exists(p): os.remove(p)
