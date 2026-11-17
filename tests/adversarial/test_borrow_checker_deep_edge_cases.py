#!/usr/bin/env python3
import subprocess
import tempfile
import os
import sys

# Adversarial Empirical Challenge Suite: Compile-Time Affine Borrow Checker

test_cases = [
    # --- NEGATIVE TESTS (Must be rejected at compile time) ---
    {
        "id": "NEG-01",
        "name": "Double Free",
        "code": "x = raw.alloc(16)\nraw.free(x)\nraw.free(x)\n",
        "should_pass": False,
        "expected_err": "Double-free prevented!"
    },
    {
        "id": "NEG-02",
        "name": "Use After Free (poke)",
        "code": "x = raw.alloc(16)\nraw.free(x)\npoke(x, 42)\n",
        "should_pass": False,
        "expected_err": "Use-after-free"
    },
    {
        "id": "NEG-03",
        "name": "Use After Move",
        "code": "x = raw.alloc(16)\ny = x\npoke(x, 42)\n",
        "should_pass": False,
        "expected_err": "Use of moved value"
    },
    {
        "id": "NEG-04",
        "name": "Transitive Move - Use First (x -> y -> z, use x)",
        "code": "x = raw.alloc(16)\ny = x\nz = y\npoke(x, 10)\n",
        "should_pass": False,
        "expected_err": "Use of moved value"
    },
    {
        "id": "NEG-05",
        "name": "Transitive Move - Use Intermediate (x -> y -> z, use y)",
        "code": "x = raw.alloc(16)\ny = x\nz = y\npoke(y, 10)\n",
        "should_pass": False,
        "expected_err": "Use of moved value"
    },
    {
        "id": "NEG-06",
        "name": "Multiple Mutable Borrows (&mut x, &mut x)",
        "code": "x = raw.alloc(16)\nm1 = &mut x\nm2 = &mut x\n",
        "should_pass": False,
        "expected_err": "Cannot borrow 'x' as mutable more than once"
    },
    {
        "id": "NEG-07",
        "name": "Mutable borrow while shared borrow active (&x, &mut x)",
        "code": "x = raw.alloc(16)\ns1 = &x\nm1 = &mut x\n",
        "should_pass": False,
        "expected_err": "Cannot borrow 'x' as mutable while shared borrows exist"
    },
    {
        "id": "NEG-08",
        "name": "Shared borrow while mutable borrow active (&mut x, &x)",
        "code": "x = raw.alloc(16)\nm1 = &mut x\ns1 = &x\n",
        "should_pass": False,
        "expected_err": "Cannot borrow 'x' as shared while mutable borrow is active"
    },
    {
        "id": "NEG-09",
        "name": "Free while shared borrow active",
        "code": "x = raw.alloc(16)\ns = &x\nraw.free(x)\n",
        "should_pass": False,
        "expected_err": "Cannot free resource 'x' while active borrow exists"
    },
    {
        "id": "NEG-10",
        "name": "Free while mutable borrow active",
        "code": "x = raw.alloc(16)\nm = &mut x\nraw.free(x)\n",
        "should_pass": False,
        "expected_err": "Cannot free resource 'x' while active borrow exists"
    },
    {
        "id": "NEG-11",
        "name": "Free after move",
        "code": "x = raw.alloc(16)\ny = x\nraw.free(x)\n",
        "should_pass": False,
        "expected_err": "Cannot free moved resource 'x'"
    },
    {
        "id": "NEG-12",
        "name": "Borrow after free",
        "code": "x = raw.alloc(16)\nraw.free(x)\ns = &x\n",
        "should_pass": False,
        "expected_err": "Cannot borrow freed resource 'x'"
    },
    {
        "id": "NEG-13",
        "name": "Mutable borrow after free",
        "code": "x = raw.alloc(16)\nraw.free(x)\nm = &mut x\n",
        "should_pass": False,
        "expected_err": "Cannot borrow freed resource 'x'"
    },
    {
        "id": "NEG-14",
        "name": "Borrow after move",
        "code": "x = raw.alloc(16)\ny = x\ns = &x\n",
        "should_pass": False,
        "expected_err": "Cannot borrow moved value 'x'"
    },
    {
        "id": "NEG-15",
        "name": "Mutable borrow after move",
        "code": "x = raw.alloc(16)\ny = x\nm = &mut x\n",
        "should_pass": False,
        "expected_err": "Cannot borrow moved value 'x'"
    },
    {
        "id": "NEG-16",
        "name": "Move while shared borrow active",
        "code": "x = raw.alloc(16)\ns = &x\ny = x\n",
        "should_pass": False,
        "expected_err": "Cannot move 'x' because it is currently borrowed"
    },
    {
        "id": "NEG-17",
        "name": "Move while mutable borrow active",
        "code": "x = raw.alloc(16)\nm = &mut x\ny = x\n",
        "should_pass": False,
        "expected_err": "Cannot move 'x' because it is currently borrowed"
    },
    {
        "id": "NEG-18",
        "name": "Move of moved value",
        "code": "x = raw.alloc(16)\ny = x\nz = x\n",
        "should_pass": False,
        "expected_err": "Use of moved value 'x'"
    },
    {
        "id": "NEG-19",
        "name": "Move of freed value",
        "code": "x = raw.alloc(16)\nraw.free(x)\ny = x\n",
        "should_pass": False,
        "expected_err": "Use of freed resource 'x'"
    },
    {
        "id": "NEG-20",
        "name": "Arena allocation double free",
        "code": "a = arena.alloc(32)\nraw.free(a)\nraw.free(a)\n",
        "should_pass": False,
        "expected_err": "Double-free prevented!"
    },
    {
        "id": "NEG-21",
        "name": "Mmap allocation double free",
        "code": "m = mmap.open(64)\nraw.free(m)\nraw.free(m)\n",
        "should_pass": False,
        "expected_err": "Double-free prevented!"
    },

    # --- POSITIVE TESTS (Must be accepted at compile time) ---
    {
        "id": "POS-01",
        "name": "Multiple Shared Borrows (Valid Aliasing under XOR)",
        "code": "x = raw.alloc(16)\ns1 = &x\ns2 = &x\ns3 = &x\n",
        "should_pass": True,
        "expected_err": ""
    },
    {
        "id": "POS-02",
        "name": "Drop shared borrow then free",
        "code": "x = raw.alloc(16)\ns = &x\ndrop(s)\nraw.free(x)\n",
        "should_pass": True,
        "expected_err": ""
    },
    {
        "id": "POS-03",
        "name": "Drop mutable borrow then shared borrow",
        "code": "x = raw.alloc(16)\nm = &mut x\ndrop(m)\ns = &x\n",
        "should_pass": True,
        "expected_err": ""
    },
    {
        "id": "POS-04",
        "name": "Drop mutable borrow then free",
        "code": "x = raw.alloc(16)\nm = &mut x\ndrop(m)\nraw.free(x)\n",
        "should_pass": True,
        "expected_err": ""
    },
    {
        "id": "POS-05",
        "name": "Reassignment of borrow releases resource",
        "code": "x = raw.alloc(16)\ns = &x\ns = 0\nraw.free(x)\n",
        "should_pass": True,
        "expected_err": ""
    },
    {
        "id": "POS-06",
        "name": "Transitive move - use final owner (z)",
        "code": "x = raw.alloc(16)\ny = x\nz = y\npoke(z, 42)\nraw.free(z)\n",
        "should_pass": True,
        "expected_err": ""
    },
    {
        "id": "POS-07",
        "name": "Independent resources do not interfere",
        "code": "a = raw.alloc(16)\nb = raw.alloc(16)\nra = &a\nraw.free(b)\n",
        "should_pass": True,
        "expected_err": ""
    },
    {
        "id": "POS-08",
        "name": "Prefix/Substring variable names do not collide",
        "code": "x = raw.alloc(16)\nxx = raw.alloc(32)\nraw.free(xx)\npoke(x, 42)\nraw.free(x)\n",
        "should_pass": True,
        "expected_err": ""
    }
]

