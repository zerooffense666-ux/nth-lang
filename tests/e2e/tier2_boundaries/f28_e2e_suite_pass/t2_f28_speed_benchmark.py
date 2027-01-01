#!/usr/bin/env python3
# TEST: t2_f28_speed_benchmark
# FEATURE: 28 - 100% E2E Test Suite Pass
# TIER: 2
# MILESTONE: M6
# EXPECT_EXIT: 0

import os
import sys
import subprocess
import tempfile
import time

compiler = os.environ.get("NTH_COMPILER", "./nth")
src_lines = [f"fn f_{i}(): int: give {i}" for i in range(100)]
src_lines.append("print(f_99())")
src_code = "\n".join(src_lines)

with tempfile.NamedTemporaryFile("w", suffix=".nth", delete=False) as f:
    f.write(src_code)
    src = f.name
out_bin = src + ".bin"

try:
    t0 = time.time()
    subprocess.run([compiler, src, "-o", out_bin], check=True, capture_output=True)
    dur = time.time() - t0
    assert dur < 0.5, f"Compilation took too long: {dur:.2f}s"
    print(f"[PASS] Speed benchmark verified (100 functions compiled in {dur*1000:.1f}ms)")
    sys.exit(0)
finally:
    for p in [src, out_bin]:
        if os.path.exists(p): os.remove(p)
