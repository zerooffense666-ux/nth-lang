#!/usr/bin/env python3
"""
Comprehensive WebAssembly 1.0 Real Compiler Verification Suite
Tests genuine compilation of NTH functions, math, variables, parameters,
and multi-function exports executed live inside Node.js V8 WebAssembly engine.
"""

import os
import sys
import tempfile
import subprocess
import json

COMPILER = os.path.abspath("./nth")

def test_wasm_program(src_code, js_test_code):
    with tempfile.NamedTemporaryFile("w", suffix=".nth", delete=False) as sf:
        sf.write(src_code)
        src_path = sf.name
    wasm_path = src_path + ".wasm"

    try:
        # Compile NTH source to WebAssembly
        res = subprocess.run([COMPILER, src_path, "-target", "wasm", "-o", wasm_path], capture_output=True, text=True)
        assert res.returncode == 0, f"Compilation failed: {res.stderr}"
        assert os.path.exists(wasm_path), "WASM file was not emitted"

        # Run live Node.js verification
        js_driver = f"""
        const fs = require('fs');
        const buf = fs.readFileSync('{wasm_path}');
        WebAssembly.instantiate(buf, {{}}).then(res => {{
            const exports = res.instance.exports;
            {js_test_code}
            process.exit(0);
        }}).catch(err => {{
            console.error(err);
            process.exit(1);
        }});
        """
        node_res = subprocess.run(["node", "-e", js_driver], capture_output=True, text=True)
        assert node_res.returncode == 0, f"Node.js execution failed: {node_res.stderr}\n{node_res.stdout}"
    finally:
        for p in [src_path, wasm_path, wasm_path + ".html"]:
            if os.path.exists(p):
                os.remove(p)

def main():
    print("==================================================================")
    print("  NTH WEBASSEMBLY 1.0 REAL COMPILER TEST MATRIX")
    print("==================================================================")

    # Test 1: Basic arithmetic and variables in main
    print("[1/5] Testing top-level variable math and expressions...")
    src1 = """
    x = 100
    y = 250
    z = x + y * 2 - 50
    """
    js1 = """
    const val = exports.main();
    if (val !== 550) throw new Error(`Expected 550, got ${val}`);
    """
    test_wasm_program(src1, js1)
    print("  ✓ PASS: Arithmetic & variable expression verified")

    # Test 2: Function with multiple parameters
    print("[2/5] Testing multi-argument functions...")
    src2 = """
    fn add3(a: int, b: int, c: int): int:
        give a + b + c

    fn run(): int:
        give add3(10, 25, 65)
    """
    js2 = """
    if (typeof exports.add3 !== 'function') throw new Error("Missing exported add3 function");
    const sum = exports.add3(100, 200, 300);
    if (sum !== 600) throw new Error(`Expected 600, got ${sum}`);
    const runRes = exports.run();
    if (runRes !== 100) throw new Error(`Expected 100, got ${runRes}`);
    """
    test_wasm_program(src2, js2)
    print("  ✓ PASS: Multi-argument function & call dispatch verified")

    # Test 3: Multiple functions calling each other
    print("[3/5] Testing inter-function calls...")
    src3 = """
    fn square(n: int): int:
        give n * n

    fn sum_of_squares(a: int, b: int): int:
        give square(a) + square(b)

    fn run(): int:
        give sum_of_squares(3, 4)
    """
    js3 = """
    const sq = exports.square(9);
    if (sq !== 81) throw new Error(`Expected 81, got ${sq}`);
    const hyp = exports.sum_of_squares(6, 8);
    if (hyp !== 100) throw new Error(`Expected 100, got ${hyp}`);
    const runRes = exports.run();
    if (runRes !== 25) throw new Error(`Expected 25, got ${runRes}`);
    """
    test_wasm_program(src3, js3)
    print("  ✓ PASS: Inter-function calls and composition verified")

    # Test 4: Memory operations (store & load)
    print("[4/5] Testing linear memory store and load...")
    src4 = """
    ptr = 2048
    poke(ptr, 12345)
    val = peek(ptr)
    """
    js4 = """
    const mainVal = exports.main();
    const mem = new Int32Array(exports.memory.buffer);
    if (mem[2048 / 4] !== 12345) throw new Error(`Memory write failed: ${mem[2048 / 4]}`);
    if (mainVal !== 12345) throw new Error(`Expected peek value 12345, got ${mainVal}`);
    """
    test_wasm_program(src4, js4)
    print("  ✓ PASS: Linear memory poke/peek verified")

    # Test 5: String literal data section
    print("[5/5] Testing string literals in data section...")
    src5 = """
    msg = "Hello WebAssembly from NTH!"
    print(msg)
    """
    js5 = """
    const ptr = exports.main();
    const memBytes = new Uint8Array(exports.memory.buffer);
    let str = "";
    for (let i = ptr; memBytes[i] !== 0 && i < ptr + 100; i++) {
        str += String.fromCharCode(memBytes[i]);
    }
    if (!str.includes("Hello WebAssembly")) throw new Error(`String missing in data section at ${ptr}: ${str}`);
    """
    test_wasm_program(src5, js5)
    print("  ✓ PASS: String literal data section verified")

    print("\n==================================================================")
    print("  ✓ ALL WEBASSEMBLY REAL COMPILER TESTS PASSED (100%)")
    print("==================================================================")

if __name__ == "__main__":
    main()