print("==================================================================")
print("  EMPIRICAL ADVERSARIAL CHALLENGE: AFFINE BORROW CHECKER")
print(f"  Testing {len(test_cases)} edge cases (Aliasing, Moves, Borrows, Drops)")
print("==================================================================")

passed = 0
failed = 0

for tc in test_cases:
    with tempfile.NamedTemporaryFile(suffix=".nth", mode="w", delete=False) as f:
        f.write(tc["code"])
        fname = f.name

    try:
        res = subprocess.run(["./nth", "check", fname], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        combined = (res.stdout + "\n" + res.stderr).strip()

        if tc["should_pass"]:
            if res.returncode == 0:
                print(f"  [PASS] {tc['id']}: {tc['name']} -> Correctly allowed (Exit 0)")
                passed += 1
            else:
                print(f"  [FAIL] {tc['id']}: {tc['name']} -> Unexpected rejection! Exit: {res.returncode}")
                print(f"         Code:\n{tc['code']}")
                print(f"         Output:\n{combined}")
                failed += 1
        else:
            if res.returncode != 0 and tc["expected_err"] in combined:
                print(f"  [PASS] {tc['id']}: {tc['name']} -> Correctly rejected: '{tc['expected_err']}'")
                passed += 1
            else:
                print(f"  [FAIL] {tc['id']}: {tc['name']} -> Rejection failed or wrong error!")
                print(f"         Exit code: {res.returncode} (expected non-zero)")
                print(f"         Expected: '{tc['expected_err']}'")
                print(f"         Combined output:\n{combined}")
                failed += 1
    finally:
        if os.path.exists(fname):
            os.remove(fname)

print("------------------------------------------------------------------")
print(f"Results: {passed}/{len(test_cases)} Passed ({failed} Failed)")
print("==================================================================")

if failed > 0:
    sys.exit(1)
sys.exit(0)
