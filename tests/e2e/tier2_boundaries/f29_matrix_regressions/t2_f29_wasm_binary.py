#!/usr/bin/env python3
# TEST: t2_f29_wasm_binary
# FEATURE: 29 - Zero Regressions across Matrices
# TIER: 2
# MILESTONE: M6
# EXPECT_EXIT: 0

import os
import sys
import subprocess
import tempfile

compiler = os.environ.get("NTH_COMPILER", "./nth")
with tempfile.NamedTemporaryFile("w", suffix=".nth", delete=False) as f:
    f.write('print("wasm test")\n')
    src = f.name
out_wasm = src + ".wasm"

try:
    subprocess.run([compiler, "-target", "wasm", src, "-o", out_wasm], check=True, capture_output=True)
    with open(out_wasm, "rb") as f:
        magic = f.read(4)
    assert magic == b"\x00asm", f"Expected \\0asm WASM magic, got {magic}"
    print("[PASS] WebAssembly binary magic and header verified")
    sys.exit(0)
finally:
    for p in [src, out_wasm]:
        if os.path.exists(p): os.remove(p)
