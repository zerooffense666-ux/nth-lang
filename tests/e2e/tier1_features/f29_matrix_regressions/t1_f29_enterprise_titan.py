#!/usr/bin/env python3
# TEST: t1_f29_enterprise_titan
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
    f.write('print("enterprise matrix test")\n')
    src = f.name
out_bin = src + ".bin"

try:
    subprocess.run([compiler, src, "--target", "linux", "-o", out_bin], check=True, capture_output=True)
    res = subprocess.run([out_bin], capture_output=True, text=True, check=True)
    assert "enterprise matrix test" in res.stdout
    print("[PASS] Enterprise matrix compilation verified")
    sys.exit(0)
finally:
    for p in [src, out_bin]:
        if os.path.exists(p): os.remove(p)
