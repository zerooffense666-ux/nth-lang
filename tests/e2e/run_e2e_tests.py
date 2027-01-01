#!/usr/bin/env python3
"""
=============================================================================
  NTH Language & Native Compiler Unified E2E Test Runner
  Comprehensive 4-Tier Opaque-Box Verification Harness
=============================================================================
"""

import os
import sys
import time
import json
import argparse
import subprocess
import tempfile
import shutil
from pathlib import Path

DEFAULT_COMPILER_PATHS = [
    os.path.abspath(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "nth")),
    "./nth",
    "/tmp/nth",
    "/home/zero/.gemini/antigravity/scratch/work/nth",
    "/home/zero/.gemini/antigravity/scratch/nth",
]

def find_compiler(explicit_path=None):
    if explicit_path:
        p = os.path.abspath(explicit_path)
        if os.path.isfile(p) and os.access(p, os.X_OK):
            return p
        raise FileNotFoundError(f"Specified compiler not executable: {explicit_path}")
    
    for candidate in DEFAULT_COMPILER_PATHS:
        if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
            return os.path.abspath(candidate)
    
    # Try finding in PATH
    which_nth = shutil.which("nth")
    if which_nth:
        return os.path.abspath(which_nth)
    
    # Return default fallback
    return "/home/zero/.gemini/antigravity/scratch/work/nth"

def parse_metadata(file_path):
    metadata = {
        "id": Path(file_path).stem,
        "feature": 0,
        "tier": 1,
        "milestone": "M1",
        "expect_exit": 0,
        "expect_stdout_contains": [],
        "expect_stderr_contains": [],
        "compiler_flags": [],
        "description": "",
        "skip": False,
        "skip_reason": "",
    }
    
    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            line_str = line.strip()
            if not line_str.startswith("#"):
                continue
            
            line_no_hash = line_str.lstrip("#").strip()
            if ":" not in line_no_hash:
                continue
            
            key, val = line_no_hash.split(":", 1)
            key = key.strip().upper()
            val = val.strip()
            
            if key == "TEST":
                metadata["id"] = val
            elif key == "FEATURE":
                try:
                    metadata["feature"] = int(val.split("-")[0].split(",")[0].strip())
                except ValueError:
                    metadata["feature"] = val
            elif key == "TIER":
                try:
                    metadata["tier"] = int(val)
                except ValueError:
                    metadata["tier"] = val
            elif key == "MILESTONE":
                metadata["milestone"] = val.upper()
            elif key == "EXPECT_EXIT":
                try:
                    metadata["expect_exit"] = int(val)
                except ValueError:
                    metadata["expect_exit"] = 0
            elif key == "EXPECT_STDOUT_CONTAINS":
                metadata["expect_stdout_contains"].append(val)
            elif key == "EXPECT_STDERR_CONTAINS":
                metadata["expect_stderr_contains"].append(val)
            elif key == "COMPILER_FLAGS":
                metadata["compiler_flags"].extend(val.split())
            elif key == "DESCRIPTION":
                metadata["description"] = val
            elif key == "SKIP":
                metadata["skip"] = (val.lower() in ["true", "1", "yes"])
            elif key == "SKIP_REASON":
                metadata["skip_reason"] = val

    return metadata

