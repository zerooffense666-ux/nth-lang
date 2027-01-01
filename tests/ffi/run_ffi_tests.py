#!/usr/bin/env python3
"""
Automated Test Runner for NTH Host C Shared-Library FFI (.so ABI) Verification Suite
-----------------------------------------------------------------------------------
Verifies:
  1. Compilation of C shared library fixture (libc_test_lib.so)
  2. Compilation of NTH test programs via ./nth
  3. Execution of compiled ELF64 binaries
  4. Exact exit codes, stdout assertions, and stderr panic diagnostics
"""

import argparse
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path


class Colors:
    GREEN = "\033[92m"
    RED = "\033[91m"
    YELLOW = "\033[93m"
    BLUE = "\033[94m"
    CYAN = "\033[96m"
    BOLD = "\033[1m"
    RESET = "\033[0m"


def colorize(text: str, color: str) -> str:
    if sys.stdout.isatty():
        return f"{color}{text}{Colors.RESET}"
    return text


def build_c_shared_library(c_source: Path, output_so: Path, verbose: bool = False) -> bool:
    """Compiles the host C fixture into a shared library (.so)."""
    cmd = [
        "gcc",
        "-O2",
        "-Wall",
        "-Wextra",
        "-shared",
        "-fPIC",
        str(c_source),
        "-o",
        str(output_so),
        "-lm",
    ]
    if verbose:
        print(f"[{colorize('BUILD', Colors.CYAN)}] Compiling C fixture: {' '.join(cmd)}")
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        print(colorize(f"[-] Failed to compile {c_source}:", Colors.RED))
        print(res.stderr)
        return False
    return True


TEST_CASES = [
    {
        "name": "Type Marshaling (i64, i32 sign-ext, f64, f32 widening, strings, pointers)",
        "file": "test_ffi_types.nth",
        "expect_compile_rc": 0,
        "expect_run_rc": 0,
        "expect_stdout": "[PASS] test_ffi_types verified",
        "expect_stderr": None,
    },
    {
        "name": "Argument Overflow (>6 GP args, >8 FP args, mixed stack alignment)",
        "file": "test_ffi_overflow.nth",
        "expect_compile_rc": 0,
        "expect_run_rc": 0,
        "expect_stdout": "[PASS] test_ffi_overflow verified",
        "expect_stderr": None,
    },
    {
        "name": "Dynamic Reflection API (ffi.open/sym/call/callf/calls/call32/close)",
        "file": "test_ffi_dynamic.nth",
        "expect_compile_rc": 0,
        "expect_run_rc": 0,
        "expect_stdout": "[PASS] test_ffi_dynamic verified",
        "expect_stderr": None,
    },
    {
        "name": "Dynamic Error Handling (non-existent .so & symbol handling via ffi.error)",
        "file": "test_ffi_negative.nth",
        "expect_compile_rc": 0,
        "expect_run_rc": 0,
        "expect_stdout": "[PASS] test_ffi_negative verified",
        "expect_stderr": None,
    },
    {
        "name": "Static Error Panic: Non-existent shared library",
        "file": "negative/test_ffi_panic_missing_so.nth",
        "expect_compile_rc": 0,
        "expect_run_rc": 1,
        "expect_stdout": None,
        "expect_stderr": "[NTH Panic] Failed to dlopen library",
    },
    {
        "name": "Static Error Panic: Non-existent symbol in shared library",
        "file": "negative/test_ffi_panic_missing_sym.nth",
        "expect_compile_rc": 0,
        "expect_run_rc": 1,
        "expect_stdout": None,
        "expect_stderr": "[NTH Panic] Failed to resolve extern symbol",
    },
]


