#!/usr/bin/env python3
"""
Milestone 1 Verification: SSA PHI Construction, Interference Graph Coloring,
and Loop-Aware Live-Interval Poletto-Sarkar Register Allocation.
"""

import os
import re
import subprocess
import sys
import tempfile

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NTH_BIN = os.environ.get("COMPILER", os.path.join(REPO_ROOT, "nth"))


def run_cmd(cmd, cwd=REPO_ROOT):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=30)


def compile_and_run(src: str, opt: str = "-O2"):
    with tempfile.TemporaryDirectory() as td:
        src_path = os.path.join(td, "prog.nth")
        bin_path = os.path.join(td, "prog")
        with open(src_path, "w") as f:
            f.write(src)
        c = run_cmd([NTH_BIN, opt, src_path, "-o", bin_path])
        assert c.returncode == 0, f"Compile failed ({opt}):\n{c.stdout}\n{c.stderr}"
        r = run_cmd([bin_path])
        assert r.returncode == 0, f"Runtime failed ({r.returncode}):\n{r.stdout}\n{r.stderr}"
        return r.stdout.strip(), c.stdout + c.stderr


def dump_ir(src: str, opt: str = "-O2") -> str:
    with tempfile.TemporaryDirectory() as td:
        src_path = os.path.join(td, "prog.nth")
        with open(src_path, "w") as f:
            f.write(src)
        c = run_cmd([NTH_BIN, "--dump-ir", opt, src_path])
        assert c.returncode == 0, f"--dump-ir failed:\n{c.stdout}\n{c.stderr}"
        return c.stdout


def test_loop_ssa_phis_and_coloring():
    print("[TEST 1] SSA phi insertion & Chaitin-Briggs graph coloring on loop...")
    with open(os.path.join(REPO_ROOT, "tests", "test_reg_promo.nth")) as f:
        src = f.read()
    ir = dump_ir(src, "-O2")
    assert "SSA Phis:" in ir, f"Expected SSA Phis summary in IR dump:\n{ir}"
    m = re.search(r"SSA Phis:\s*(\d+)\s*\|\s*Colored VRegs:\s*(\d+)\s*\|\s*Spilled:\s*(\d+)", ir)
    assert m, f"Missing SSA stats header in IR dump:\n{ir}"
    phis, colored, spilled = int(m.group(1)), int(m.group(2)), int(m.group(3))
    assert phis >= 2, f"Expected >= 2 loop SSA phis, got {phis}"
    assert colored >= 10, f"Expected >= 10 colored vregs, got {colored}"
    assert spilled == 0, f"Expected 0 spilled vregs, got {spilled}\n{ir}"
    assert "phi" in ir and "from .BB" in ir, f"Expected SSA phi edges in IR:\n{ir}"
    out_o2, _ = compile_and_run(src, "-O2")
    out_o0, _ = compile_and_run(src, "-O0")
    assert out_o2 == "4950" and out_o0 == "4950", f"Mismatch O2={out_o2} O0={out_o0}"
    print(f"  PASS (phis={phis}, colored={colored}, spilled={spilled}, result={out_o2})")


def test_diamond_branch_ssa_merge():
    print("[TEST 2] Diamond if/else SSA phi merge & native execution...")
    src = """
fn pick_branch(flag: int, base: int) -> int:
    x = base + 1
    if flag > 0:
        x = base * 10 + 3
    else:
        x = base * 20 + 7
    y = x + 5
    return y

print(pick_branch(1, 4))
print(pick_branch(0, 4))
"""
    ir = dump_ir(src, "-O2")
    assert "= phi" in ir, f"Expected diamond branch phi node in IR:\n{ir}"
    out, _ = compile_and_run(src, "-O2")
    assert out.splitlines() == ["48", "92"], f"Unexpected branch merge output: {out!r}"
    print("  PASS (outputs=[48, 92])")


def test_disjoint_lifetime_register_reuse():
    print("[TEST 3] Disjoint-lifetime Poletto-Sarkar interval reuse (8 variables across 4 phases)...")
    src = """
fn multiphase(seed: int) -> int:
    # Phase 1
    a1 = seed + 1
    a2 = seed + 2
    s1 = 0
    for i in range(1, 6):
        s1 = s1 + a1 + a2 + i

    # Phase 2 (a1, a2 dead -> intervals expired, hardware R12..R15 reusable)
    b1 = s1 * 2
    b2 = s1 + 7
    s2 = 0
    for j in range(1, 5):
        s2 = s2 + b1 - b2 + j

    # Phase 3
    c1 = s2 + 11
    c2 = c1 * 3
    s3 = (c1 ^ c2) + s1 + s2

    # Phase 4
    d1 = s3 + 19
    d2 = d1 - s1
    return d1 + d2

print(multiphase(5))
print(multiphase(13))
"""
    out_o2, _ = compile_and_run(src, "-O2")
    out_o0, _ = compile_and_run(src, "-O0")
    assert out_o2 == out_o0 and out_o2 != "", f"O2 vs O0 mismatch: O2={out_o2!r} O0={out_o0!r}"
    ir = dump_ir(src, "-O2")
    m = re.search(r"Colored VRegs:\s*(\d+)\s*\|\s*Spilled:\s*(\d+)", ir)
    assert m and int(m.group(2)) == 0, f"Unexpected spill in multiphase:\n{ir}"
    print(f"  PASS (O2 == O0 == {out_o2.splitlines()}, zero spills)")


def test_call_crossing_callee_saved_preservation():
    print("[TEST 4] Nested loop + call-crossing callee-saved register preservation...")
    src = """
fn helper_mix(a: int, b: int) -> int:
    return (a * 7) + (b * 3) + 1

fn outer_work(n: int) -> int:
    acc = 0
    live1 = n + 10
    live2 = n * 2 + 5
    i = 0
    while i < n:
        j = 0
        inner = 0
        while j < 4:
            inner = inner + helper_mix(i + live1, j + live2)
            j = j + 1
        acc = acc + inner + live1 - live2
        i = i + 1
    return acc + live1 * 100 + live2

print(outer_work(6))
"""
    out_o2, _ = compile_and_run(src, "-O2")
    out_o0, _ = compile_and_run(src, "-O0")
    assert out_o2 == out_o0 and out_o2 != "", f"Call-crossing mismatch: O2={out_o2!r} O0={out_o0!r}"
    print(f"  PASS (outer_work(6) = {out_o2})")


if __name__ == "__main__":
    test_loop_ssa_phis_and_coloring()
    test_diamond_branch_ssa_merge()
    test_disjoint_lifetime_register_reuse()
    test_call_crossing_callee_saved_preservation()
    print("\nALL SSA REGALLOC TESTS PASSED")
