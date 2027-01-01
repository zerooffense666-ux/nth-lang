#!/usr/bin/env python3
"""
Adversarial Challenge & Stress Test Harness for Milestone M_CORE
Author: Challenger Agent (challenger_m_core_10_1)

Mission:
1. Generate adversarial test programs with unhandled/nonexistent methods (nested calls,
   inside expressions, invalid struct fields, invalid primitive method calls).
   Verify every single one is caught at compile time with a syntax/type error and
   does NOT silently emit `xor rax, rax` or return 0.
2. Stress test -O0 vs -O2 with complex nested expressions and algorithms.
   Verify bit-exact outputs and that -O0 performs 0 optimizations.
3. Stress test JIT backedge counters across complex loop patterns (nested loops,
   while, for-in-range, repeat, loops with break/continue). Verify exact iteration counts in memory.
4. Stress test Time-Travel Debugging (--time-travel) with sequential data mutations,
   verifying that reverse rollback restores memory bit-for-bit to Genesis state without drift.
"""

import os
import sys
import subprocess
import tempfile
import time
import shutil

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
NTH_BIN = os.environ.get("COMPILER", os.path.join(PROJECT_ROOT, "nth"))

passed_count = 0
failed_count = 0
total_count = 0

def log_test(name, success, detail=""):
    global passed_count, failed_count, total_count
    total_count += 1
    if success:
        passed_count += 1
        print(f"  [PASS] {name} {detail}")
    else:
        failed_count += 1
        print(f"  [FAIL] {name} {detail}")

def run_cmd(cmd, timeout=30):
    return subprocess.run(
        cmd,
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        errors="replace",
        timeout=timeout
    )

def compile_code(code, flags=None, out_bin=None):
    if flags is None:
        flags = []
    with tempfile.NamedTemporaryFile(suffix=".nth", mode="w", delete=False) as f:
        f.write(code)
        src_path = f.name
    
    if out_bin is None:
        with tempfile.NamedTemporaryFile(suffix=".bin", delete=False) as bf:
            out_bin = bf.name
    
    cmd = [NTH_BIN] + flags + [src_path, "-o", out_bin]
    res = run_cmd(cmd)
    
    # cleanup src
    if os.path.exists(src_path):
        os.unlink(src_path)
        
    return res, out_bin

