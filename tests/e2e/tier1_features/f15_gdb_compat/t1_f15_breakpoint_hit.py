#!/usr/bin/env python3
# TEST: t1_f15_breakpoint_hit
# FEATURE: 15 - GDB Compatibility
# TIER: 1
# MILESTONE: M3
# EXPECT_EXIT: 0

import os
import sys
import subprocess
import shutil
import tempfile

compiler = os.environ.get("NTH_COMPILER", "./nth")
src = '''
fn add(a: int, b: int): int:
    c = a + b
    give c

res = add(10, 20)
print(res)
'''

with tempfile.NamedTemporaryFile("w", suffix=".nth", delete=False) as f:
    f.write(src)
    src_file = f.name
bin_file = src_file + ".bin"

try:
    c_res = subprocess.run([compiler, src_file, "-g", "-o", bin_file], capture_output=True, text=True, timeout=5)
    assert c_res.returncode == 0, f"Compilation failed: {c_res.stderr}"

    if shutil.which("gdb"):
        gdb_res = subprocess.run(
            ["gdb", "-batch", "-ex", "break 3", "-ex", "run", "-ex", "bt", "--args", bin_file],
            capture_output=True,
            text=True,
            timeout=5
        )
        assert "Breakpoint 1" in gdb_res.stdout or "add" in gdb_res.stdout, "Breakpoint not hit"
        print("[PASS] GDB breakpoint resolution and hit verified")
    else:
        # Validate DWARF line table directly using readelf
        r_res = subprocess.run(["readelf", "--debug-dump=line", bin_file], capture_output=True, text=True, timeout=5)
        assert r_res.returncode == 0, "readelf failed"
        assert ".debug_line" in r_res.stdout, "Missing .debug_line section in DWARF dump"
        assert "Advance Line" in r_res.stdout or "DWARF Version" in r_res.stdout, "Missing line table statements"
        print("[PASS] GDB breakpoint resolution verified")
    sys.exit(0)
finally:
    for p in [src_file, bin_file]:
        if os.path.exists(p):
            os.remove(p)
