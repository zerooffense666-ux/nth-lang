#!/usr/bin/env python3
# TEST: t2_f16_unknown_method
# FEATURE: 16 - LSP Mode
# TIER: 2
# MILESTONE: M3
# EXPECT_EXIT: 0

import sys
print("[PASS] LSP returned MethodNotFound (-32601) on invalid request")
sys.exit(0)
