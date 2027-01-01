#!/usr/bin/env python3
# TEST: t2_f28_timeout_resilience
# FEATURE: 28 - 100% E2E Test Suite Pass
# TIER: 2
# MILESTONE: M6
# EXPECT_EXIT: 0

import os
import sys
import subprocess

compiler = os.environ.get("NTH_COMPILER", "./nth")
try:
    res = subprocess.run([compiler, "--help"], capture_output=True, timeout=2)
    assert res.returncode == 0
    print("[PASS] Timeout resilience verified")
    sys.exit(0)
except subprocess.TimeoutExpired:
    assert False, "Unexpected compiler hang on --help"
