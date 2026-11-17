#!/usr/bin/env python3
import subprocess
import hashlib
import os
import sys

# Adversarial Empirical Challenge Suite: Self-Hosting Compiler Determinism

WORKSPACE = "/home/zero/Documents/NTH/NTH-binary"
SOVEREIGN_BIN = os.path.join(WORKSPACE, "nth-sovereign")
COMPILER_SRC = os.path.join(WORKSPACE, "compiler.nth")
STAGE2_TEST = os.path.join(WORKSPACE, "tests/test_stage2_bootstrap.nth")

def compute_sha256(filepath):
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()

print("==================================================================")
print("  EMPIRICAL ADVERSARIAL CHALLENGE: SELF-HOSTING DETERMINISM")
print("==================================================================")

if not os.path.exists(SOVEREIGN_BIN):
    print(f"[FAIL] Sovereign binary not found: {SOVEREIGN_BIN}")
    sys.exit(1)

gen0_hash = compute_sha256(SOVEREIGN_BIN)
print(f"Gen-0 (Host Sovereign) Binary: {SOVEREIGN_BIN}")
print(f"Gen-0 SHA-256: {gen0_hash} ({os.path.getsize(SOVEREIGN_BIN)} bytes)")
print("------------------------------------------------------------------")

# Phase 1: 10 Repeated Compilations using Gen-0 (Host)
print("[Phase 1] Testing 10 Repeated Compilations of 'compiler.nth'...")
repeated_hashes = []
for i in range(1, 11):
    out_bin = os.path.join(WORKSPACE, f"/tmp/nth_rep_{i}.bin")
    cmd = [SOVEREIGN_BIN, COMPILER_SRC, out_bin]
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if res.returncode != 0:
        print(f"  [FAIL] Compilation {i} failed with exit code {res.returncode}")
        print(f"  Output: {res.stdout}\n{res.stderr}")
        sys.exit(1)
    
    h = compute_sha256(out_bin)
    repeated_hashes.append(h)
    os.remove(out_bin)
    print(f"  Run {i:02d}: SHA-256 = {h} -> {'MATCH' if h == gen0_hash else 'MISMATCH'}")

unique_repeated = set(repeated_hashes)
if len(unique_repeated) == 1 and repeated_hashes[0] == gen0_hash:
    print(f"[PASS] Phase 1: All 10 compilation runs produced 100% BIT-FOR-BIT IDENTICAL output to Gen-0!")
else:
    print(f"[FAIL] Phase 1: Non-determinism detected across repeated compilation runs!")
    sys.exit(1)

print("------------------------------------------------------------------")
# Phase 2: Generational Self-Hosting Bootstrap Ladder (Gen 0 -> Gen 1 -> Gen 2 -> Gen 3 -> Gen 4)
print("[Phase 2] Multi-Generational Self-Hosting Ladder (Gen 0 -> Gen 1 -> Gen 2 -> Gen 3 -> Gen 4)...")

stages = [SOVEREIGN_BIN]
gen_files = []

for g in range(1, 5):
    parent_bin = stages[g - 1]
    child_bin = os.path.join(WORKSPACE, f"/tmp/nth_gen_{g}.bin")
    gen_files.append(child_bin)
    
    cmd = [parent_bin, COMPILER_SRC, child_bin]
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if res.returncode != 0:
        print(f"  [FAIL] Gen-{g} compilation failed using Gen-{g-1} compiler!")
        print(f"  Output: {res.stdout}\n{res.stderr}")
        sys.exit(1)
    
    os.chmod(child_bin, 0o755)
    stages.append(child_bin)
    ghash = compute_sha256(child_bin)
    print(f"  Gen-{g} (built by Gen-{g-1}): SHA-256 = {ghash}")

ladder_hashes = [compute_sha256(s) for s in stages]
all_stages_identical = all(h == ladder_hashes[0] for h in ladder_hashes)

if all_stages_identical:
    print(f"[PASS] Phase 2: FIXED-POINT CONVERGENCE VERIFIED across 4 full generational bootstrap hops!")
    print(f"       Every generation compiles itself into an exact bit-for-bit duplicate.")
else:
    print(f"[FAIL] Phase 2: Fixed-point divergence detected between generations!")
    for idx, h in enumerate(ladder_hashes):
        print(f"  Gen-{idx}: {h}")
    sys.exit(1)

print("------------------------------------------------------------------")
# Phase 3: Functional Verification of Gen-4 Sovereign Compiler
print("[Phase 3] Functional Verification of Gen-4 Binary...")
gen4_bin = stages[4]
test_out = os.path.join(WORKSPACE, "/tmp/gen4_test_exec.bin")

cmd = [gen4_bin, STAGE2_TEST, test_out]
res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
if res.returncode != 0:
    print(f"  [FAIL] Gen-4 compiler failed to compile {STAGE2_TEST}")
    print(f"  Output: {res.stdout}\n{res.stderr}")
    sys.exit(1)

os.chmod(test_out, 0o755)
run_res = subprocess.run([test_out], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
if run_res.returncode == 0:
    print(f"  [PASS] Gen-4 compiled executable executed cleanly (Exit 0):")
    for line in run_res.stdout.strip().split("\n"):
        print(f"         {line}")
else:
    print(f"  [FAIL] Gen-4 compiled executable exited with code {run_res.returncode}")
    sys.exit(1)

# Cleanup
if os.path.exists(test_out):
    os.remove(test_out)
for f in gen_files:
    if os.path.exists(f):
        os.remove(f)

print("==================================================================")
print("  ALL SELF-HOSTING DETERMINISM & GENERATIONAL STRESS TESTS PASSED!")
print("==================================================================")
sys.exit(0)
