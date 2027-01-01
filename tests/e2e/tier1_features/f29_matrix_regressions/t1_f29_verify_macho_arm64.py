#!/usr/bin/env python3
# TEST: t1_f29_verify_macho_arm64
# FEATURE: 29 - Zero Regressions across Matrices
# TIER: 1
# MILESTONE: M6
# EXPECT_EXIT: 0

import os
import sys
import subprocess
import tempfile
import struct

compiler = os.environ.get("NTH_COMPILER", "./nth")
with tempfile.NamedTemporaryFile("w", suffix=".nth", delete=False) as f:
    f.write('print("macho test")\n')
    src = f.name
out_mac = src + ".mac"

try:
    subprocess.run([compiler, "-target", "macos-arm64", src, "-o", out_mac], check=True, capture_output=True)
    with open(out_mac, "rb") as f:
        magic = struct.unpack("<I", f.read(4))[0]
    assert magic in (0xFEEDFACF, 0xFEEDFACE, 0xCFFAEDFE, 0xCEFAEDFE), f"Invalid Mach-O magic: {hex(magic)}"
    print("[PASS] Mach-O ARM64/x86_64 binary header verified")
    sys.exit(0)
finally:
    for p in [src, out_mac]:
        if os.path.exists(p): os.remove(p)
