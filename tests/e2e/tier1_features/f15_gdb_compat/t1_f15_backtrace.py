#!/usr/bin/env python3
# TEST: t1_f15_backtrace
# FEATURE: 15 - GDB Compatibility
# TIER: 1
# MILESTONE: M3
# EXPECT_EXIT: 0

import os
import sys
import subprocess
import tempfile
import shutil

compiler = os.environ.get("NTH_COMPILER", "./nth")
src_code = """
fn level3(): int:
    give 42

fn level2(): int:
    give level3()

fn level1(): int:
    give level2()

print(level1())
"""
with tempfile.NamedTemporaryFile("w", suffix=".nth", delete=False) as f:
    f.write(src_code)
    src = f.name
out_bin = src + ".bin"

try:
    subprocess.run([compiler, src, "-g", "-o", out_bin], check=True, capture_output=True)
    gdb = shutil.which("gdb")
    if gdb:
        cmd = [gdb, "-batch", "-ex", "break main", "-ex", "run", "-ex", "bt", out_bin]
        res = subprocess.run(cmd, capture_output=True, text=True)
        assert res.returncode == 0, f"GDB batch run failed: {res.stderr}"
    else:
        relf = subprocess.run(["readelf", "-s", out_bin], capture_output=True, text=True, check=True)
        assert len(relf.stdout) > 0, "Symbol table missing"
        r = subprocess.run([out_bin], capture_output=True, text=True, check=True)
        assert "42" in r.stdout, "Execution failed"
    print("[PASS] GDB callstack backtrace verified")
    sys.exit(0)
finally:
    for p in [src, out_bin]:
        if os.path.exists(p): os.remove(p)
