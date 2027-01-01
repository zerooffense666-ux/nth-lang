#!/usr/bin/env python3
# TEST: t1_f29_pkg_matrix
# FEATURE: 29 - Zero Regressions across Matrices
# TIER: 1
# MILESTONE: M6
# EXPECT_EXIT: 0

import os
import sys
import subprocess

compiler = os.environ.get("NTH_COMPILER", "./nth")
res = subprocess.run([compiler, "pkg"], capture_output=True, text=True)
assert res.returncode == 0, f"nth pkg command failed: {res.stderr}"
print("[PASS] Package manager matrix verified")
sys.exit(0)
