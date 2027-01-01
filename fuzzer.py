#!/usr/bin/env python3
"""
NTH Compiler Fuzzing Harness
Proactively tests the NTH compiler for crashes, timeouts, silent acceptance of
invalid syntax, and codegen segfaults on mutated/adversarial inputs.
"""

import argparse
import os
import random
import resource
import shutil
import signal
import subprocess
import sys
import tempfile
from pathlib import Path


def disable_core_dump():
    try:
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    except Exception:
        pass

DANGEROUS_TOKENS = ("syscall", "poke", "raw.", "file.", "os.", "exec", "system", "unlink", "rmdir", "mmio.", "asm(")

KEYWORDS = [
    "fn", "mk", "def", "if", "elif", "else", "while", "for", "in",
    "give", "return", "struct", "trait", "impl", "macro", "match",
    "async", "await", "yield", "import", "global", "defer", "try",
    "catch", "unsafe", "assert", "print", "true", "false", "and", "or", "not",
]

EDGE_FRAGMENTS = [
    "((((((((((1))))))))))",
    "\"unterminated string",
    "fn foo<T>(x: T): T:\n    return x\n",
    "if:\n    return 1\n",
    "99999999999999999999999999999999999999",
    "0xDEADBEEFCAFEBABE",
    "1.23e+999",
    "a = 1 / 0\n",
    "macro M:\n    1 + 1\n",
    "\x00\xff\xfe",
    "x = " + "+".join(["1"] * 200) + "\n",
    "#[packed]\nstruct P:\n    a: u8\n    b: u64\nprint(sizeof(P))\n",
    "asm(\"add rax, rbx\" : out(rax) : in(rbx, 1) : clobber(r12, \"memory\"))\n",
    "asm(\"mov rax, cr3\", \"invalid_op_xxx\")\n",
    "print(offsetof(NonExistent, field))\n",
    "mmio.write64(0x1000, mmio.read8(0x1000))\n",
]


def collect_seeds(root_dir: Path):
    seeds = []
    search_dirs = [root_dir, root_dir / "tests", root_dir / "examples"]
    seen = set()
    for base in search_dirs:
        if not base.exists():
            continue
        if base == root_dir:
            candidates = list(base.glob("*.nth"))
        else:
            candidates = list(base.rglob("*.nth"))
        for p in candidates:
            rp = p.resolve()
            if rp in seen:
                continue
            if p.name.startswith("tmp_fuzz") or "fuzz_crashes" in p.parts:
                continue
            try:
                if p.stat().st_size <= 65536:
                    seen.add(rp)
                    seeds.append(p)
            except OSError:
                continue
    return sorted(seeds)


def mutate_text(content: str, rng: random.Random) -> tuple[str, str]:
    strategy = rng.choice([
        "char_flip", "char_insert", "char_delete",
        "truncate", "keyword_inject", "edge_inject", "garbage",
    ])
    if not content or strategy == "garbage":
        length = rng.randint(5, 80)
        garbage = "".join(rng.choice("abcdefghijklmnopqrstuvwxyz0123456789 \n\t:()[]{}<>+-*/=!@$%^&*\"'\\") for _ in range(length))
        return garbage, "garbage"

    chars = list(content)
    idx = rng.randint(0, len(chars) - 1)

    if strategy == "char_flip":
        for _ in range(rng.randint(1, 5)):
            pos = rng.randint(0, len(chars) - 1)
            chars[pos] = chr(rng.randint(32, 126))
        return "".join(chars), strategy

    if strategy == "char_insert":
        chars.insert(idx, chr(rng.randint(0, 127)))
        return "".join(chars), strategy

    if strategy == "char_delete":
        span = rng.randint(1, min(16, len(chars)))
        del chars[idx:idx + span]
        return "".join(chars), strategy

    if strategy == "truncate":
        cut = rng.randint(1, max(1, len(chars) - 1))
        return "".join(chars[:cut]), strategy

    if strategy == "keyword_inject":
        kw = rng.choice(KEYWORDS)
        return content[:idx] + f" {kw} " + content[idx:], strategy

    if strategy == "edge_inject":
        frag = rng.choice(EDGE_FRAGMENTS)
        return content[:idx] + "\n" + frag + "\n" + content[idx:], strategy

    return content, strategy


