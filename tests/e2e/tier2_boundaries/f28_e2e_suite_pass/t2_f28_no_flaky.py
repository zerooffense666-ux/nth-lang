#!/usr/bin/env python3
# TEST: t2_f28_no_flaky
# FEATURE: 28 - 100% E2E Test Suite Pass
# TIER: 2
# MILESTONE: M6
# EXPECT_EXIT: 0

import os
import sys
import subprocess
import tempfile
import hashlib

compiler = os.environ.get("NTH_COMPILER", "./nth")
src_code = 'fn calculate(): int: give 42 * 2\nprint(calculate())\n'
with tempfile.NamedTemporaryFile("w", suffix=".nth", delete=False) as f:
    f.write(src_code)
    src = f.name

hashes = []
try:
    for _ in range(3):
        out_bin = tempfile.mktemp(suffix=".bin")
        subprocess.run([compiler, src, "-o", out_bin], check=True, capture_output=True)
        with open(out_bin, "rb") as bf:
            hashes.append(hashlib.sha256(bf.read()).hexdigest())
        os.remove(out_bin)
    assert hashes[0] == hashes[1] == hashes[2], f"Flaky build outputs detected: {hashes}"
    print("[PASS] Deterministic non-flaky compiler output verified")
    sys.exit(0)
finally:
    if os.path.exists(src): os.remove(src)