def run_single_test(test_file, compiler_path, timeout_sec=10, verbose=False):
    test_file = os.path.abspath(test_file)
    compiler_path = os.path.abspath(compiler_path)
    meta = parse_metadata(test_file)
    test_id = meta["id"]
    start_time = time.time()
    
    if meta["skip"]:
        return {
            "id": test_id,
            "path": test_file,
            "tier": meta["tier"],
            "feature": meta["feature"],
            "milestone": meta["milestone"],
            "status": "SKIPPED",
            "duration": 0.0,
            "details": f"Skipped: {meta['skip_reason']}",
        }
    
    temp_dir = tempfile.mkdtemp(prefix="nth_e2e_")
    try:
        # Determine test type: .nth file vs .py/.sh helper
        ext = os.path.splitext(test_file)[1]
        
        if ext == ".nth":
            out_bin = os.path.join(temp_dir, "test_prog.bin")
            # Build compilation command
            compile_cmd = [compiler_path, test_file, "-o", out_bin] + meta["compiler_flags"]
            
            # Execute compilation
            try:
                comp_res = subprocess.run(
                    compile_cmd,
                    capture_output=True,
                    text=True,
                    timeout=timeout_sec,
                    cwd=temp_dir,
                )
            except subprocess.TimeoutExpired:
                return {
                    "id": test_id,
                    "path": test_file,
                    "tier": meta["tier"],
                    "feature": meta["feature"],
                    "milestone": meta["milestone"],
                    "status": "TIMEOUT",
                    "duration": timeout_sec,
                    "details": "Compilation timed out",
                }
            
            # If negative compilation test is expected (e.g., trait conformance check failing at compile time)
            if meta["expect_exit"] != 0 and not os.path.exists(out_bin):
                duration = time.time() - start_time
                combined_err = comp_res.stderr + comp_res.stdout
                
                # Check expected error substring
                for exp_err in meta["expect_stderr_contains"]:
                    if exp_err not in combined_err:
                        return {
                            "id": test_id,
                            "path": test_file,
                            "tier": meta["tier"],
                            "feature": meta["feature"],
                            "milestone": meta["milestone"],
                            "status": "FAIL",
                            "duration": duration,
                            "details": f"Expected compiler error '{exp_err}' not found in compiler output",
                            "output": combined_err,
                        }
                return {
                    "id": test_id,
                    "path": test_file,
                    "tier": meta["tier"],
                    "feature": meta["feature"],
                    "milestone": meta["milestone"],
                    "status": "PASS",
                    "duration": duration,
                    "details": "Compile-time validation caught expected error cleanly",
                }
            
            if comp_res.returncode != 0:
                duration = time.time() - start_time
                return {
                    "id": test_id,
                    "path": test_file,
                    "tier": meta["tier"],
                    "feature": meta["feature"],
                    "milestone": meta["milestone"],
                    "status": "FAIL",
                    "duration": duration,
                    "details": f"Compilation failed with exit code {comp_res.returncode}",
                    "output": comp_res.stderr or comp_res.stdout,
                }
            
            # Execute compiled binary
            try:
                run_res = subprocess.run(
                    [out_bin],
                    capture_output=True,
                    text=True,
                    timeout=timeout_sec,
                    cwd=temp_dir,
                )
            except subprocess.TimeoutExpired:
                return {
                    "id": test_id,
                    "path": test_file,
                    "tier": meta["tier"],
                    "feature": meta["feature"],
                    "milestone": meta["milestone"],
                    "status": "TIMEOUT",
                    "duration": timeout_sec,
                    "details": "Execution timed out",
                }
            
            duration = time.time() - start_time
            
            # Verify exit code
            if run_res.returncode != meta["expect_exit"]:
                return {
                    "id": test_id,
                    "path": test_file,
                    "tier": meta["tier"],
                    "feature": meta["feature"],
                    "milestone": meta["milestone"],
                    "status": "FAIL",
                    "duration": duration,
                    "details": f"Exit code mismatch: expected {meta['expect_exit']}, got {run_res.returncode}",
                    "output": run_res.stderr or run_res.stdout,
                }
            
            # Verify expected stdout substrings
            for exp_str in meta["expect_stdout_contains"]:
                if exp_str not in run_res.stdout:
                    return {
                        "id": test_id,
                        "path": test_file,
                        "tier": meta["tier"],
                        "feature": meta["feature"],
                        "milestone": meta["milestone"],
                        "status": "FAIL",
                        "duration": duration,
                        "details": f"Expected stdout substring '{exp_str}' not found",
                        "output": run_res.stdout,
                    }
            
            # Verify expected stderr substrings
            for exp_err in meta["expect_stderr_contains"]:
                if exp_err not in run_res.stderr:
                    return {
                        "id": test_id,
                        "path": test_file,
                        "tier": meta["tier"],
                        "feature": meta["feature"],
                        "milestone": meta["milestone"],
                        "status": "FAIL",
                        "duration": duration,
                        "details": f"Expected stderr substring '{exp_err}' not found",
                        "output": run_res.stderr,
                    }
            
            return {
                "id": test_id,
                "path": test_file,
                "tier": meta["tier"],
                "feature": meta["feature"],
                "milestone": meta["milestone"],
                "status": "PASS",
                "duration": duration,
                "details": "Assertions verified cleanly",
            }
            
        elif ext == ".py":
            # Run python script test
            env = os.environ.copy()
            env["NTH_COMPILER"] = compiler_path
            res = subprocess.run(
                [sys.executable, test_file],
                capture_output=True,
                text=True,
                timeout=timeout_sec,
                cwd=temp_dir,
                env=env,
            )
            duration = time.time() - start_time
            if res.returncode == 0:
                return {
                    "id": test_id,
                    "path": test_file,
                    "tier": meta["tier"],
                    "feature": meta["feature"],
                    "milestone": meta["milestone"],
                    "status": "PASS",
                    "duration": duration,
                    "details": "Python test script passed cleanly",
                }
            else:
                return {
                    "id": test_id,
                    "path": test_file,
                    "tier": meta["tier"],
                    "feature": meta["feature"],
                    "milestone": meta["milestone"],
                    "status": "FAIL",
                    "duration": duration,
                    "details": f"Python test script failed with exit code {res.returncode}",
                    "output": res.stderr or res.stdout,
                }
        else:
            return {
                "id": test_id,
                "path": test_file,
                "tier": meta["tier"],
                "feature": meta["feature"],
                "milestone": meta["milestone"],
                "status": "SKIPPED",
                "duration": 0.0,
                "details": f"Unknown file extension: {ext}",
            }
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)

