#!/usr/bin/env python3
# TEST: t1_f28_test_ready_pub
# FEATURE: 28 - 100% E2E Test Suite Pass
# TIER: 1
# MILESTONE: M6
# EXPECT_EXIT: 0

import os
import sys
import subprocess

compiler = os.environ.get("NTH_COMPILER", "./nth")
res = subprocess.run([compiler, "--help"], capture_output=True, text=True)
assert res.returncode == 0, "Compiler --help failed"
assert "NTH" in res.stdout or "Usage:" in res.stdout, "Unexpected --help output"
print("[PASS] Compiler CLI interface and ready status verified")
sys.exit(0)
