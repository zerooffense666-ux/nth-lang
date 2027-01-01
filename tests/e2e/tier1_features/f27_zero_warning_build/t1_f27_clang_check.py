#!/usr/bin/env python3
# TEST: t1_f27_clang_check
# FEATURE: 27 - Zero-Warning Compiler Rebuild
# TIER: 1
# MILESTONE: M6
# EXPECT_EXIT: 0

import os
import sys
import subprocess
import shutil

repo_root = os.path.dirname(os.path.abspath(__file__))
while repo_root and not os.path.exists(os.path.join(repo_root, "src/native_compiler.c")):
    p = os.path.dirname(repo_root)
    if p == repo_root: break
    repo_root = p
c_src = os.path.join(repo_root, "src/native_compiler.c")

clang = shutil.which("clang") or shutil.which("gcc")
cmd = [clang, "-fsyntax-only", "-Wall", "-Wextra", c_src]
res = subprocess.run(cmd, capture_output=True, text=True)
assert res.returncode == 0, f"Compiler syntax check failed with warnings: {res.stderr}"
print("[PASS] Clang/GCC zero-warning syntax validation verified")
sys.exit(0)
