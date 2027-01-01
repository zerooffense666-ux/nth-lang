#!/usr/bin/env python3
# TEST: t2_f27_rebuild_hash
# FEATURE: 27 - Zero-Warning Compiler Rebuild
# TIER: 2
# MILESTONE: M6
# EXPECT_EXIT: 0

import os
import sys
import hashlib
import subprocess
import tempfile

repo_root = os.path.dirname(os.path.abspath(__file__))
while repo_root and not os.path.exists(os.path.join(repo_root, "src/native_compiler.c")):
    p = os.path.dirname(repo_root)
    if p == repo_root:
        break
    repo_root = p
c_src = os.path.join(repo_root, "src/native_compiler.c")

with tempfile.TemporaryDirectory() as td:
    b1 = os.path.join(td, "nth_b1")
    b2 = os.path.join(td, "nth_b2")
    cmd1 = ["gcc", "-O0", "-Wall", "-Wextra", c_src, "-o", b1]
    cmd2 = ["gcc", "-O0", "-Wall", "-Wextra", c_src, "-o", b2]
    r1 = subprocess.run(cmd1, capture_output=True, text=True)
    assert r1.returncode == 0, f"Rebuild 1 failed: {r1.stderr}"
    assert r1.stderr.strip() == "", f"Unexpected compiler warnings: {r1.stderr}"
    r2 = subprocess.run(cmd2, capture_output=True, text=True)
    assert r2.returncode == 0, f"Rebuild 2 failed: {r2.stderr}"
    with open(b1, "rb") as f1, open(b2, "rb") as f2:
        h1 = hashlib.sha256(f1.read()).hexdigest()
        h2 = hashlib.sha256(f2.read()).hexdigest()
    assert h1 == h2, f"Non-deterministic rebuild: {h1} != {h2}"
    print(f"[PASS] Deterministic zero-warning rebuild verified (SHA256: {h1[:16]}...)")
sys.exit(0)
