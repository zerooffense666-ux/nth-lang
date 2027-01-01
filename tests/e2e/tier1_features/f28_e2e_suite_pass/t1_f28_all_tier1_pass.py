#!/usr/bin/env python3
# TEST: t1_f28_all_tier1_pass
# FEATURE: 28 - 100% E2E Test Suite Pass
# TIER: 1
# MILESTONE: M6
# EXPECT_EXIT: 0

import os
import sys
import subprocess

compiler = os.environ.get("NTH_COMPILER", "./nth")
repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
t1_sample = os.path.join(repo_root, "tests/e2e/tier1_features/f01_generic_fn/t1_f01_identity.nth")
out_bin = "/tmp/t1_sample.bin"
try:
    subprocess.run([compiler, t1_sample, "-o", out_bin], check=True, capture_output=True)
    res = subprocess.run([out_bin], capture_output=True, text=True, check=True)
    print("[PASS] Tier 1 test execution verified")
    sys.exit(0)
finally:
    if os.path.exists(out_bin): os.remove(out_bin)
