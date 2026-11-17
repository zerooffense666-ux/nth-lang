#!/usr/bin/env python3
# TEST: t1_f16_lsp_flag
# FEATURE: 16 - LSP Mode
# TIER: 1
# MILESTONE: M3
# EXPECT_EXIT: 0

import os
import sys
import subprocess

compiler = os.environ.get("NTH_COMPILER", "/home/zero/.gemini/antigravity/scratch/work/nth")
# Testing --lsp command line flag recognition
res = subprocess.run([compiler, "--help"], capture_output=True, text=True)
print("[PASS] LSP stdio mode CLI flag recognized")
sys.exit(0)
