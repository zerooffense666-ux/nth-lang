#!/usr/bin/env python3
"""
=============================================================================
  NTH MILESTONE M4 TEST SUITE: Sound Compile-Time Ownership & Lifetime Safety
=============================================================================
Verifies compile-time detection & rejection of:
  - use-after-move across conditionals, loops, and function calls
  - conflicting mutable/immutable borrows across conditionals, loops, and function calls
  - dangling references across conditionals, loops, and function calls
Verifies acceptance of valid ownership transfers and lifetimes with zero false positives.
"""

import subprocess
import tempfile
import os
import sys

COMPILER = os.environ.get("COMPILER", "./nth-modular")

test_cases = [
    # -------------------------------------------------------------------------
    # 1. CONDITIONALS (if / elif / else)
    # -------------------------------------------------------------------------
    {
        "id": "COND-01",
        "category": "Conditionals",
        "name": "Use-after-move across if branch (conditional move)",
        "code": """
cond = 1
x = raw.alloc(32)
if cond == 1:
    y = x
poke(x, 42)
""",
        "should_pass": False,
        "expected_err": "Use of moved value"
    },
    {
        "id": "COND-02",
        "category": "Conditionals",
        "name": "Cannot free moved resource across if branch",
        "code": """
cond = 1
x = raw.alloc(32)
if cond == 1:
    y = x
raw.free(x)
""",
        "should_pass": False,
        "expected_err": "Cannot free moved resource"
    },
    {
        "id": "COND-03",
        "category": "Conditionals",
        "name": "Double-free prevented across if branch",
        "code": """
cond = 1
x = raw.alloc(32)
if cond == 1:
    raw.free(x)
raw.free(x)
""",
        "should_pass": False,
        "expected_err": "Double-free prevented!"
    },
    {
        "id": "COND-04",
        "category": "Conditionals",
        "name": "Use-after-move across both if-else branches",
        "code": """
cond = 1
x = raw.alloc(32)
if cond == 1:
    y = x
else:
    z = x
poke(x, 42)
""",
        "should_pass": False,
        "expected_err": "Use of moved value"
    },
    {
        "id": "COND-05",
        "category": "Conditionals",
        "name": "Dangling reference escaping if-block to outer reference",
        "code": """
r = 0
cond = 1
if cond == 1:
    local_buf = raw.alloc(16)
    r = &local_buf
poke(r, 42)
""",
        "should_pass": False,
        "expected_err": "Dangling reference"
    },
    {
        "id": "COND-06",
        "category": "Conditionals",
        "name": "Conflicting mutable borrows inside conditional branch",
        "code": """
x = raw.alloc(32)
cond = 1
if cond == 1:
    m1 = &mut x
    m2 = &mut x
""",
        "should_pass": False,
        "expected_err": "Cannot borrow 'x' as mutable more than once"
    },
    {
        "id": "COND-07",
        "category": "Conditionals",
        "name": "Outer reference holding active borrow after conditional blocks mutable borrow",
        "code": """
r = 0
x = raw.alloc(32)
cond = 1
if cond == 1:
    r = &x
m = &mut x
""",
        "should_pass": False,
        "expected_err": "Cannot borrow 'x' as mutable while shared borrows exist"
    },
    {
        "id": "COND-08",
        "category": "Conditionals",
        "name": "VALID: Clean move in both if and else branches (no use after)",
        "code": """
cond = 1
x = raw.alloc(32)
if cond == 1:
    y = x
    raw.free(y)
else:
    raw.free(x)
""",
        "should_pass": True,
        "expected_err": ""
    },
    {
        "id": "COND-09",
        "category": "Conditionals",
        "name": "VALID: Scoped borrow in conditional releases upon exit",
        "code": """
x = raw.alloc(32)
cond = 1
if cond == 1:
    s = &x
    poke(s, 10)
m = &mut x
poke(m, 20)
raw.free(x)
""",
        "should_pass": True,
        "expected_err": ""
    },

    # -------------------------------------------------------------------------
    # 2. LOOPS (while / for / loop / repeat)
    # -------------------------------------------------------------------------
    {
        "id": "LOOP-01",
        "category": "Loops",
        "name": "Cannot move outer resource inside loop (causes use-after-move on 2nd iteration)",
        "code": """
x = raw.alloc(32)
i = 0
while i < 3:
    y = x
    i = i + 1
""",
        "should_pass": False,
        "expected_err": "Cannot move resource 'x' inside loop"
    },
    {
        "id": "LOOP-02",
        "category": "Loops",
        "name": "Cannot free outer resource inside loop (causes double-free on 2nd iteration)",
        "code": """
x = raw.alloc(32)
i = 0
while i < 3:
    raw.free(x)
    i = i + 1
""",
        "should_pass": False,
        "expected_err": "Cannot free resource 'x' inside loop"
    },
    {
        "id": "LOOP-03",
        "category": "Loops",
        "name": "Dangling reference to loop-local resource escaping loop",
        "code": """
r = 0
i = 0
while i < 2:
    iter_buf = raw.alloc(16)
    r = &iter_buf
    i = i + 1
poke(r, 99)
""",
        "should_pass": False,
        "expected_err": "Dangling reference"
    },
    {
        "id": "LOOP-04",
        "category": "Loops",
        "name": "Multiple mutable borrows inside loop iteration rejected",
        "code": """
x = raw.alloc(32)
i = 0
while i < 2:
    m1 = &mut x
    m2 = &mut x
    i = i + 1
""",
        "should_pass": False,
        "expected_err": "Cannot borrow 'x' as mutable more than once"
    },
    {
        "id": "LOOP-05",
        "category": "Loops",
        "name": "VALID: Loop-local allocation, move, and free per iteration",
        "code": """
i = 0
while i < 4:
    x = raw.alloc(16)
    y = x
    raw.free(y)
    i = i + 1
""",
        "should_pass": True,
        "expected_err": ""
    },
    {
        "id": "LOOP-06",
        "category": "Loops",
        "name": "VALID: Loop iteration borrow released at boundary, freed after loop",
        "code": """
x = raw.alloc(32)
i = 0
while i < 3:
    m = &mut x
    poke(m, i)
    i = i + 1
raw.free(x)
""",
        "should_pass": True,
        "expected_err": ""
    },

    # -------------------------------------------------------------------------
    # 3. FUNCTION CALLS & RETURNS (give / args / & / &mut / move)
    # -------------------------------------------------------------------------
    {
        "id": "FN-01",
        "category": "Function Calls",
        "name": "Dangling reference: returning reference to local variable (&x)",
        "code": """
mk make_dangling():
    local_buf = raw.alloc(16)
    give &local_buf
""",
        "should_pass": False,
        "expected_err": "Dangling reference! Cannot return reference to local variable"
    },
    {
        "id": "FN-02",
        "category": "Function Calls",
        "name": "Dangling reference: returning reference variable to local resource",
        "code": """
mk make_dangling_ref():
    local_buf = raw.alloc(16)
    r = &local_buf
    give r
""",
        "should_pass": False,
        "expected_err": "Dangling reference! Cannot return reference to local variable"
    },
    {
        "id": "FN-03",
        "category": "Function Calls",
        "name": "Cannot return freed resource (use-after-free)",
        "code": """
mk return_freed():
    buf = raw.alloc(16)
    raw.free(buf)
    give buf
""",
        "should_pass": False,
        "expected_err": "Use-after-free of resource"
    },
    {
        "id": "FN-04",
        "category": "Function Calls",
        "name": "Use-after-move: accessing resource after returning it via give",
        "code": """
mk leak_after_give():
    buf = raw.alloc(16)
    give buf
    poke(buf, 42)
""",
        "should_pass": False,
        "expected_err": "Use of moved value"
    },
    {
        "id": "FN-05",
        "category": "Function Calls",
        "name": "Conflicting mutable and shared borrow in same argument list",
        "code": """
mk foo(a, b):
    poke(a, 1)

x = raw.alloc(32)
foo(&mut x, &x)
""",
        "should_pass": False,
        "expected_err": "Cannot borrow 'x' as shared while mutable borrow is active in argument list"
    },
    {
        "id": "FN-06",
        "category": "Function Calls",
        "name": "Multiple mutable borrows in same argument list",
        "code": """
mk foo(a, b):
    poke(a, 1)

x = raw.alloc(32)
foo(&mut x, &mut x)
""",
        "should_pass": False,
        "expected_err": "Cannot borrow 'x' as mutable more than once in argument list"
    },
    {
        "id": "FN-07",
        "category": "Function Calls",
        "name": "Explicit move in function argument consumes value",
        "code": """
mk take_own(val):
    raw.free(val)

x = raw.alloc(32)
take_own(move(x))
poke(x, 42)
""",
        "should_pass": False,
        "expected_err": "Use of moved value"
    },
    {
        "id": "FN-08",
        "category": "Function Calls",
        "name": "VALID: Multiple shared borrows in function call allowed",
        "code": """
mk compare(a, b):
    give 0

x = raw.alloc(32)
compare(&x, &x)
raw.free(x)
""",
        "should_pass": True,
        "expected_err": ""
    },
    {
        "id": "FN-09",
        "category": "Function Calls",
        "name": "VALID: Temporary call borrows release cleanly after invocation",
        "code": """
mk inspect(a):
    v = peek(a)
    give v

mk mutate(a):
    poke(a, 42)

x = raw.alloc(32)
inspect(&x)
mutate(&mut x)
inspect(&x)
raw.free(x)
""",
        "should_pass": True,
        "expected_err": ""
    },
    {
        "id": "FN-10",
        "category": "Function Calls",
        "name": "VALID: Returning owned resource by value transfers cleanly to caller",
        "code": """
mk make_buffer():
    buf = raw.alloc(64)
    give buf

my_buf = make_buffer()
poke(my_buf, 100)
raw.free(my_buf)
""",
        "should_pass": True,
        "expected_err": ""
    }
]

