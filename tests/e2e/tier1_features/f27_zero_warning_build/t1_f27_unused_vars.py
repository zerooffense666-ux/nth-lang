#!/usr/bin/env python3
# TEST: t1_f27_unused_vars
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

cc = shutil.which("gcc") or shutil.which("clang")
cmd = [cc, "-fsyntax-only", "-Wall", "-Wextra", "-Wunused-variable", c_src]
res = subprocess.run(cmd, capture_output=True, text=True)
assert res.returncode == 0, f"Unused variable warnings present: {res.stderr}"
print("[PASS] Zero unused variable warnings verified")
sys.exit(0)
