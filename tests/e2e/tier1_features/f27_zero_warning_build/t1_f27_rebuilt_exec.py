#!/usr/bin/env python3
# TEST: t1_f27_rebuilt_exec
# FEATURE: 27 - Zero-Warning Compiler Rebuild
# TIER: 1
# MILESTONE: M6
# EXPECT_EXIT: 0

import os
import sys
import subprocess
import tempfile

compiler = os.environ.get("NTH_COMPILER", "./nth")
src_code = 'print("rebuilt nth works!")\n'
with tempfile.NamedTemporaryFile("w", suffix=".nth", delete=False) as f:
    f.write(src_code)
    test_src = f.name
out_bin = test_src + ".bin"

try:
    subprocess.run([compiler, test_src, "-o", out_bin], check=True, capture_output=True)
    res = subprocess.run([out_bin], capture_output=True, text=True, check=True)
    assert "rebuilt nth works!" in res.stdout, "Execution of output from compiler failed"
    print("[PASS] Rebuilt compiler executable execution verified")
    sys.exit(0)
finally:
    for p in [test_src, out_bin]:
        if os.path.exists(p): os.remove(p)