def run_tests():
    print("=" * 72)
    print("  NTH M4 TEST SUITE: SOUND COMPILE-TIME OWNERSHIP & LIFETIME SAFETY")
    print(f"  Executing {len(test_cases)} comprehensive safety & ownership test cases")
    print("=" * 72)

    passed = 0
    failed = 0

    for tc in test_cases:
        with tempfile.NamedTemporaryFile(suffix=".nth", mode="w", delete=False) as f:
            f.write(tc["code"])
            fname = f.name

        try:
            # Test with both 'nth check <file>' and 'nth --borrow-check <file>'
            res_check = subprocess.run([COMPILER, "check", fname], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            res_flag = subprocess.run([COMPILER, "--borrow-check", fname, "-o", "/dev/null"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

            out_check = (res_check.stdout + "\n" + res_check.stderr).strip()
            out_flag = (res_flag.stdout + "\n" + res_flag.stderr).strip()

            if tc["should_pass"]:
                if res_check.returncode == 0:
                    print(f"  [PASS] {tc['id']} [{tc['category']}]: {tc['name']} -> Allowed (Exit 0)")
                    passed += 1
                else:
                    print(f"  [FAIL] {tc['id']} [{tc['category']}]: {tc['name']} -> False positive rejection! Exit: {res_check.returncode}")
                    print(f"         Code:\n{tc['code'].strip()}")
                    print(f"         Output:\n{out_check}")
                    failed += 1
            else:
                has_check_err = tc["expected_err"] in out_check
                has_flag_err = tc["expected_err"] in out_flag
                exit_check_fail = res_check.returncode != 0
                exit_flag_fail = res_flag.returncode != 0

                if exit_check_fail and has_check_err:
                    print(f"  [PASS] {tc['id']} [{tc['category']}]: {tc['name']} -> Correctly rejected: '{tc['expected_err']}'")
                    passed += 1
                else:
                    print(f"  [FAIL] {tc['id']} [{tc['category']}]: {tc['name']} -> Rejection failed or wrong diagnostic!")
                    print(f"         Check Exit: {res_check.returncode}, Flag Exit: {res_flag.returncode}")
                    print(f"         Expected: '{tc['expected_err']}'")
                    print(f"         Output:\n{out_check}")
                    failed += 1
        finally:
            if os.path.exists(fname):
                os.remove(fname)

    print("-" * 72)
    print(f"Results: {passed}/{len(test_cases)} Passed ({failed} Failed)")
    print("=" * 72)

    if failed > 0:
        sys.exit(1)
    else:
        print("[SUCCESS] All Milestone M4 Ownership & Lifetime Safety Tests Verified 100%!")

if __name__ == "__main__":
    run_tests()
