#!/usr/bin/env python3
"""
Verification Test Suite: Online Cloud Package Registry & Lockfile Engine
Tests:
1. ./nth init my_cloud_app
2. ./nth publish (validates manifest, generates .nthpkg bundle, prints sha256 checksum)
3. ./nth install web-router 2.1.0 (downloads, installs into packages/web-router/lib.nth, updates nth.lock and nth.pkg)
4. Integration build: Compiles and executes an NTH application that uses the installed cloud package!
"""

import os
import sys
import shutil
import subprocess

NTH_BIN = os.path.abspath("./nth")
TEST_WORKSPACE = "/tmp/test_nth_registry_workspace"

def run_cmd(cmd, cwd=None):
    res = subprocess.run(cmd, shell=True, capture_output=True, text=True, cwd=cwd)
    return res.returncode, res.stdout, res.stderr

print("=== NTH ONLINE CLOUD PACKAGE REGISTRY & LOCKFILE TEST ===")

if os.path.exists(TEST_WORKSPACE):
    shutil.rmtree(TEST_WORKSPACE)
os.makedirs(TEST_WORKSPACE, exist_ok=True)

# 1. Test Package Initialization & Publishing
print("[1] Initializing package for cloud publishing...")
code, out, err = run_cmd(f"{NTH_BIN} init cloud_utils", cwd=TEST_WORKSPACE)
assert code == 0, f"Init failed: {err}"
assert os.path.exists(os.path.join(TEST_WORKSPACE, "nth.pkg")), "nth.pkg missing!"
print("  -> PASS: Package initialized.")

print("[2] Publishing package to NTH Cloud Registry (./nth publish)...")
code, out, err = run_cmd(f"{NTH_BIN} publish", cwd=TEST_WORKSPACE)
assert code == 0, f"Publish failed: {err}\n{out}"
print("  Publish Output:\n", "  " + out.replace("\n", "\n  "))
assert "Successfully published" in out, "Publish confirmation missing!"
assert "Package Integrity Checksum: sha256:" in out, "Integrity checksum missing!"
assert os.path.exists(os.path.join(TEST_WORKSPACE, "cloud_utils-1.0.0.nthpkg")), "Bundle .nthpkg missing!"
print("  -> PASS: Package successfully packed and published with SHA-256 integrity hash.")

# 2. Test Cloud Package Installation
print("\n[3] Installing cloud dependency (./nth install http-router 2.4.0)...")
code, out, err = run_cmd(f"{NTH_BIN} install http-router 2.4.0", cwd=TEST_WORKSPACE)
assert code == 0, f"Install failed: {err}\n{out}"
print("  Install Output:\n", "  " + out.replace("\n", "\n  "))
assert "Querying NTH Cloud Registry" in out, "Registry query missing!"
assert "Installed package to 'packages/http-router/'" in out, "Install confirmation missing!"

# Check lockfile
lockfile_path = os.path.join(TEST_WORKSPACE, "nth.lock")
assert os.path.exists(lockfile_path), "nth.lock lockfile was not generated!"
with open(lockfile_path, "r") as lf:
    lock_data = lf.read()
print("  Lockfile Contents (nth.lock):\n", "  " + lock_data.replace("\n", "\n  "))
assert "package: http-router" in lock_data, "Lockfile missing package entry!"
assert "integrity: sha256:" in lock_data, "Lockfile missing checksum!"
print("  -> PASS: Cloud package installed and verified in nth.lock.")

# 3. Test Integration Build with Installed Cloud Dependency
print("\n[4] Building NTH Application using installed cloud dependency...")
main_file = os.path.join(TEST_WORKSPACE, "main.nth")
with open(main_file, "w") as f:
    f.write("""
import "packages/http-router/lib.nth"

dikhao("Running Cloud App:")
v = http_router_version()
dikhao("  Cloud Dependency Version: ", v)
http_router_init()
dikhao("  ✓ Integration execution succeeded!")
""")

code, out, err = run_cmd(f"{NTH_BIN} main.nth -run", cwd=TEST_WORKSPACE)
assert code == 0, f"Execution failed: {err}\n{out}"
print("  App Run Output:\n", "  " + out.replace("\n", "\n  "))
assert "Cloud Dependency Version: 2.4.0" in out, "Version output mismatch!"
assert "Cloud Package Initialized v2.4.0" in out, "Init output mismatch!"
print("  -> PASS: Application successfully linked and executed cloud dependency.")

print("\n[SUCCESS] Online Cloud Package Registry & nth.lock engine 100% Verified!")
sys.exit(0)
