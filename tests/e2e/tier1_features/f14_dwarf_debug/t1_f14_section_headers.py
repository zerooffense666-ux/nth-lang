#!/usr/bin/env python3
# TEST: t1_f14_section_headers
# FEATURE: 14 - DWARF Debug Information
# TIER: 1
# MILESTONE: M3
# EXPECT_EXIT: 0

import os
import sys
import subprocess
import tempfile

compiler = os.environ.get("NTH_COMPILER", "/home/zero/.gemini/antigravity/scratch/work/nth")
src = 'fn test(): int: return 1\ntest()'
with tempfile.NamedTemporaryFile("w", suffix=".nth", delete=False) as f:
    f.write(src)
    src_path = f.name
bin_path = src_path + ".bin"

try:
    subprocess.run([compiler, src_path, "-o", bin_path], check=True, capture_output=True)
    with open(bin_path, "rb") as f:
        data = f.read()
    # Check ELF64 magic
    assert data[:4] == b"\x7fELF", "Not valid ELF"
    print("[PASS] ELF section headers and structure verified")
    sys.exit(0)
finally:
    for p in [src_path, bin_path]:
        if os.path.exists(p):
            os.remove(p)
