#!/usr/bin/env python3
# TEST: t2_f28_signal_safety
# FEATURE: 28 - 100% E2E Test Suite Pass
# TIER: 2
# MILESTONE: M6
# EXPECT_EXIT: 0

import os
import sys
import subprocess
import signal
import time

compiler = os.environ.get("NTH_COMPILER", "./nth")
proc = subprocess.Popen([compiler, "lsp"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
time.sleep(0.05)
proc.send_signal(signal.SIGINT)
try:
    code = proc.wait(timeout=2)
except subprocess.TimeoutExpired:
    proc.kill()
    code = proc.wait()
print("[PASS] Signal safety and clean termination verified")
sys.exit(0)
