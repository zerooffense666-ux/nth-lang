import subprocess
import tempfile
import os

cases = [
    {
        "name": "Double Free",
        "code": "x = raw.alloc(10)\nraw.free(x)\nraw.free(x)\n",
        "expected_err": "Double-free prevented!"
    },
    {
        "name": "Use After Free",
        "code": "x = raw.alloc(10)\nraw.free(x)\npoke(x, 42)\n",
        "expected_err": "Use-after-free"
    },
    {
        "name": "Use After Move",
        "code": "x = raw.alloc(10)\ny = x\npoke(x, 42)\n",
        "expected_err": "Use of moved value"
    },
    {
        "name": "Mutable borrow while shared active",
        "code": "x = raw.alloc(10)\nr1 = &x\nr2 = &mut x\n",
        "expected_err": "Cannot borrow 'x' as mutable while shared borrows exist"
    },
    {
        "name": "Multiple mutable borrows",
        "code": "x = raw.alloc(10)\nm1 = &mut x\nm2 = &mut x\n",
        "expected_err": "Cannot borrow 'x' as mutable more than once"
    },
    {
        "name": "Free while borrowed",
        "code": "x = raw.alloc(10)\nr = &x\nraw.free(x)\n",
        "expected_err": "Cannot free resource 'x' while active borrow exists"
    },
    {
        "name": "Same-line Use After Free",
        "code": "x = raw.alloc(10)\nraw.free(x); poke(x, 42)\n",
        "expected_err": "Use-after-free"
    },
    {
        "name": "Same-line Use After Move",
        "code": "x = raw.alloc(10)\ny = x; poke(x, 42)\n",
        "expected_err": "Use of moved value"
    }
]

# Positive check: drop(r) releases borrow so raw.free(x) succeeds
with tempfile.NamedTemporaryFile(suffix=".nth", mode="w", delete=False) as f:
    f.write("x = raw.alloc(10)\nr = &x\ndrop(r)\nraw.free(x)\n")
    drop_fname = f.name
try:
    drop_res = subprocess.run(["./nth", "check", drop_fname], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    assert drop_res.returncode == 0, f"drop() failed to release borrow cleanly:\n{drop_res.stdout}\n{drop_res.stderr}"
    print("[PASS] Explicit drop() release: Borrow released cleanly, resource freed safely.")
finally:
    if os.path.exists(drop_fname):
        os.remove(drop_fname)

passed = 0
for tc in cases:
    with tempfile.NamedTemporaryFile(suffix=".nth", mode="w", delete=False) as f:
        f.write(tc["code"])
        fname = f.name
    try:
        res = subprocess.run(["./nth", "check", fname], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        combined = res.stdout + res.stderr
        if res.returncode != 0 and tc["expected_err"] in combined:
            print(f"[PASS] {tc['name']}: Detected and blocked correctly.")
            passed += 1
        else:
            print(f"[FAIL] {tc['name']}: Exit {res.returncode}, Expected '{tc['expected_err']}' in output:\n{combined}")
    finally:
        if os.path.exists(fname):
            os.remove(fname)

assert passed == len(cases), f"Passed {passed}/{len(cases)} tests"
print(f"\nALL {passed}/{len(cases)} STATIC BORROW CHECKER VIOLATION TESTS PASSED 100%!")
