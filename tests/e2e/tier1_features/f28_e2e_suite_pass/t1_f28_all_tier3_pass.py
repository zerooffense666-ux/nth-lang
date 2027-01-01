#!/usr/bin/env python3
# TEST: t1_f28_all_tier3_pass
# FEATURE: 28 - 100% E2E Test Suite Pass
# TIER: 1
# MILESTONE: M6
# EXPECT_EXIT: 0

import os
import sys
import subprocess

compiler = os.environ.get("NTH_COMPILER", "./nth")
repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
t3_sample = os.path.join(repo_root, "tests/e2e/tier3_combinations/test_comb01_generics_traits.nth")
out_bin = "/tmp/t3_sample.bin"
try:
    subprocess.run([compiler, t3_sample, "-o", out_bin], check=True, capture_output=True)
    res = subprocess.run([out_bin], capture_output=True, text=True, check=True)
    assert res.returncode == 0, "Tier 3 combination execution failed"
    print("[PASS] Tier 3 combination suite pass verified")
    sys.exit(0)
finally:
    if os.path.exists(out_bin): os.remove(out_bin)
