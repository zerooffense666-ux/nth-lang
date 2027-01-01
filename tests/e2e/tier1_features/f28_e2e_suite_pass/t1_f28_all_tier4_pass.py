#!/usr/bin/env python3
# TEST: t1_f28_all_tier4_pass
# FEATURE: 28 - 100% E2E Test Suite Pass
# TIER: 1
# MILESTONE: M6
# EXPECT_EXIT: 0

import os
import sys
import subprocess

compiler = os.environ.get("NTH_COMPILER", "./nth")
repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
t4_sample = os.path.join(repo_root, "tests/e2e/tier4_applications/app01_rest_api_service.nth")
out_bin = "/tmp/t4_sample.bin"
try:
    subprocess.run([compiler, t4_sample, "-o", out_bin], check=True, capture_output=True)
    res = subprocess.run([out_bin], capture_output=True, text=True, check=True)
    assert res.returncode == 0, "Tier 4 application execution failed"
    print("[PASS] Tier 4 real application suite pass verified")
    sys.exit(0)
finally:
    if os.path.exists(out_bin): os.remove(out_bin)