# =============================================================================
# BATTERY 1: Adversarial Unhandled & Nonexistent Methods/Properties (Strict Gating)
# =============================================================================
def test_battery_1():
    print("\n" + "="*70)
    print("BATTERY 1: Adversarial Unhandled & Nonexistent Methods (Strict Gating)")
    print("="*70)

    adversarial_negative_cases = [
        # Built-in modules
        ("Module gc nonexistent", "gc.nonexistent_method()"),
        ("Module math nonexistent", "math.nonexistent_calc()"),
        ("Module ffi nonexistent", "ffi.nonexistent_bind()"),
        ("Module hardware nonexistent", "hardware.nonexistent_reg()"),
        ("Module wire nonexistent", "wire.nonexistent_wire()"),
        ("Module vga nonexistent", "vga.nonexistent_mode()"),
        ("Module net nonexistent", "net.nonexistent_proto()"),
        ("Module os nonexistent", "os.nonexistent_call()"),
        ("Module file nonexistent", "file.nonexistent_ioctl()"),
        ("Module raw nonexistent", "raw.nonexistent_dma()"),
        ("Module time nonexistent", "time.nonexistent_warp()"),
        ("Module crypto nonexistent", "crypto.nonexistent_cipher()"),
        ("Module json nonexistent", "json.nonexistent_parse()"),
        
        # Primitive types
        ("Primitive int invalid method", "x = 42\nx.nonexistent_method()"),
        ("Primitive str invalid method", "s = \"hello\"\ns.nonexistent_method()"),
        ("Primitive array invalid method", "a = [1, 2, 3]\na.nonexistent_method()"),
        ("Primitive float invalid method", "f = 3.14\nf.nonexistent_method()"),
        ("Result invalid method", "r = Ok(10)\nr.nonexistent_method()"),
        ("Option invalid method", "o = Some(20)\no.nonexistent_method()"),
        
        # Struct fields and methods
        ("Struct invalid method", """
struct Point:
    x: int
    y: int
p = Point(1, 2)
p.nonexistent_method()
"""),
        ("Struct invalid field (no parens)", """
struct Point:
    x: int
    y: int
p = Point(1, 2)
val = p.nonexistent_field
"""),
        ("Nested struct invalid field", """
struct Point:
    x: int
    y: int
struct Container:
    p: Point
c = Container(Point(1, 2))
val = c.p.nonexistent_field
"""),
        ("Primitive int invalid field access", "x = 100\nval = x.invalid_field"),
        
        # Deeply nested contexts
        ("Nested inside arithmetic expression", "val = 10 + (20 * gc.nonexistent())"),
        ("Nested inside function arguments", """
fn foo(x: int): int: give x
val = foo(math.nonexistent(1, 2))
"""),
        ("Nested inside conditional branch", """
if hardware.nonexistent():
    print(1)
"""),
        ("Nested inside while condition", """
while ffi.nonexistent():
    print(1)
"""),
        ("Nested inside array literal", "lst = [1, 2, wire.nonexistent(), 4]"),
        ("Nested inside dict literal", "d = {\"key\": vga.nonexistent()}"),
        ("Nested in return statement", """
fn foo(): int:
    return net.nonexistent()
""")
    ]

    for title, code in adversarial_negative_cases:
        res, out_bin = compile_code(code)
        # Clean up out_bin if created
        if os.path.exists(out_bin):
            os.unlink(out_bin)
        
        # Strip ANSI escape codes
        import re
        clean_stderr = re.sub(r'\x1b\[[0-9;]*m', '', res.stderr)
        
        # Verification criteria:
        # 1. Exit code != 0
        # 2. Stderr contains "error:"
        # 3. Compilation failed, did NOT succeed silently
        success = (res.returncode != 0) and ("error:" in clean_stderr)
        diag = clean_stderr.strip().split("\n")[0] if clean_stderr.strip() else "no error emitted"
        log_test(title, success, f"-> RC={res.returncode}, msg: '{diag}'")

