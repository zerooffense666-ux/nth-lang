#!/usr/bin/env python3
"""CLI & Runtime Security Verification Suite for Milestone D (nth-modular)."""
import os
import subprocess
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
COMPILER = REPO_ROOT / "nth-modular"


def compile_and_run(code: str, extra_args=None, run_bin=True):
    extra_args = extra_args or []
    with tempfile.TemporaryDirectory() as td:
        src = Path(td) / "test.nth"
        out = Path(td) / "test.bin"
        src.write_text(code)
        cmd = [str(COMPILER), str(src), "-o", str(out)] + extra_args
        comp = subprocess.run(cmd, capture_output=True, text=True)
        if comp.returncode != 0 or not run_bin:
            return comp.returncode, comp.stdout + comp.stderr, None, ""
        run = subprocess.run([str(out)], capture_output=True, text=True)
        return comp.returncode, comp.stdout + comp.stderr, run.returncode, run.stdout + run.stderr


def run_cli(subcmd: str, code: str, extra_args=None):
    extra_args = extra_args or []
    with tempfile.TemporaryDirectory() as td:
        src = Path(td) / "test.nth"
        src.write_text(code)
        cmd = [str(COMPILER), subcmd, str(src)] + extra_args
        p = subprocess.run(cmd, capture_output=True, text=True)
        return p.returncode, p.stdout + p.stderr


def main():
    assert COMPILER.exists(), f"Missing {COMPILER}"
    tests = []

    # 1. Default checked integer overflow trap (addition)
    c_rc, c_out, r_rc, r_out = compile_and_run(
        "x = 9223372036854775807\ny = x + 1\ngive 0\n"
    )
    assert c_rc == 0 and r_rc != 0 and "Safety Trap" in r_out, (c_rc, r_rc, r_out)
    tests.append("checked_add_overflow_trap")

    # 2. Default checked integer overflow trap (multiplication)
    c_rc, c_out, r_rc, r_out = compile_and_run(
        "x = 9223372036854775800\ny = x * 2\ngive 0\n"
    )
    assert c_rc == 0 and r_rc != 0 and "Safety Trap" in r_out, (c_rc, r_rc, r_out)
    tests.append("checked_mul_overflow_trap")

    # 3. --wrapping opts out of overflow traps
    c_rc, c_out, r_rc, r_out = compile_and_run(
        "x = 9223372036854775807\ny = x + 1\ngive 0\n", extra_args=["--wrapping"]
    )
    assert c_rc == 0 and r_rc == 0, (c_rc, c_out, r_rc, r_out)
    tests.append("wrapping_opt_out")

    # 4. Runtime division by zero trap
    c_rc, c_out, r_rc, r_out = compile_and_run(
        "fn d(a: int, b: int): int:\n    give a / b\nfn main(): int:\n    z = 0\n    give d(10, z)\nmain()\n"
    )
    assert c_rc == 0 and r_rc != 0 and "Safety Trap" in r_out, (c_rc, r_rc, r_out)
    tests.append("runtime_div_zero_trap")

    # 5. Direct capability sandbox violation (with [fs] calling net.connect)
    c_rc, c_out, _, _ = compile_and_run(
        'mk job() with [fs]:\n    net.connect("127.0.0.1", 8080)\njob()\n', run_bin=False
    )
    assert c_rc != 0 and "Security Sandbox Violation" in c_out, (c_rc, c_out)
    tests.append("direct_capability_violation")

    # 6. Transitive capability escape blocked (test_cap_escape pattern)
    c_rc, c_out, _, _ = compile_and_run(
        'mk helper():\n    net.connect("127.0.0.1", 8080)\nmk secure_job() with [fs]:\n    helper()\nsecure_job()\n',
        run_bin=False,
    )
    assert c_rc != 0 and "Security Sandbox Violation" in c_out and "escape" in c_out, (c_rc, c_out)
    tests.append("transitive_capability_escape")

    # 7. with [pure] blocks raw.alloc
    c_rc, c_out, _, _ = compile_and_run(
        "mk pure_fn() with [pure]:\n    p = raw.alloc(16)\n    give 0\npure_fn()\n", run_bin=False
    )
    assert c_rc != 0 and "Security Sandbox Violation" in c_out, (c_rc, c_out)
    tests.append("pure_capability_blocks_raw")

    # 8. --sandbox blocks unannotated I/O, allows annotated with [raw]
    c_rc, c_out, _, _ = compile_and_run(
        "fn unannot():\n    p = raw.alloc(16)\n    give 0\nunannot()\n",
        extra_args=["--sandbox"],
        run_bin=False,
    )
    assert c_rc != 0 and "Security Sandbox Violation" in c_out, (c_rc, c_out)
    c_rc2, c_out2, r_rc2, _ = compile_and_run(
        "fn annot() with [raw]:\n    p = raw.alloc(16)\n    raw.free(p, 16)\n    give 0\nannot()\n",
        extra_args=["--sandbox"],
    )
    assert c_rc2 == 0 and r_rc2 == 0, (c_rc2, c_out2, r_rc2)
    tests.append("strict_sandbox_flag")

    # 9. Static parameter refinement violation caught at compile time (callee(0))
    c_rc, c_out, _, _ = compile_and_run(
        "mk callee(x: int{!= 0}): int:\n    give 10 / x\nmk caller():\n    callee(0)\ncaller()\n",
        run_bin=False,
    )
    assert c_rc != 0 and "Formal Proof Violation" in c_out, (c_rc, c_out)
    tests.append("static_param_refinement_reject")

    # 10. Dynamic parameter refinement & pre/post runtime traps
    c_rc, c_out, r_rc, r_out = compile_and_run(
        "fn safe_div(a: int, b: int{!= 0}): int:\n    give a / b\nfn get_zero(k: int): int:\n    if k > 10:\n        give 1\n    give 0\nfn main(): int:\n    z = get_zero(1)\n    give safe_div(10, z)\nmain()\n"
    )
    assert c_rc == 0 and r_rc != 0 and "Safety Violation" in r_out, (c_rc, c_out, r_rc, r_out)
    tests.append("dynamic_param_refinement_trap")

    # 11. Postcondition runtime trap on violated return value
    c_rc, c_out, r_rc, r_out = compile_and_run(
        "fn pos_only(x: int): int:\n    post: result > 0\n    give x\nfn main(): int:\n    y = 0 - 5\n    give pos_only(y)\nmain()\n"
    )
    assert c_rc == 0 and r_rc != 0 and "Contract Violation" in r_out, (c_rc, c_out, r_rc, r_out)
    tests.append("postcondition_runtime_trap")

    # 12. `nth verify` proves safe program and rejects provably unsafe overflow
    v_rc, v_out = run_cli(
        "verify",
        "fn ok(x: int{1..1000}): int:\n    pre: x > 0\n    refine x >= 1\n    give x + 1\nok(5)\n",
    )
    assert v_rc == 0 and "[SPARK-Formal]" in v_out, (v_rc, v_out)

    v_bad_rc, v_bad_out = run_cli(
        "verify",
        "x = 9223372036854775807\ny = x + 1\ngive 0\n",
    )
    assert v_bad_rc != 0 and "Formal Proof Violation" in v_bad_out, (v_bad_rc, v_bad_out)
    tests.append("verify_formal_proof_cli")

    print(f"[Milestone D CLI] {len(tests)}/{len(tests)} passed, 0 failed")
    for t in tests:
        print(f"  PASS {t}")


if __name__ == "__main__":
    main()