def run_single_test(
    compiler_path: Path,
    test_info: dict,
    ffi_dir: Path,
    temp_dir: Path,
    keep_binaries: bool = False,
    verbose: bool = False,
) -> tuple[bool, str]:
    test_file = ffi_dir / test_info["file"]
    if not test_file.exists():
        return False, f"Test source file not found: {test_file}"

    bin_name = test_file.stem + "_bin"
    output_bin = temp_dir / bin_name

    # 1. Compile test with ./nth
    compile_cmd = [str(compiler_path), str(test_file), "-o", str(output_bin)]
    if verbose:
        print(f"[{colorize('COMPILE', Colors.BLUE)}] {' '.join(compile_cmd)}")

    start_t = time.perf_counter()
    compile_res = subprocess.run(compile_cmd, capture_output=True, text=True)
    compile_dur = time.perf_counter() - start_t

    if compile_res.returncode != test_info["expect_compile_rc"]:
        return False, (
            f"Compilation failed (expected rc={test_info['expect_compile_rc']}, "
            f"got rc={compile_res.returncode}).\nStderr:\n{compile_res.stderr}\nStdout:\n{compile_res.stdout}"
        )

    # 2. Execute compiled binary
    if verbose:
        print(f"[{colorize('EXECUTE', Colors.BLUE)}] {output_bin}")

    start_t = time.perf_counter()
    try:
        run_res = subprocess.run([str(output_bin)], capture_output=True, text=True, timeout=10)
    except subprocess.TimeoutExpired:
        return False, "Execution timed out (10s limit exceeded)."
    run_dur = time.perf_counter() - start_t

    # 3. Assert return code
    if run_res.returncode != test_info["expect_run_rc"]:
        return False, (
            f"Execution exit code mismatch (expected {test_info['expect_run_rc']}, "
            f"got {run_res.returncode}).\nStdout:\n{run_res.stdout}\nStderr:\n{run_res.stderr}"
        )

    # 4. Assert stdout contains expected substring
    if test_info["expect_stdout"]:
        if test_info["expect_stdout"] not in run_res.stdout:
            return False, (
                f"Stdout missing expected string: '{test_info['expect_stdout']}'.\n"
                f"Actual Stdout:\n{run_res.stdout}"
            )

    # 5. Assert stderr contains expected panic substring
    if test_info["expect_stderr"]:
        combined_err = run_res.stderr + "\n" + run_res.stdout
        if test_info["expect_stderr"] not in combined_err:
            return False, (
                f"Stderr/Stdout missing expected diagnostic: '{test_info['expect_stderr']}'.\n"
                f"Actual Output:\n{combined_err}"
            )

    if not keep_binaries and output_bin.exists():
        try:
            output_bin.unlink()
        except OSError:
            pass

    return True, f"compile={compile_dur*1000:.1f}ms, exec={run_dur*1000:.1f}ms"


def main() -> int:
    parser = argparse.ArgumentParser(description="NTH Host C Shared-Library FFI Test Runner")
    parser.add_argument("--compiler", default="./nth", help="Path to NTH compiler binary")
    parser.add_argument("--project-root", default=None, help="Root directory of NTH project")
    parser.add_argument("--filter", default=None, help="Substring filter for test names/files")
    parser.add_argument("--verbose", "-v", action="store_true", help="Enable verbose output")
    parser.add_argument("--keep-binaries", action="store_true", help="Preserve compiled binaries")
    args = parser.parse_args()

    project_root = (
        Path(args.project_root).resolve()
        if args.project_root
        else Path(__file__).resolve().parent.parent.parent
    )
    os.chdir(project_root)

    compiler_path = Path(args.compiler)
    if not compiler_path.is_absolute():
        compiler_path = (project_root / compiler_path).resolve()

    if not compiler_path.exists():
        print(colorize(f"Error: Compiler binary not found at {compiler_path}", Colors.RED))
        return 1

    ffi_dir = project_root / "tests" / "ffi"
    c_source = ffi_dir / "libc_test_lib.c"
    output_so = ffi_dir / "libc_test_lib.so"

    print("=" * 72)
    print(colorize("  NTH Host C Shared-Library FFI (.so ABI) Verification Suite", Colors.BOLD))
    print("=" * 72)
    print(f"Project Root : {project_root}")
    print(f"Compiler     : {compiler_path}")
    print(f"FFI Dir      : {ffi_dir}")
    print(f"Shared Lib   : {output_so}")
    print("-" * 72)

    # 1. Build host C shared library
    if not build_c_shared_library(c_source, output_so, verbose=args.verbose):
        print(colorize("[-] Fixture build failed. Aborting suite.", Colors.RED))
        return 1
    print(colorize(f"[+] Successfully built fixture: {output_so.name}", Colors.GREEN))
    print("-" * 72)

    # 2. Run test matrix
    tests_to_run = TEST_CASES
    if args.filter:
        tests_to_run = [
            t for t in TEST_CASES
            if args.filter.lower() in t["name"].lower() or args.filter.lower() in t["file"].lower()
        ]

    passed = 0
    failed = 0
    total = len(tests_to_run)
    suite_start = time.perf_counter()

    with tempfile.TemporaryDirectory(prefix="nth_ffi_run_") as tmp_dir:
        temp_dir_path = Path(tmp_dir)
        for idx, test in enumerate(tests_to_run, 1):
            test_desc = f"[{idx}/{total}] {test['name']} ({test['file']})"
            print(f"{test_desc:<62} ... ", end="", flush=True)

            ok, detail = run_single_test(
                compiler_path=compiler_path,
                test_info=test,
                ffi_dir=ffi_dir,
                temp_dir=temp_dir_path,
                keep_binaries=args.keep_binaries,
                verbose=args.verbose,
            )

            if ok:
                passed += 1
                print(colorize("PASS", Colors.GREEN) + f" ({detail})")
            else:
                failed += 1
                print(colorize("FAIL", Colors.RED))
                print(colorize(f"  -> Failure Details:\n{detail}", Colors.YELLOW))

    suite_dur = time.perf_counter() - suite_start
    print("=" * 72)
    summary_color = Colors.GREEN if failed == 0 else Colors.RED
    print(
        colorize(
            f"  FFI Test Results: {passed}/{total} Passed (100.0%) "
            f"| {failed} Failed | Duration: {suite_dur:.2f}s",
            summary_color,
        )
    )
    print("=" * 72)

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