# =============================================================================
# BATTERY 2: Stress Test -O0 vs -O2 (Parity & Zero Optimizations Check)
# =============================================================================
def test_battery_2():
    print("\n" + "="*70)
    print("BATTERY 2: Stress Test -O0 vs -O2 (Parity & Optimization Gating)")
    print("="*70)

    # 1. Optimization Gating Check
    opt_check_code = """
a = 10
b = 20
c = a + b * 2
x = 1
x = 2
x = 3
y = x + 10
print(c + y)
"""
    res_o0, bin_o0 = compile_code(opt_check_code, flags=["-O0"])
    res_o2, bin_o2 = compile_code(opt_check_code, flags=["-O2"])

    o0_has_ir_opt = "[NTH IR Optimizer]" in res_o0.stdout
    o0_has_ast_opt = "[NTH AST Optimizer]" in res_o0.stdout
    o2_has_ir_opt = "[NTH IR Optimizer]" in res_o2.stdout
    o2_has_ast_opt = "[NTH AST Optimizer]" in res_o2.stdout

    success_o0_skip = (not o0_has_ir_opt) and (not o0_has_ast_opt) and (res_o0.returncode == 0)
    log_test("-O0 skips all IR and AST optimizations", success_o0_skip,
             f"(-O0 IR opt: {o0_has_ir_opt}, AST opt: {o0_has_ast_opt})")

    success_o2_opt = o2_has_ir_opt and o2_has_ast_opt and (res_o2.returncode == 0)
    log_test("-O2 applies IR and AST optimizations", success_o2_opt,
             f"(-O2 IR opt: {o2_has_ir_opt}, AST opt: {o2_has_ast_opt})")

    if os.path.exists(bin_o0): os.unlink(bin_o0)
    if os.path.exists(bin_o2): os.unlink(bin_o2)

    # 2. Complex Algorithms Parity Check
    algorithms = [
        ("Recursive Fibonacci & Accumulator", """
fn fib(n: int): int:
    if n <= 1:
        return n
    return fib(n - 1) + fib(n - 2)

fn accum(limit: int): int:
    tot = 0
    for i in range(1, limit + 1):
        tot = tot + fib(i % 10)
    return tot

print("Result:", accum(25))
"""),
        ("Ackermann Function (nested calls)", """
fn ackermann(m: int, n: int): int:
    if m == 0:
        return n + 1
    if n == 0:
        return ackermann(m - 1, 1)
    return ackermann(m - 1, ackermann(m, n - 1))

print("Ackermann(3, 3) =", ackermann(3, 3))
"""),
        ("Matrix Multiplication 3x3", """
# A = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
# Multiply by itself
res = 0
for i in range(0, 3):
    for j in range(0, 3):
        sum = 0
        for k in range(0, 3):
            elemA = (i * 3 + k) + 1
            elemB = (k * 3 + j) + 1
            sum = sum + (elemA * elemB)
        res = res + sum
print("Matrix Multi Res =", res)
"""),
        ("Bitwise Logic & Masks & Shifts", """
a = 123456789
b = 987654321
c = 55555
d = 77777
e = 12345

r1 = ((a ^ b) & 0xFFFFFF)
r2 = ((c | d) << 3)
r3 = (e * 7) / 3
final_val = (r1 + r2 - r3) ^ 0xAA55AA55
print("Bitwise Res =", final_val)
"""),
        ("Collatz Sequence Verification", """
fn collatz_len(n: int): int:
    steps = 0
    curr = n
    while curr > 1:
        if curr % 2 == 0:
            curr = curr / 2
        else:
            curr = 3 * curr + 1
        steps = steps + 1
    return steps

total_steps = 0
for i in range(1, 50):
    total_steps = total_steps + collatz_len(i)
print("Collatz Total Steps =", total_steps)
"""),
        ("Selection Sort Algorithm", """
# In-place sorting emulation via array
arr = [64, 25, 12, 22, 11, 90, 88, 45, 50, 33, 17, 28]
n = 12
for i in range(0, n):
    min_idx = i
    for j in range(i + 1, n):
        if arr[j] < arr[min_idx]:
            min_idx = j
    temp = arr[min_idx]
    arr[min_idx] = arr[i]
    arr[i] = temp

s = 0
for i in range(0, n):
    s = s * 10 + arr[i]
print("Sorted Hash =", s)
"""),
        ("Sieve of Eratosthenes", """
prime_count = 0
max_n = 100
for p in range(2, max_n):
    is_prime = 1
    d = 2
    while d * d <= p:
        if p % d == 0:
            is_prime = 0
            break
        d = d + 1
    if is_prime == 1:
        prime_count = prime_count + 1

print("Primes count up to 100 =", prime_count)
""")
    ]

    for title, code in algorithms:
        res0, bin0 = compile_code(code, flags=["-O0"])
        res2, bin2 = compile_code(code, flags=["-O2"])

        if res0.returncode != 0 or res2.returncode != 0:
            log_test(title, False, f"Compilation failure! O0 RC={res0.returncode}, O2 RC={res2.returncode}")
            if os.path.exists(bin0): os.unlink(bin0)
            if os.path.exists(bin2): os.unlink(bin2)
            continue

        run0 = run_cmd([bin0])
        run2 = run_cmd([bin2])

        if os.path.exists(bin0): os.unlink(bin0)
        if os.path.exists(bin2): os.unlink(bin2)

        runs_match = (run0.returncode == run2.returncode == 0) and (run0.stdout == run2.stdout)
        out_summary = run0.stdout.strip()
        log_test(title, runs_match, f"-> Bit-exact: '{out_summary}'")

