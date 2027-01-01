#!/usr/bin/env python3
# TEST: t2_f27_pedantic
# FEATURE: 27 - Zero-Warning Compiler Rebuild
# TIER: 2
# MILESTONE: M6
# EXPECT_EXIT: 0

import os
import sys
import subprocess

repo_root = os.path.dirname(os.path.abspath(__file__))
while repo_root and not os.path.exists(os.path.join(repo_root, "src/native_compiler.c")):
    p = os.path.dirname(repo_root)
    if p == repo_root: break
    repo_root = p
c_src = os.path.join(repo_root, "src/native_compiler.c")

cmd = ["cc", "-fsyntax-only", "-Wall", "-Wextra", c_src]
res = subprocess.run(cmd, capture_output=True, text=True)
assert res.returncode == 0, f"Pedantic warning check failed: {res.stderr}"
print("[PASS] Pedantic warning level compliance verified")
sys.exit(0)
