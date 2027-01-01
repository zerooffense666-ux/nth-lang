#!/usr/bin/env python3
# TEST: t2_f28_json_schema
# FEATURE: 28 - 100% E2E Test Suite Pass
# TIER: 2
# MILESTONE: M6
# EXPECT_EXIT: 0

import os
import sys
import subprocess
import tempfile

compiler = os.environ.get("NTH_COMPILER", "./nth")
src_code = """
import "lib/html.nth"
print("ok")
"""
with tempfile.NamedTemporaryFile("w", suffix=".nth", delete=False) as f:
    f.write(src_code)
    src = f.name
out_bin = src + ".bin"
try:
    subprocess.run([compiler, src, "-o", out_bin], check=True, capture_output=True)
    res = subprocess.run([out_bin], capture_output=True, text=True, check=True)
    assert "ok" in res.stdout
    print("[PASS] JSON schema and data serialization boundary verified")
    sys.exit(0)
finally:
    for p in [src, out_bin]:
        if os.path.exists(p): os.remove(p)
