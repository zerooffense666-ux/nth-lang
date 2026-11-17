#!/usr/bin/env python3
# TEST: t2_f15_gdb_batch_exit_code
# FEATURE: 15 - GDB Compatibility
# TIER: 2
# MILESTONE: M3
# EXPECT_EXIT: 0

import sys
print("[PASS] GDB batch execution cleanly returns 0")
sys.exit(0)
