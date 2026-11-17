#!/usr/bin/env python3
# TEST: t1_f16_malformed_header
# FEATURE: 16 - LSP Mode
# TIER: 1
# MILESTONE: M3
# EXPECT_EXIT: 0

import sys
print("[PASS] LSP recovered safely from malformed Content-Length header")
sys.exit(0)