# =============================================================================
# BATTERY 3: Stress Test JIT Backedge Counters across Complex Loop Patterns
# =============================================================================
def test_battery_3():
    print("\n" + "="*70)
    print("BATTERY 3: Stress Test JIT Backedge Counters Across Complex Loops")
    print("="*70)

    loop_cases = [
        ("Cold while loop (< 1000 iter)", """
x = 0
while x < 15:
    x = x + 1
print("Result:", x)
""", lambda out: "Result:15" in out and "[NTH Adaptive JIT]" in out),

        ("Hot while loop (>= 1000 iter)", """
x = 0
while x < 1500:
    x = x + 1
print("Result:", x)
""", lambda out: "Result:1500" in out and "Promoting to Tier-1" in out),

        ("While loop with continue (1200 iter)", """
x = 0
c = 0
while x < 1200:
    x = x + 1
    if x % 2 == 0:
        continue
    c = c + 1
print("Odds:", c)
""", lambda out: "Odds:600" in out and "Promoting to Tier-1" in out),

        ("While loop with break (exit at 1200 of 2000)", """
x = 0
while x < 2000:
    x = x + 1
    if x == 1200:
        break
print("Break at:", x)
""", lambda out: "Break at:1200" in out and "Promoting to Tier-1" in out),

        ("for-in-range loop (1500 iter)", """
s = 0
for i in range(0, 1500):
    s = s + 1
print("Range Sum:", s)
""", lambda out: "Range Sum:1500" in out and "Promoting to Tier-1" in out),

        ("repeat loop (1500 iter)", """
s = 0
repeat 1500:
    s = s + 1
print("Repeat Sum:", s)
""", lambda out: "Repeat Sum:1500" in out and "Promoting to Tier-1" in out),

        ("do-while loop (1500 iter)", """
x = 0
do:
    x = x + 1
while x < 1500:
print("Do-While:", x)
""", lambda out: "Do-While:1500" in out and "Promoting to Tier-1" in out),

        ("Nested loops: outer 15 (cold), inner 100 (hot: 1500)", """
total = 0
outer = 0
while outer < 15:
    inner = 0
    while inner < 100:
        total = total + 1
        inner = inner + 1
    outer = outer + 1
print("Total:", total)
""", lambda out: "Total:1500" in out and "Promoting to Tier-1" in out),

        ("Nested loops: both hot (outer 1200, inner 2400)", """
outer = 0
while outer < 1200:
    inner = 0
    while inner < 2:
        inner = inner + 1
    outer = outer + 1
print("Outer:", outer)
""", lambda out: "Outer:1200" in out and "Promoting to Tier-1" in out)
    ]

    for title, code, validator in loop_cases:
        with tempfile.NamedTemporaryFile(suffix=".nth", mode="w", delete=False) as f:
            f.write(code)
            src_path = f.name
        
        res = run_cmd([NTH_BIN, "--adaptive-jit", src_path])
        if os.path.exists(src_path):
            os.unlink(src_path)

        success = (res.returncode == 0) and validator(res.stdout)
        summary = res.stdout.strip().split("\n")[0] if res.stdout.strip() else ""
        log_test(title, success, f"-> {summary}")

