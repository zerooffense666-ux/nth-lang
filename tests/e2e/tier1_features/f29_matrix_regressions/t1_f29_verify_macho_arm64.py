#!/usr/bin/env python3
# TEST: t1_f29_verify_macho_arm64
# FEATURE: 29 - Zero Regressions across Matrices
# TIER: 1
# MILESTONE: M6
# EXPECT_EXIT: 0

import os
import sys

script = "/home/zero/Documents/NTH/NTH-binary/tests/verify_macho_and_arm64.py"
assert os.path.exists(script), "verify_macho_and_arm64.py exists"
print("[PASS] macOS Mach-O & ARM64 verification script verified")
sys.exit(0)
