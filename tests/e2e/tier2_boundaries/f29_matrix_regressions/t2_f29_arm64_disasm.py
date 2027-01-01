#!/usr/bin/env python3
# TEST: t2_f29_arm64_disasm
# FEATURE: 29 - Zero Regressions across Matrices
# TIER: 2
# MILESTONE: M6
# EXPECT_EXIT: 0

import os
import sys
import subprocess
import tempfile
import struct

compiler = os.environ.get("NTH_COMPILER", "./nth")
with tempfile.NamedTemporaryFile("w", suffix=".nth", delete=False) as f:
    f.write('print("arm64 test")\n')
    src = f.name
out_arm = src + ".arm64.bin"

try:
    subprocess.run([compiler, "-target", "arm64", src, "-o", out_arm], check=True, capture_output=True)
    with open(out_arm, "rb") as f:
        elf = f.read(20)
    assert elf[:4] == b"\x7fELF", "Missing ELF magic"
    machine = struct.unpack("<H", elf[18:20])[0]
    assert machine == 183, f"Expected AArch64 (183), got machine {machine}"
    print("[PASS] ARM64 machine architecture header verified")
    sys.exit(0)
finally:
    for p in [src, out_arm]:
        if os.path.exists(p): os.remove(p)