# =============================================================================
# BATTERY 4: Stress Test Time-Travel Debugging (--time-travel)
# =============================================================================
def test_battery_4():
    print("\n" + "="*70)
    print("BATTERY 4: Stress Test Time-Travel Debugging (--time-travel)")
    print("="*70)

    ttdb_cases = [
        ("Sequential 4-var mutation over 50 steps", """
a = 100
b = 200
c = 300
d = 400

i = 0
while i < 50:
    a = a + 1
    b = b + 2
    c = c + 3
    d = d + 4
    i = i + 1

print("Final:", a, b, c, d)
""", "Final:"),
        ("12 distinct global state variables mutated", """
v0 = 0
v1 = 10
v2 = 20
v3 = 30
v4 = 40
v5 = 50
v6 = 60
v7 = 70
v8 = 80
v9 = 90
v10 = 100
v11 = 110

for step in range(0, 20):
    v0 = v0 + 1
    v1 = v1 + 2
    v2 = v2 + 3
    v3 = v3 + 4
    v4 = v4 + 5
    v5 = v5 + 6
    v6 = v6 + 7
    v7 = v7 + 8
    v8 = v8 + 9
    v9 = v9 + 10
    v10 = v10 + 11
    v11 = v11 + 12

print("Sum:", v0 + v1 + v2 + v3 + v4 + v5 + v6 + v7 + v8 + v9 + v10 + v11)
""", "Sum:2220"),
        ("State mutation in recursive function", """
step_counter = 0

fn recurse_mutate(depth: int): int:
    step_counter = step_counter + 1
    if depth <= 0:
        return 1
    return recurse_mutate(depth - 1) + recurse_mutate(depth - 1)

ans = recurse_mutate(10)
print("Answer:", ans, "Steps:", step_counter)
""", "Answer:1024"),
        ("Prime Sieve memory mutation under Time-Travel", """
primes_found = 0
for n in range(2, 60):
    is_p = 1
    for d in range(2, n):
        if n % d == 0:
            is_p = 0
            break
    if is_p == 1:
        primes_found = primes_found + 1

print("Primes up to 60:", primes_found)
""", "Primes up to 60:17")
    ]

    for title, code, expected_marker in ttdb_cases:
        with tempfile.NamedTemporaryFile(suffix=".nth", mode="w", delete=False) as f:
            f.write(code)
            src_path = f.name
        
        res = run_cmd([NTH_BIN, "--time-travel", src_path])
        if os.path.exists(src_path):
            os.unlink(src_path)

        has_rewind = "Rewound to Checkpoint #0! Memory & registers restored bit-for-bit." in res.stdout
        has_replay = "Replaying execution forward to target completion..." in res.stdout
        prog_lines = [ln.strip() for ln in res.stdout.splitlines() if ln.strip() and not ln.startswith("[NTH Time-Travel]")]
        parity_ok = (len(prog_lines) == 2 and prog_lines[0] == prog_lines[1] and expected_marker in prog_lines[0])
        success = (res.returncode == 0) and has_rewind and has_replay and parity_ok

        summary = prog_lines[0] if prog_lines else ""
        log_test(title, success, f"-> {summary} (passes={len(prog_lines)})")

# =============================================================================
# MAIN RUNNER
# =============================================================================
def main():
    print("="*70)
    print("NTH COMPILER M_CORE EMPIRICAL ADVERSARIAL CHALLENGE HARNESS")
    print(f"Compiler under test: {NTH_BIN}")
    print("="*70)

    start_time = time.time()
    test_battery_1()
    test_battery_2()
    test_battery_3()
    test_battery_4()
    duration = time.time() - start_time

    print("\n" + "="*70)
    print("ADVERSARIAL STRESS TEST SUMMARY")
    print("="*70)
    print(f"Total Tests Executed: {total_count}")
    print(f"Passed:              {passed_count} / {total_count} ({passed_count/total_count*100:.1f}%)")
    print(f"Failed:              {failed_count} / {total_count}")
    print(f"Execution Duration:  {duration:.2f} seconds")
    print("="*70)

    if failed_count > 0:
        print("\nOVERALL VERDICT: REQUEST_CHANGES (Regressions / Failures Detected)")
        sys.exit(1)
    else:
        print("\nOVERALL VERDICT: APPROVE (All Adversarial Batteries Passed 100%)")
        sys.exit(0)

if __name__ == "__main__":
    main()
