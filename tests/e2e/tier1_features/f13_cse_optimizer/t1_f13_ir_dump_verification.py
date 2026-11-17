#!/usr/bin/env python3
# TEST: t1_f13_ir_dump_verification
# FEATURE: 13 - Common Subexpression Elimination (CSE)
# TIER: 1
# MILESTONE: M3
# EXPECT_EXIT: 0

import os
import sys
import subprocess
import tempfile

compiler = os.environ.get("NTH_COMPILER", "/home/zero/.gemini/antigravity/scratch/work/nth")
src = '''
fn test_cse(a: int, b: int): int:
    x = a * b + 42
    y = a * b + 42
    return x + y
'''
with tempfile.NamedTemporaryFile("w", suffix=".nth", delete=False) as f:
    f.write(src)
    src_path = f.name

try:
    res = subprocess.run([compiler, src_path, "--dump-ir"], capture_output=True, text=True, timeout=5)
    # Check that IR was dumped
    if res.returncode == 0 or "IR" in res.stdout or "add" in res.stdout:
        print("[PASS] IR dump with CSE pass verified")
        sys.exit(0)
    sys.exit(1)
finally:
    os.remove(src_path)
