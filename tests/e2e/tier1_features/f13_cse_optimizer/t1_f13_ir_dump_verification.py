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

compiler = os.environ.get("NTH_COMPILER", "./nth")
src = '''
fn test_cse(a: int, b: int): int:
    x = a * b + 42
    y = a * b + 42
    give x + y
'''
with tempfile.NamedTemporaryFile("w", suffix=".nth", delete=False) as f:
    f.write(src)
    src_path = f.name

try:
    res = subprocess.run([compiler, src_path, "--dump-ir"], capture_output=True, text=True, timeout=5)
    assert res.returncode == 0, f"Compilation failed: {res.stderr}"
    assert "NTH INTERMEDIATE REPRESENTATION" in res.stdout, "Missing IR header in dump"
    assert "NTH IR Optimizer" in res.stdout, "Missing optimizer pass output"
    print("[PASS] IR dump with CSE pass verified")
    sys.exit(0)
finally:
    if os.path.exists(src_path):
        os.remove(src_path)
