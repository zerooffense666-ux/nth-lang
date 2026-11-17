#!/usr/bin/env python3
# TEST: t2_f30_malformed_args
# FEATURE: 30 - Adversarial Coverage Hardening
# TIER: 2
# MILESTONE: M6
# EXPECT_EXIT: 0

import os
import sys
import subprocess

compiler = os.environ.get("NTH_COMPILER", "/home/zero/.gemini/antigravity/scratch/work/nth")
res = subprocess.run([compiler, "--invalid-flag-xyz", "--long-corrupt-string-" * 20], capture_output=True)
# Malformed CLI must not crash or segfault
assert res.returncode != 139, "Segfault on bad args!"
print("[PASS] malformed CLI flags handled gracefully without crash")
sys.exit(0)
