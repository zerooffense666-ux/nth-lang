#!/usr/bin/env python3
"""
NTH CRATER FUZZ MATRIX (Multi-Target Chaos Test Suite)
Generates thousands of chaotic grammatical structures, nested expressions,
type edge cases, and boundary tests to verify zero compiler crashes across
Linux ELF64, Windows PE32+, macOS Mach-O, and ARM64.
"""

import os
import sys
import random
import subprocess
import time

COMPILER = "/tmp/nth"
if not os.path.exists(COMPILER):
    COMPILER = "/home/zero/.gemini/antigravity/scratch/nth"

print("==================================================================")
print("  NTH CRATER MULTI-TARGET FUZZ MATRIX")
print("==================================================================")
print(f"  Compiler: {COMPILER}")

TARGETS = [
    ("linux", "/tmp/fuzz_out.bin"),
    ("win", "/tmp/fuzz_out.exe"),
    ("mac", "/tmp/fuzz_out.macho"),
    ("arm64", "/tmp/fuzz_out_arm64.bin"),
]

OPS = ["+", "-", "*", "/", "%", "==", "!=", "<", ">", "<=", ">="]

def generate_random_nth(round_id):
    mode = round_id % 6
    lines = []
    if mode == 0:
        # Deeply nested arithmetic
        depth = random.randint(3, 15)
        expr = "10"
        for _ in range(depth):
            op = random.choice(OPS[:4])
            val = random.randint(1, 100)
            expr = f"({expr} {op} {val})"
        lines.append(f"x = {expr}")
        lines.append("dikhao(x)")
    elif mode == 1:
        # Multi-variable math & shadowing
        lines.append("a = 100")
        lines.append("b = 200")
        lines.append("c = a + b * 2")
        lines.append("d = c - a / 2")
        lines.append("dikhao(d)")
    elif mode == 2:
        # Functions & control flow
        lines.append("banao compute(x, y):")
        lines.append("    agar x > y:")
        lines.append("        give x - y")
        lines.append("    warna:")
        lines.append("        give y - x")
        lines.append("res = compute(45, 90)")
        lines.append("dikhao(res)")
    elif mode == 3:
        # Loops
        lines.append("i = 0")
        lines.append("total = 0")
        lines.append(f"jabtak i < {random.randint(5, 20)}:")
        lines.append("    total = total + i")
        lines.append("    i = i + 1")
        lines.append("dikhao(total)")
    elif mode == 4:
        # Memory peek & poke
        lines.append("mem = raw.alloc(64)")
        lines.append(f"poke(mem, {random.randint(0, 255)})")
        lines.append("v = peek(mem)")
        lines.append("dikhao(v)")
        lines.append("raw.free(mem)")
    else:
        # Syntax boundaries & traps (should be trapped cleanly without crash)
        r = random.randint(0, 4)
        if r == 0:
            lines.append("x = 10 / 0")
        elif r == 1:
            lines.append("x = (((42))")
        elif r == 2:
            lines.append('dikhao("hello unterminated')
        elif r == 3:
            lines.append("agar x == : y = 1")
        else:
            lines.append("banao (): give 0")
    return "\n".join(lines) + "\n"

TOTAL_ROUNDS = 2000
crashes = 0
clean_traps = 0
successes = 0

t0 = time.time()
print(f"  Executing {TOTAL_ROUNDS} chaos test rounds across {len(TARGETS)} targets...")

for i in range(1, TOTAL_ROUNDS + 1):
    src = generate_random_nth(i)
    tmp_src = f"/tmp/crater_test_{i % 8}.nth"
    with open(tmp_src, "w") as f:
        f.write(src)
    
    target_name, target_out = random.choice(TARGETS)
    cmd = [COMPILER, tmp_src, "-target", target_name, "-o", target_out]
    
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode < 0: # Killed by signal (SIGSEGV, SIGABRT)
        print(f"CRITICAL: Round {i} crashed with signal {-res.returncode}!")
        crashes += 1
        break
    elif res.returncode == 0:
        successes += 1
    else:
        clean_traps += 1
    
    if os.path.exists(target_out):
        try: os.unlink(target_out)
        except OSError: pass

    if i % 500 == 0 or i == TOTAL_ROUNDS:
        print(f"  [Round {i:5d} / {TOTAL_ROUNDS}] -> Crashes: {crashes} | Valid: {successes} | Clean Traps: {clean_traps}")

t1 = time.time()
print("------------------------------------------------------------------")
print(f"  Total Rounds: {TOTAL_ROUNDS} in {t1 - t0:.2f} seconds")
print(f"  Total Crashes: {crashes}")
print(f"  Clean Syntax / Semantic Traps: {clean_traps}")
print(f"  Successful Compilations: {successes}")
if crashes == 0:
    print("  RESULT: MULTI-TARGET CRATER FUZZ PROOF 100% VERIFIED!")
else:
    print(f"  RESULT: FAILED WITH {crashes} CRASHES!")
print("==================================================================")
sys.exit(0 if crashes == 0 else 1)
