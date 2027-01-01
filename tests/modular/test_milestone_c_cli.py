#!/usr/bin/env python3
"""
Milestone C CLI Verification Suite:
Tests end-to-end compiler rejection/acceptance on ./nth-modular for:
  1. Explicit unsafe: blocks (--strict-unsafe and files using unsafe:)
  2. Calling unsafe fn outside unsafe: block
  3. Unguarded raw.*, peek/poke, syscall, asm, ffi.*
  4. Concurrency safety across spawn (& borrow rejection, double-send, valid Channel/WG)
"""

import os
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
COMPILER = str(REPO_ROOT / "nth-modular")

CASES = [
    ("STRICT-01: raw.alloc rejected under --strict-unsafe",
     ["--strict-unsafe"],
     "x = raw.alloc(16)\n",
     False, "Safety Error"),

    ("STRICT-02: raw.alloc inside unsafe: allowed under --strict-unsafe",
     ["--strict-unsafe"],
     "unsafe:\n    x = raw.alloc(16)\n    poke(x, 7)\n    raw.free(x)\n",
     True, ""),

    ("STRICT-03: poke outside unsafe: rejected when file uses unsafe:",
     [],
     "x = 0\nunsafe:\n    x = raw.alloc(16)\npoke(x, 99)\n",
     False, "Safety Error"),

    ("STRICT-04: syscall outside unsafe: rejected under --strict-unsafe",
     ["--strict-unsafe"],
     "pid = syscall(39)\n",
     False, "Safety Error"),

    ("STRICT-05: ffi.open outside unsafe: rejected under --strict-unsafe",
     ["--strict-unsafe"],
     "h = ffi.open(\"libc.so.6\")\n",
     False, "Safety Error"),

    ("STRICT-06: asm outside unsafe: rejected under --strict-unsafe",
     ["--strict-unsafe"],
     "asm(\"nop\")\n",
     False, "Safety Error"),

    ("UNSAFE-FN-01: Calling unsafe fn from safe function rejected",
     [],
     "unsafe fn danger(): int:\n    p = raw.alloc(8)\n    raw.free(p)\n    give 1\nr = danger()\n",
     False, "requires an explicit 'unsafe:' block"),

    ("UNSAFE-FN-02: Calling unsafe fn inside unsafe: allowed",
     [],
     "unsafe fn danger(): int:\n    p = raw.alloc(8)\n    raw.free(p)\n    give 1\nr = 0\nunsafe:\n    r = danger()\n",
     True, ""),

    ("CONC-01: Reject stack borrow &x passed to spawn",
     [],
     "fn worker(p: int): int:\n    give 0\nx = raw.alloc(16)\nt = spawn(worker, &x)\n",
     False, "Concurrency Safety Error"),

    ("CONC-02: Reject use-after-send of owned raw buffer after spawn",
     [],
     "fn worker(p: int): int:\n    give 0\nx = raw.alloc(16)\nt = spawn(worker, x)\npoke(x, 5)\n",
     False, "moved"),

    ("CONC-03: Reject sending already-freed buffer to spawn",
     [],
     "fn worker(p: int): int:\n    give 0\nx = raw.alloc(16)\nraw.free(x)\nt = spawn(worker, x)\n",
     False, "Concurrency Safety Error"),

    ("CONC-04: Valid spawn with Channel/WaitGroup safe primitives accepted",
     [],
     "fn worker(ch: int): int:\n    give 0\nch = chan_make(4)\nt1 = spawn(worker, ch)\nt2 = spawn(worker, ch)\n",
     True, ""),
]

def main():
    print("=" * 72)
    print("  NTH MILESTONE C: UNSAFE BOUNDARY & CONCURRENCY CLI SUITE")
    print("=" * 72)
    passed = 0
    failed = 0
    for name, flags, code, should_pass, expect_err in CASES:
        with tempfile.NamedTemporaryFile(suffix=".nth", mode="w", delete=False) as tf:
            tf.write(code)
            fpath = tf.name
        try:
            res = subprocess.run([COMPILER, "check", *flags, fpath], capture_output=True, text=True)
            out = (res.stdout + "\n" + res.stderr).strip()
            if should_pass:
                if res.returncode == 0:
                    print(f"  [PASS] {name}")
                    passed += 1
                else:
                    print(f"  [FAIL] {name} (unexpected failure rc={res.returncode})\n{out}")
                    failed += 1
            else:
                if res.returncode != 0 and expect_err in out:
                    print(f"  [PASS] {name}")
                    passed += 1
                else:
                    print(f"  [FAIL] {name} (rc={res.returncode}, expected '{expect_err}')\n{out}")
                    failed += 1
        finally:
            if os.path.exists(fpath):
                os.remove(fpath)
    print("-" * 72)
    print(f"Result: {passed}/{len(CASES)} passed, {failed} failed")
    print("=" * 72)
    sys.exit(0 if failed == 0 else 1)

if __name__ == "__main__":
    main()
