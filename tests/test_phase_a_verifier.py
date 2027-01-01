#!/usr/bin/env python3
"""
Phase A Verification Suite: Pre-Compile Verifier & Sound Static Safety
Tests ./nth check / --verify / --strict / --strict-unsafe / --json BEFORE compilation/execution:
  1. Interval value-range div-by-zero proof & path-sensitive if-narrowing
  2. Static array out-of-bounds detection & bounded range() loop verification
  3. requires() / ensures() pre- & post-condition static proofs
  4. Exhaustive enum match checking & duplicate case detection
  5. Unreachable code & return-type mismatch rejection
  6. Explicit unsafe: / unsafe fn isolation & spawn concurrency safety
  7. Machine-readable --json diagnostics for AI agents & IDEs
"""

import json
import os
import subprocess
import tempfile
import sys

COMPILER = os.environ.get("COMPILER", "./nth")

CASES = [
    ("DIV-01: Constant division by zero rejected pre-compile",
     ["check", "--verify"], "x = 10 / 0\n", False, "Division by zero"),

    ("DIV-02: Interval arithmetic containing zero rejected pre-compile",
     ["check", "--verify"], "a = 5\nb = a - 5\nc = 100 / b\n", False, "Potential division by zero"),

    ("DIV-03: Modulo by masked zero-containing interval rejected pre-compile",
     ["check", "--verify"], "x = 42\ny = x & 7\nz = 100 % y\n", False, "Potential division by zero"),

    ("DIV-04: Modulo with proven positive offset (y & 7) + 1 verified safe",
     ["check", "--verify"], "x = 42\ny = x & 7\nd = y + 1\nz = 100 % d\n", True, ""),

    ("DIV-05: Path-sensitive narrowing if d > 0: proves 100 / d safe",
     ["check", "--verify"], "d = 0\nif d > 0:\n    q = 100 / d\n", True, ""),

    ("ARR-01: Static constant array index out-of-bounds caught pre-compile",
     ["check", "--verify"], "a = [10, 20, 30]\nx = a[3]\n", False, "Array index out of bounds"),

    ("ARR-02: Static interval array index from range(0, 4) on len-3 array caught",
     ["check", "--verify"], "a = [1, 2, 3]\nfor i in range(4):\n    v = a[i]\n", False, "Array index out of bounds"),

    ("ARR-03: Valid range(3) indexing on len-3 array proven bounded",
     ["check", "--verify"], "a = [1, 2, 3]\ns = 0\nfor i in range(3):\n    s = s + a[i]\n", True, ""),

    ("SHIFT-01: Bitshift >= 64 UB caught statically",
     ["check", "--verify"], "x = 1 << 64\n", False, "out of 64-bit integer bounds"),

    ("CONTRACT-01: Violated requires(d > 0) caught statically at call site",
     ["check", "--verify"],
     "fn safe_div(a: int, b: int) -> int:\n    requires(b > 0)\n    give a / b\nr = safe_div(10, 0)\n",
     False, "requires() violated"),

    ("CONTRACT-02: Violated ensures(res >= 0) caught statically on return",
     ["check", "--verify"],
     "fn positive_only() -> int:\n    ensures(res >= 0)\n    give -5\n",
     False, "ensures() postcondition"),

    ("CONTRACT-03: Proven requires/ensures pair passes pre-compile check",
     ["check", "--verify"],
     "fn positive_inc(x: int) -> int:\n    requires(x > 0)\n    ensures(res >= 1)\n    y = x + 1\n    give y\nr = positive_inc(5)\n",
     True, ""),

    ("MATCH-01: Non-exhaustive match on enum caught pre-compile",
     ["check", "--strict"],
     "enum Color: Red, Green, Blue\nc = Color.Red\nmatch c:\n    case Color.Red:\n        x = 1\n    case Color.Green:\n        x = 2\n",
     False, "Non-exhaustive match on enum 'Color'"),

    ("MATCH-02: Exhaustive enum match verified cleanly",
     ["check", "--strict"],
     "enum Color: Red, Green\nc = Color.Red\nmatch c:\n    case Color.Red:\n        x = 1\n    case Color.Green:\n        x = 2\n",
     True, ""),

    ("AUDIT-01: Return type mismatch -> int returning str rejected",
     ["check", "--strict"],
     "fn f() -> int:\n    give \"not_an_int\"\n",
     False, "Return type mismatch"),

    ("AUDIT-02: Unreachable statement after give caught under --strict",
     ["check", "--strict"],
     "fn f() -> int:\n    give 1\n    y = 2\n",
     False, "Unreachable statement"),

    ("UNSAFE-01: Raw alloc outside unsafe: rejected under --strict-unsafe",
     ["check", "--strict-unsafe"],
     "p = raw.alloc(16)\nraw.free(p)\n",
     False, "requires an explicit 'unsafe:' block"),

    ("UNSAFE-02: Raw alloc & poke inside unsafe: accepted under --strict-unsafe",
     ["check", "--strict-unsafe"],
     "unsafe:\n    p = raw.alloc(16)\n    poke(p, 7)\n    raw.free(p)\n",
     True, ""),

    ("UNSAFE-03: Calling unsafe fn outside unsafe: rejected",
     ["check"],
     "unsafe fn priv_io() -> int:\n    p = raw.alloc(8)\n    raw.free(p)\n    give 1\nx = priv_io()\n",
     False, "requires an explicit 'unsafe:' block"),

    ("UNSAFE-04: Calling unsafe fn inside unsafe: compiles and runs cleanly",
     ["run"],
     "unsafe fn priv_io() -> int:\n    p = raw.alloc(8)\n    poke(p, 9)\n    v = peek(p)\n    raw.free(p)\n    give v\nans = 0\nunsafe:\n    ans = priv_io()\nprint(ans)\n",
     True, "9"),

    ("CONC-01: Passing borrowed reference &x across spawn() rejected",
     ["check"],
     "fn w(p: int) -> int:\n    give 0\nx = raw.alloc(16)\nspawn(w, &x)\n",
     False, "Concurrency Safety Error"),

    ("CONC-02: Use-after-move across spawn() rejected",
     ["check"],
     "fn w(p: int) -> int:\n    give 0\nx = raw.alloc(16)\nspawn(w, x)\npoke(x, 1)\n",
     False, "Use of moved value"),
]