def discover_tests(base_dir, filter_tier=None, filter_milestone=None, filter_feature=None, filter_pattern=None):
    tests = []
    base_path = Path(base_dir)
    
    for ext in ["*.nth", "*.py"]:
        for file_path in base_path.rglob(ext):
            fname = file_path.name
            if fname == "run_e2e_tests.py" or fname.startswith("gen_") or fname.startswith("build_") or fname.startswith("generate_"):
                continue
            
            p_str = str(file_path)
            meta = parse_metadata(p_str)
            
            if filter_tier is not None:
                if str(meta["tier"]) not in [str(t) for t in filter_tier]:
                    continue
            
            if filter_milestone is not None:
                if meta["milestone"] not in filter_milestone:
                    continue
            
            if filter_feature is not None:
                if str(meta["feature"]) not in [str(f) for f in filter_feature]:
                    continue
            
            if filter_pattern is not None:
                if filter_pattern.lower() not in p_str.lower() and filter_pattern.lower() not in meta["id"].lower():
                    continue
            
            tests.append(p_str)
            
    tests.sort()
    return tests

def main():
    parser = argparse.ArgumentParser(description="NTH Unified E2E Test Suite Runner")
    parser.add_argument("--compiler", type=str, help="Path to NTH compiler binary")
    parser.add_argument("--tier", type=str, help="Filter by tier (comma-separated: 1,2,3,4)")
    parser.add_argument("--milestone", type=str, help="Filter by milestone (comma-separated: M1,M2,M3,M4,M5,M6)")
    parser.add_argument("--feature", type=str, help="Filter by feature ID (comma-separated: 1..30)")
    parser.add_argument("--test", type=str, help="Filter by test name or path pattern")
    parser.add_argument("--timeout", type=float, default=10.0, help="Per-test timeout in seconds")
    parser.add_argument("--json-report", type=str, help="Write JSON summary report to file")
    parser.add_argument("--verbose", action="store_true", help="Verbose test execution output")
    parser.add_argument("--list-only", action="store_true", help="List discovered tests without executing")
    args = parser.parse_args()

    script_dir = os.path.dirname(os.path.abspath(__file__))
    compiler = find_compiler(args.compiler)
    
    tiers = [int(x.strip()) for x in args.tier.split(",")] if args.tier else None
    milestones = [x.strip().upper() for x in args.milestone.split(",")] if args.milestone else None
    features = [int(x.strip()) for x in args.feature.split(",")] if args.feature else None

    test_files = discover_tests(
        script_dir,
        filter_tier=tiers,
        filter_milestone=milestones,
        filter_feature=features,
        filter_pattern=args.test,
    )

    print("=" * 76)
    print("  NTH 4-TIER E2E VERIFICATION TEST RUNNER")
    print("=" * 76)
    print(f"  Compiler Binary : {compiler}")
    print(f"  Test Directory  : {script_dir}")
    print(f"  Discovered Tests: {len(test_files)}")
    if tiers:
        print(f"  Filter Tiers    : {tiers}")
    if milestones:
        print(f"  Filter Milestones: {milestones}")
    if features:
        print(f"  Filter Features : {features}")
    print("=" * 76 + "\n")

    if args.list_only:
        for tf in test_files:
            m = parse_metadata(tf)
            print(f"[{m['milestone']}|Tier {m['tier']}|F{m['feature']}] {m['id']} -> {os.path.relpath(tf, script_dir)}")
        print(f"\nTotal: {len(test_files)} tests listed.")
        return 0

    results = []
    passed = 0
    failed = 0
    skipped = 0
    timed_out = 0

    t_start = time.time()

    for idx, tf in enumerate(test_files, 1):
        res = run_single_test(tf, compiler, timeout_sec=args.timeout, verbose=args.verbose)
        results.append(res)
        
        status = res["status"]
        if status == "PASS":
            passed += 1
            status_tag = "\033[32m[PASS]\033[0m" if sys.stdout.isatty() else "[PASS]"
        elif status == "FAIL":
            failed += 1
            status_tag = "\033[31m[FAIL]\033[0m" if sys.stdout.isatty() else "[FAIL]"
        elif status == "TIMEOUT":
            timed_out += 1
            status_tag = "\033[33m[TIME]\033[0m" if sys.stdout.isatty() else "[TIME]"
        else:
            skipped += 1
            status_tag = "\033[34m[SKIP]\033[0m" if sys.stdout.isatty() else "[SKIP]"

        rel_path = os.path.relpath(tf, script_dir)
        feat_str = f"{res['feature']:02d}" if isinstance(res['feature'], int) else f"{str(res['feature'])[:2]:>2s}"
        print(f"{status_tag} ({idx:3d}/{len(test_files)}) [{res['milestone']}|T{res['tier']}|F{feat_str}] {res['id']:35s} ({res['duration']:.2f}s)")
        
        if status in ["FAIL", "TIMEOUT"] and "details" in res:
            print(f"       Reason: {res['details']}")
            if args.verbose and "output" in res and res["output"]:
                print("       --- Output ---")
                for l in res["output"].strip().split("\n")[:10]:
                    print(f"       | {l}")
                print("       --------------")

    total_duration = time.time() - t_start

    print("\n" + "=" * 76)
    print("  E2E TEST RUN SUMMARY")
    print("=" * 76)
    print(f"  Total Tests : {len(test_files)}")
    print(f"  Passed      : {passed}")
    print(f"  Failed      : {failed}")
    print(f"  Timed Out   : {timed_out}")
    print(f"  Skipped     : {skipped}")
    print(f"  Total Time  : {total_duration:.2f}s")
    
    if len(test_files) > 0:
        pass_rate = (passed / len(test_files)) * 100.0
        print(f"  Pass Rate   : {pass_rate:.1f}%")
    print("=" * 76)

    if args.json_report:
        report_data = {
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "compiler": compiler,
            "total": len(test_files),
            "passed": passed,
            "failed": failed,
            "timed_out": timed_out,
            "skipped": skipped,
            "duration": total_duration,
            "results": results,
        }
        with open(args.json_report, "w", encoding="utf-8") as jf:
            json.dump(report_data, jf, indent=2)
        print(f"\nWrote JSON execution report to: {args.json_report}")

    return 0 if (failed == 0 and timed_out == 0) else 1

if __name__ == "__main__":
    sys.exit(main())
