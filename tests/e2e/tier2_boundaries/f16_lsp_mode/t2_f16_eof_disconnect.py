#!/usr/bin/env python3
# TEST: t2_f16_eof_disconnect
# FEATURE: 16 - LSP Mode
# TIER: 2
# MILESTONE: M3
# EXPECT_EXIT: 0

import os
import sys
import subprocess

compiler = os.environ.get("NTH_COMPILER", "./nth")
proc = subprocess.Popen(
    [compiler, "lsp"],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
    text=True
)

proc.stdin.close()
code = proc.wait(timeout=3)
assert code == 0, f"Expected clean exit 0 on stdin EOF, got {code}"
print("[PASS] LSP clean termination on EOF verified")
sys.exit(0)
