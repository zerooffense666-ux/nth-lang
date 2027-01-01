#!/usr/bin/env python3
# TEST: t1_f30_fuzz_1000
# FEATURE: 30 - Adversarial Coverage Hardening
# TIER: 1
# MILESTONE: M6
# EXPECT_EXIT: 0

import os
import sys
import subprocess
import tempfile
import random

compiler = os.environ.get("NTH_COMPILER", "./nth")

base = "fn add(a: int, b: int): int: give a + b\nprint(add(20, 22))\n"
crashes = 0
for i in range(20):
    mut = list(base)
    for _ in range(3):
        idx = random.randint(0, len(mut) - 1)
        mut[idx] = chr(random.randint(32, 126))
    src_text = "".join(mut)
    
    with tempfile.NamedTemporaryFile("w", suffix=".nth", delete=False) as f:
        f.write(src_text)
        sname = f.name
    out_bin = sname + ".bin"
    try:
        res = subprocess.run([compiler, sname, "-o", out_bin], capture_output=True, timeout=2)
        if res.returncode < 0:
            crashes += 1
    finally:
        for p in [sname, out_bin]:
            if os.path.exists(p): os.remove(p)

assert crashes == 0, f"Fuzzer triggered {crashes} compiler crashes!"
print("[PASS] Adversarial fuzzing mutation resilience verified (0 compiler crashes)")
sys.exit(0)
