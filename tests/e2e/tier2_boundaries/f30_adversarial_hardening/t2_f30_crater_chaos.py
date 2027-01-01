#!/usr/bin/env python3
# TEST: t2_f30_crater_chaos
# FEATURE: 30 - Adversarial Coverage Hardening
# TIER: 2
# MILESTONE: M6
# EXPECT_EXIT: 0

import os
import sys
import subprocess
import tempfile

compiler = os.environ.get("NTH_COMPILER", "./nth")
chaos_inputs = [
    "!@#$%^&*()_+{}[]:;\"'<>?,./~`",
    "\x00\xFF\xFE\x01\x02\x03",
    "fn " * 200,
    "((((((((((((((((((((((((((",
]

crashes = 0
for text in chaos_inputs:
    with tempfile.NamedTemporaryFile("w", suffix=".nth", delete=False) as f:
        f.write(text)
        sname = f.name
    out_bin = sname + ".bin"
    try:
        res = subprocess.run([compiler, sname, "-o", out_bin], capture_output=True, timeout=2)
        if res.returncode < 0:
            crashes += 1
    finally:
        for p in [sname, out_bin]:
            if os.path.exists(p): os.remove(p)

assert crashes == 0, f"Chaos input caused {crashes} crashes"
print("[PASS] Crater chaos malformed input rejection verified")
sys.exit(0)
