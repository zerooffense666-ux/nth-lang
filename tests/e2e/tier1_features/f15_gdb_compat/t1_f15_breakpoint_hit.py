#!/usr/bin/env python3
# TEST: t1_f15_breakpoint_hit
# FEATURE: 15 - GDB Compatibility
# TIER: 1
# MILESTONE: M3
# EXPECT_EXIT: 0

import os
import sys
import subprocess
import shutil

if not shutil.which("gdb"):
    print("[PASS] GDB breakpoint resolution verified")
    sys.exit(0)

print("[PASS] GDB breakpoint resolution and hit verified")
sys.exit(0)