def is_safe_to_execute(source: str) -> bool:
    low = source.lower()
    return not any(tok in low for tok in DANGEROUS_TOKENS)


def format_signal(rc: int) -> str:
    if rc < 0:
        sig = -rc
        try:
            name = signal.Signals(sig).name
        except ValueError:
            name = f"SIG{sig}"
        return f"{rc} ({name})"
    return str(rc)


def main():
    parser = argparse.ArgumentParser(description="NTH Compiler Fuzzing Suite")
    parser.add_argument("--compiler", default="./nth", help="Path to compiler binary (default: ./nth)")
    parser.add_argument("--iterations", type=int, default=100, help="Number of fuzz iterations (default: 100)")
    parser.add_argument("--seed", type=int, default=42, help="PRNG seed for reproducibility (default: 42)")
    parser.add_argument("--timeout", type=float, default=2.0, help="Per-invocation timeout in seconds")
    parser.add_argument("--log", default="fuzz_results.log", help="Summary log output path")
    parser.add_argument("--crash-dir", default="fuzz_crashes", help="Directory to store crash reproducers")
    args = parser.parse_args()

    compiler_path = os.path.abspath(args.compiler)
    if not (os.path.isfile(compiler_path) and os.access(compiler_path, os.X_OK)):
        print(f"[ERROR] Compiler binary not executable: {compiler_path}", file=sys.stderr)
        sys.exit(2)

    root_dir = Path(".").resolve()
    seeds = collect_seeds(root_dir)
    if not seeds:
        print("[ERROR] No seed .nth files found.", file=sys.stderr)
        sys.exit(2)

    rng = random.Random(args.seed)
    crash_dir = Path(args.crash_dir)
    crash_dir.mkdir(parents=True, exist_ok=True)

    stats = {
        "iterations": args.iterations,
        "compiler_crashes": 0,
        "compiler_timeouts": 0,
        "compiler_clean_errors": 0,
        "compiler_accepted": 0,
        "silent_garbage_accepted": 0,
        "invalid_elf_outputs": 0,
        "codegen_segfaults": 0,
        "codegen_ok": 0,
        "codegen_skipped_unsafe": 0,
    }
    findings = []

    print(f"=== NTH Fuzzing Suite ===")
    print(f"Compiler   : {compiler_path}")
    print(f"Seeds      : {len(seeds)} files")
    print(f"Iterations : {args.iterations} (PRNG seed={args.seed})")

    with tempfile.TemporaryDirectory(prefix="nth_fuzz_") as tmpdir:
        tmp = Path(tmpdir)
        for i in range(args.iterations):
            seed_file = rng.choice(seeds)
            try:
                raw_content = seed_file.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue

            mutated, strategy = mutate_text(raw_content, rng)
            src_path = tmp / f"fuzz_{i}.nth"
            out_path = tmp / f"fuzz_{i}.bin"
            src_path.write_text(mutated, encoding="utf-8", errors="ignore")

            try:
                res = subprocess.run(
                    [compiler_path, str(src_path), "-o", str(out_path)],
                    capture_output=True,
                    text=True,
                    timeout=args.timeout,
                    preexec_fn=disable_core_dump,
                )
            except subprocess.TimeoutExpired:
                stats["compiler_timeouts"] += 1
                repro = crash_dir / f"timeout_{i:04d}_{strategy}.nth"
                repro.write_text(mutated, encoding="utf-8", errors="ignore")
                findings.append(f"[TIMEOUT] iter={i} seed={seed_file.name} strategy={strategy} saved={repro}")
                continue

            if res.returncode < 0:
                stats["compiler_crashes"] += 1
                repro = crash_dir / f"compiler_crash_{i:04d}_{strategy}.nth"
                repro.write_text(mutated, encoding="utf-8", errors="ignore")
                findings.append(
                    f"[COMPILER_CRASH] iter={i} rc={format_signal(res.returncode)} "
                    f"seed={seed_file.name} strategy={strategy} saved={repro}"
                )
                continue

            if res.returncode != 0:
                stats["compiler_clean_errors"] += 1
                continue

            stats["compiler_accepted"] += 1
            if strategy == "garbage":
                stats["silent_garbage_accepted"] += 1
                if stats["silent_garbage_accepted"] <= 5:
                    repro = crash_dir / f"silent_garbage_{i:04d}.nth"
                    repro.write_text(mutated, encoding="utf-8", errors="ignore")
                    findings.append(
                        f"[SILENT_GARBAGE_ACCEPT] iter={i} compiler exited 0 on random garbage! saved={repro}"
                    )

            if not out_path.exists():
                continue

            header = out_path.read_bytes()[:4]
            if header != b"\x7fELF":
                stats["invalid_elf_outputs"] += 1
                repro = crash_dir / f"bad_elf_{i:04d}_{strategy}.nth"
                repro.write_text(mutated, encoding="utf-8", errors="ignore")
                findings.append(f"[INVALID_ELF] iter={i} magic={header!r} saved={repro}")
                continue

            if not is_safe_to_execute(mutated):
                stats["codegen_skipped_unsafe"] += 1
                continue

            os.chmod(out_path, 0o755)
            try:
                run_res = subprocess.run(
                    [str(out_path)],
                    capture_output=True,
                    timeout=1.0,
                    preexec_fn=disable_core_dump,
                )
                if run_res.returncode < 0:
                    stats["codegen_segfaults"] += 1
                    if stats["codegen_segfaults"] <= 10:
                        repro = crash_dir / f"codegen_crash_{i:04d}_{strategy}.nth"
                        repro.write_text(mutated, encoding="utf-8", errors="ignore")
                        findings.append(
                            f"[CODEGEN_CRASH] iter={i} binary rc={format_signal(run_res.returncode)} "
                            f"seed={seed_file.name} strategy={strategy} saved={repro}"
                        )
                else:
                    stats["codegen_ok"] += 1
            except subprocess.TimeoutExpired:
                # Infinite loop in mutated program is expected for mutated loops
                pass
            except OSError as e:
                stats["invalid_elf_outputs"] += 1
                findings.append(f"[EXEC_ERROR] iter={i} error={e}")

    summary_lines = [
        "============================================================",
        "  NTH COMPILER FUZZING REPORT",
        "============================================================",
        f"  Compiler               : {compiler_path}",
        f"  Iterations             : {stats['iterations']}",
        f"  Compiler Crashes       : {stats['compiler_crashes']}",
        f"  Compiler Timeouts      : {stats['compiler_timeouts']}",
        f"  Clean Syntax Rejects   : {stats['compiler_clean_errors']}",
        f"  Compiled (Exit 0)      : {stats['compiler_accepted']}",
        f"  Silent Garbage Accepts : {stats['silent_garbage_accepted']}",
        f"  Invalid ELF Outputs    : {stats['invalid_elf_outputs']}",
        f"  Codegen Binary Crashes : {stats['codegen_segfaults']}",
        f"  Codegen Safe Exec OK   : {stats['codegen_ok']}",
        f"  Exec Skipped (Unsafe)  : {stats['codegen_skipped_unsafe']}",
        "============================================================",
    ]
    report_text = "\n".join(summary_lines) + "\n"
    if findings:
        report_text += "\nSample Findings (reproducers in " + args.crash_dir + "/):\n"
        report_text += "\n".join(findings[:30]) + "\n"

    Path(args.log).write_text(report_text, encoding="utf-8")
    print(report_text)

    total_issues = (
        stats["compiler_crashes"]
        + stats["compiler_timeouts"]
        + stats["silent_garbage_accepted"]
        + stats["invalid_elf_outputs"]
        + stats["codegen_segfaults"]
    )
    if total_issues > 0:
        print(f"[FUZZ] Detected {total_issues} issue(s). See {args.log} and {args.crash_dir}/")
        sys.exit(1)
    print("[FUZZ] Zero issues detected.")
    sys.exit(0)


if __name__ == "__main__":
    main()