def main():
    print("=" * 72)
    print("  NTH PHASE A: PRE-COMPILE VERIFIER & SOUND SAFETY SUITE")
    print("=" * 72)
    passed = 0
    failed = 0

    for name, flags, code, should_pass, expect_text in CASES:
        with tempfile.NamedTemporaryFile(suffix=".nth", mode="w", delete=False) as tf:
            tf.write(code)
            fpath = tf.name
        try:
            if flags == ["run"]:
                bin_path = fpath + ".bin"
                res = subprocess.run([COMPILER, fpath, "-o", bin_path, "-run"], capture_output=True, text=True)
                if os.path.exists(bin_path):
                    os.remove(bin_path)
            else:
                res = subprocess.run([COMPILER, *flags, fpath], capture_output=True, text=True)
            out = (res.stdout + "\n" + res.stderr).strip()
            ok = (res.returncode == 0) if should_pass else (res.returncode != 0)
            if ok and expect_text:
                ok = expect_text in out
            if ok:
                print(f"  [PASS] {name}")
                passed += 1
            else:
                print(f"  [FAIL] {name} (rc={res.returncode}, expected={'OK' if should_pass else 'ERR'} '{expect_text}')\n{out}")
                failed += 1
        finally:
            if os.path.exists(fpath):
                os.remove(fpath)

    # Check --json machine-readable diagnostic output (error + clean)
    with tempfile.NamedTemporaryFile(suffix=".nth", mode="w", delete=False) as tf:
        tf.write("a = [1, 2]\nx = a[9]\n")
        bad_p = tf.name
    try:
        r_bad = subprocess.run([COMPILER, "check", "--json", bad_p], capture_output=True, text=True)
        j_bad = json.loads(r_bad.stdout.strip())
        assert r_bad.returncode != 0 and j_bad["ok"] is False and j_bad["error_count"] >= 1
        assert j_bad["diagnostics"][0]["category"] == "bounds"
        print("  [PASS] JSON-01: Machine-readable JSON error diagnostic verified")
        passed += 1
    except Exception as exc:
        print(f"  [FAIL] JSON-01: {exc}")
        failed += 1
    finally:
        if os.path.exists(bad_p):
            os.remove(bad_p)

    with tempfile.NamedTemporaryFile(suffix=".nth", mode="w", delete=False) as tf:
        tf.write("a = [10, 20, 30]\ns = 0\nfor i in range(3):\n    s = s + a[i]\n")
        ok_p = tf.name
    try:
        r_ok = subprocess.run([COMPILER, "check", "--json", ok_p], capture_output=True, text=True)
        j_ok = json.loads(r_ok.stdout.strip())
        assert r_ok.returncode == 0 and j_ok["ok"] is True and j_ok["proofs"]["bounds"] >= 1
        print("  [PASS] JSON-02: Machine-readable JSON proof certificate verified")
        passed += 1
    except Exception as exc:
        print(f"  [FAIL] JSON-02: {exc}")
        failed += 1
    finally:
        if os.path.exists(ok_p):
            os.remove(ok_p)

    print("-" * 72)
    print(f"Phase A Result: {passed}/{passed + failed} passed, {failed} failed")
    print("=" * 72)
    sys.exit(0 if failed == 0 else 1)


if __name__ == "__main__":
    main()
