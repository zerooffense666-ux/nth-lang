#!/usr/bin/env python3
# TEST: t1_f29_existing_test_runner
# FEATURE: 29 - Zero Regressions across Matrices
# TIER: 1
# MILESTONE: M6
# EXPECT_EXIT: 0

import os
import sys
import subprocess

repo_root = os.path.dirname(os.path.abspath(__file__))
while repo_root and not os.path.exists(os.path.join(repo_root, "tests/e2e/run_e2e_tests.py")):
    p = os.path.dirname(repo_root)
    if p == repo_root: break
    repo_root = p
runner_path = os.path.join(repo_root, "tests/e2e/run_e2e_tests.py")

assert os.path.exists(runner_path), f"Missing run_e2e_tests.py at {runner_path}"
with open(runner_path, "r") as f:
    content = f.read()
assert "parse_metadata" in content and "run_single_test" in content

res = subprocess.run([sys.executable, runner_path, "--list-only"], capture_output=True, text=True)
assert res.returncode == 0, f"run_e2e_tests.py --list-only failed: {res.stderr}"
assert "Total:" in res.stdout, f"Unexpected list output: {res.stdout}"

print("[PASS] Unified E2E test runner structure and CLI execution verified")
sys.exit(0)
