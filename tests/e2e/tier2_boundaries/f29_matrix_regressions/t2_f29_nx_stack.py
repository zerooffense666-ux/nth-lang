#!/usr/bin/env python3
# TEST: t2_f29_nx_stack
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
    f.write('print("nx stack test")\n')
    src = f.name
out_bin = src + ".bin"

try:
    subprocess.run([compiler, src, "-o", out_bin], check=True, capture_output=True)
    res = subprocess.run(["readelf", "-l", out_bin], capture_output=True, text=True, check=True)
    assert "GNU_STACK" in res.stdout, "Missing PT_GNU_STACK program header"
    lines = res.stdout.splitlines()
    found = False
    for i, l in enumerate(lines):
        if "GNU_STACK" in l:
            entry = l + " " + (lines[i+1] if i + 1 < len(lines) else "")
            assert "RW" in entry and "RWE" not in entry and " E " not in entry, f"Stack executable! {entry}"
            found = True
            break
    assert found, "Missing PT_GNU_STACK header"
    print("[PASS] NX-Stack non-executable stack security verified")
    sys.exit(0)
finally:
    for p in [src, out_bin]:
        if os.path.exists(p): os.remove(p)
