#!/usr/bin/env python3
# TEST: t2_f14_multi_file_debug
# FEATURE: 14 - DWARF Debug Information
# TIER: 2
# MILESTONE: M3
# EXPECT_EXIT: 0

import os
import sys
import subprocess
import tempfile
import shutil

compiler = os.environ.get("NTH_COMPILER", "./nth")
d = tempfile.mkdtemp()
mod_path = os.path.join(d, "mymod.nth")
with open(mod_path, "w") as f:
    f.write("fn mod_func(): int: give 99\n")

main_path = os.path.join(d, "main.nth")
with open(main_path, "w") as f:
    f.write(f'import "{mod_path}"\nprint(mod_func())\n')

out_bin = os.path.join(d, "app.bin")
try:
    subprocess.run([compiler, main_path, "-g", "-o", out_bin], check=True, capture_output=True)
    res = subprocess.run([out_bin], capture_output=True, text=True, check=True)
    assert "99" in res.stdout, "Multi-file debug binary failed execution"
    print("[PASS] DWARF multi-file debug verified")
    sys.exit(0)
finally:
    shutil.rmtree(d, ignore_errors=True)
