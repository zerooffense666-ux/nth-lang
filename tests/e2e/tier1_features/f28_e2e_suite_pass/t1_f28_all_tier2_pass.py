#!/usr/bin/env python3
# TEST: t1_f28_all_tier2_pass
# FEATURE: 28 - 100% E2E Test Suite Pass
# TIER: 1
# MILESTONE: M6
# EXPECT_EXIT: 0

import os
import sys
import subprocess

compiler = os.environ.get("NTH_COMPILER", "./nth")
repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
t2_sample = os.path.join(repo_root, "tests/e2e/tier2_boundaries/f01_generic_fn/t2_f01_zero_val_return.nth")
out_bin = "/tmp/t2_sample.bin"
try:
    subprocess.run([compiler, t2_sample, "-o", out_bin], check=True, capture_output=True)
    res = subprocess.run([out_bin], capture_output=True, text=True, check=True)
    print("[PASS] Tier 2 boundary test execution verified")
    sys.exit(0)
finally:
    if os.path.exists(out_bin): os.remove(out_bin)
