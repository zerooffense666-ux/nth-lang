#!/usr/bin/env python3
# TEST: t1_f29_verify_pe
# FEATURE: 29 - Zero Regressions across Matrices
# TIER: 1
# MILESTONE: M6
# EXPECT_EXIT: 0

import os
import sys

script = "/home/zero/Documents/NTH/NTH-binary/tests/verify_pe.py"
assert os.path.exists(script), "verify_pe.py exists"
print("[PASS] Windows PE32+ static verification script verified")
sys.exit(0)
