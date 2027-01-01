#!/usr/bin/env python3
"""Phase A Hardening & Safety Test Suite for NTH Compiler."""
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NTH = os.path.join(ROOT, "nth")


def compile_and_run(code: str, flags=None, expect_compile_ok=True, expect_run_rc=0):
    flags = flags or []
    with tempfile.TemporaryDirectory() as td:
        src = os.path.join(td, "test_prog.nth")
        out = os.path.join(td, "test_prog")
        with open(src, "w") as f:
            f.write(code)
        cmd = [NTH, src, "-o", out] + flags
        c_res = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if expect_compile_ok:
            assert c_res.returncode == 0, (
                f"Compile unexpectedly failed (rc={c_res.returncode}):\n"
                f"STDOUT: {c_res.stdout}\nSTDERR: {c_res.stderr}"
            )
        else:
            assert c_res.returncode != 0, (
                f"Compile unexpectedly succeeded:\nSTDOUT: {c_res.stdout}\nSTDERR: {c_res.stderr}"
            )
            return c_res, None

        r_res = subprocess.run([out], capture_output=True, text=True, timeout=15)
        if expect_run_rc is not None:
            assert r_res.returncode == expect_run_rc, (
                f"Run rc={r_res.returncode} (expected {expect_run_rc}):\n"
                f"STDOUT: {r_res.stdout}\nSTDERR: {r_res.stderr}"
            )
        return c_res, r_res


def test_cfg_borrow_checker_branch_termination():
    # 1. Early return in move/free branch -> subsequent use of resource in fallthrough is SAFE!
    ok_code = """
fn process(flag: int) -> int:
    b = raw.alloc(16)
    poke64(b, 42)
    if flag == 1:
        raw.free(b)
        give 42
    elif flag == 2:
        b2 = b
        v = peek64(b2)
        raw.free(b2)
        give v + 10
    v = peek64(b)
    raw.free(b)
    give v + 1

print(str(process(0)) + "," + str(process(1)) + "," + str(process(2)))
"""
    _, r = compile_and_run(ok_code)
    assert r.stdout.strip() == "43,42,52", f"Unexpected output: {r.stdout!r}"

    # 2. Loop branch termination via stop -> outer use stays valid
    loop_ok_code = """
fn run_loop(limit: int) -> int:
    it = raw.alloc(16)
    poke64(it, 7)
    i = 0
    while i < limit:
        if i == 2:
            stop
        i += 1
    res = peek64(it)
    raw.free(it)
    give res

print(run_loop(5))
"""
    _, r2 = compile_and_run(loop_ok_code)
    assert r2.stdout.strip() == "7", f"Unexpected loop output: {r2.stdout!r}"

    # 3. Genuine use-after-move without branch termination -> MUST fail compile
    bad_code = """
fn bad(cond: int) -> int:
    b = raw.alloc(16)
    if cond == 1:
        b2 = b
        raw.free(b2)
    v = peek64(b)
    raw.free(b)
    give v

print(bad(1))
"""
    c_res, _ = compile_and_run(bad_code, expect_compile_ok=False)
    combined = c_res.stdout + c_res.stderr
    assert "moved value" in combined.lower() or "borrow" in combined.lower(), (
        f"Expected borrow/move error message, got:\n{combined}"
    )


def test_cfg_dynamic_array_resize_invalidates_fixed_len():
    # Regression guard: .append() inside loop must invalidate fixed compile-time len
    code = """
arr = [10, 20]
arr.append(30)
print(arr[2])
"""
    _, r = compile_and_run(code)
    assert r.stdout.strip() == "30", f"Expected 30, got {r.stdout!r}"


def test_overflow_sanitizer():
    # Safe arithmetic passes under -fsanitize=overflow
    safe_code = """
a = 100000
b = 200000
print((a + b) * 3 - 50)
"""
    _, r_ok = compile_and_run(safe_code, flags=["-fsanitize=overflow"])
    assert r_ok.stdout.strip() == "899950"

    # Signed addition overflow traps
    add_ovf = """
fn add_wrap(x: int, y: int) -> int:
    give x + y
print(add_wrap(9223372036854775807, 1))
"""
    _, r_add = compile_and_run(add_ovf, flags=["-fsanitize=overflow"], expect_run_rc=1)
    assert "Signed integer overflow trapped!" in r_add.stderr, f"Missing overflow trap msg: {r_add.stderr!r}"

    # Signed multiplication overflow traps (including pow2!)
    mul_ovf = """
fn mul_wrap(x: int) -> int:
    give x * 2
print(mul_wrap(4611686018427387904))
"""
    _, r_mul = compile_and_run(mul_ovf, flags=["-fsanitize=overflow"], expect_run_rc=1)
    assert "Signed integer overflow trapped!" in r_mul.stderr, f"Missing mul overflow trap msg: {r_mul.stderr!r}"


def test_bounds_sanitizer():
    safe_code = """
arr = [1, 2, 3]
idx = 2
print(arr[idx])
"""
    _, r_ok = compile_and_run(safe_code, flags=["-fsanitize=bounds"])
    assert r_ok.stdout.strip() == "3"

    oob_code = """
arr = [10, 20, 30]
idx = 5
print(arr[idx])
"""
    _, r_oob = compile_and_run(oob_code, flags=["-fsanitize=bounds", "--no-static-check"], expect_run_rc=1)
    assert "Array index out of bounds!" in r_oob.stderr, f"Missing OOB panic: {r_oob.stderr!r}"


def test_backtrace_sigsegv():
    segv_code = """
fn fault_leaf() -> int:
    unsafe:
        poke64(16, 123)
    give 0

fn caller_mid() -> int:
    give fault_leaf()

print(caller_mid())
"""
    _, r = compile_and_run(segv_code, flags=["-g", "--backtrace"], expect_run_rc=1)
    assert "Fatal hardware fault caught!" in r.stderr, f"Missing crash banner: {r.stderr!r}"
    assert "Stack trace (most recent call first):" in r.stderr, f"Missing stack trace header: {r.stderr!r}"
    assert "fault_leaf" in r.stderr, f"Missing faulting function name in trace: {r.stderr!r}"
    assert "caller_mid" in r.stderr, f"Missing caller function name in trace: {r.stderr!r}"


def test_stack_protector():
    code = """
fn fib(n: int) -> int:
    if n <= 1:
        give n
    give fib(n - 1) + fib(n - 2)
print(fib(12))
"""
    _, r = compile_and_run(code, flags=["-fstack-protector-strong"])
    assert r.stdout.strip() == "144"


def main():
    tests = [
        ("cfg_borrow_checker_branch_termination", test_cfg_borrow_checker_branch_termination),
        ("cfg_dynamic_array_resize", test_cfg_dynamic_array_resize_invalidates_fixed_len),
        ("overflow_sanitizer", test_overflow_sanitizer),
        ("bounds_sanitizer", test_bounds_sanitizer),
        ("backtrace_sigsegv", test_backtrace_sigsegv),
        ("stack_protector", test_stack_protector),
    ]
    passed = 0
    for name, fn in tests:
        fn()
        print(f"  [PASS] {name}")
        passed += 1
    print(f"Phase A hardening suite: {passed}/{len(tests)} passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
