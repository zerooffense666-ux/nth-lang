#!/usr/bin/env python3
# TEST: t1_f16_lsp_flag
# FEATURE: 16 - LSP Mode
# TIER: 1
# MILESTONE: M3
# EXPECT_EXIT: 0

import os
import sys
import subprocess

compiler = os.environ.get("NTH_COMPILER", "./nth")
# 1. Verify LSP command appears in --help
h_res = subprocess.run([compiler, "--help"], capture_output=True, text=True, timeout=5)
assert h_res.returncode == 0, "Compiler --help failed"
assert "lsp" in h_res.stdout, "LSP mode missing from --help"

# 2. Launch LSP mode and close stdin to verify clean exit
proc = subprocess.Popen(
    [compiler, "lsp"],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
    text=True
)
proc.stdin.close()
proc.wait(timeout=3)
assert proc.returncode in (0, -15), f"LSP daemon unexpected exit code: {proc.returncode}"

print("[PASS] LSP stdio mode CLI flag recognized")
sys.exit(0)
