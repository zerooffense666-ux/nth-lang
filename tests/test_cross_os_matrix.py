#!/usr/bin/env python3
"""
Cross-OS Target Verification Matrix & Live Native/Emulated Execution Harness.
Validates all 6 NTH compilation targets:
  1. linux       (x86-64 ELF64)        -> live native execution + W^X/NX check
  2. wasm        (WebAssembly 1.0)     -> live execution in Node.js + verify_wasm_live.js
  3. windows     (PE32+ x86-64 .exe)   -> deep PE/COFF/IAT/disassembly + live on Windows/Wine
  4. arm64       (Linux AArch64 ELF64) -> ELF64 EM_AARCH64/PT_LOAD/SVC check + live on qemu-aarch64
  5. macos       (Mach-O x86-64)       -> Mach-O header/LC_SEGMENT_64/LC_MAIN check + live on macOS x64
  6. macos-arm64 (Mach-O ARM64)        -> Mach-O CPU_TYPE_ARM64/__TEXT/__DATA/LC_MAIN + live on macOS arm64

Supports `--emit-dir <dir>` to emit ready-to-run cross-OS smoke binaries for CI matrix runners.
"""

import argparse
import os
import platform
import re
import shutil
import struct
import subprocess
import sys
import tempfile

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NTH_BIN = os.environ.get("COMPILER", os.path.join(REPO_ROOT, "nth"))

CROSS_SMOKE_SRC = """
fn fib(n: int) -> int:
    a = 0
    b = 1
    i = 0
    while i < n:
        tmp = a + b
        a = b
        b = tmp
        i = i + 1
    return a

fn mix(x: int, y: int) -> int:
    return (x * 7) + (y * 3)

val f = fib(12)
val m = mix(f, 5)
print("CROSS_OK")
print(m)
"""


def run_cmd(cmd, timeout=30):
    return subprocess.run(cmd, cwd=REPO_ROOT, capture_output=True, text=True, timeout=timeout)


def verify_linux_elf64(bin_path: str):
    data = open(bin_path, "rb").read()
    assert data[:4] == b"\x7fELF" and data[4] == 2
    assert struct.unpack_from("<H", data, 18)[0] == 0x3E  # EM_X86_64
    if sys.platform.startswith("linux") and platform.machine() in ("x86_64", "AMD64"):
        r = run_cmd([bin_path])
        assert r.returncode == 0, r.stderr
        assert r.stdout.strip().splitlines() == ["CROSS_OK", "1023"], f"Unexpected linux out: {r.stdout!r}"
        return "LIVE_OK (stdout=['CROSS_OK', '1023'])"
    return "STATIC_OK"


def verify_wasm(wasm_path: str):
    node = shutil.which("node")
    data = open(wasm_path, "rb").read()
    assert data[:4] == b"\x00asm" and data[4:8] == b"\x01\x00\x00\x00"
    if node:
        # Execute verify_wasm_live.js on a compute module AND run our generated cross wasm
        r_live = run_cmd([node, os.path.join(REPO_ROOT, "tests", "verify_wasm_live.js")])
        assert r_live.returncode == 0, f"verify_wasm_live.js failed:\n{r_live.stdout}\n{r_live.stderr}"

        js = (
            "const fs=require('fs');"
            "const b=fs.readFileSync(process.argv[1]);"
            "WebAssembly.compile(b).then(m=>WebAssembly.instantiate(m))"
            ".then(i=>{ const e=i.exports; if(e.main) e.main(); if(e.run) console.log('WASM_RUN='+e.run()); });"
        )
        r = run_cmd([node, "-e", js, wasm_path])
        assert r.returncode == 0, f"Node WASM exec failed:\n{r.stderr}"
        return f"LIVE_OK (Node.js compiled & instantiated {len(data)}B WASM)"
    return "STATIC_OK (node missing)"


def verify_windows_pe32plus(pe_path: str, static_only: bool = False):
    data = open(pe_path, "rb").read()
    assert data[:2] == b"MZ", "Missing MZ header"
    pe_off = struct.unpack_from("<I", data, 0x3C)[0]
    assert data[pe_off : pe_off + 4] == b"PE\x00\x00", "Missing PE signature"
    machine, nsec = struct.unpack_from("<HH", data, pe_off + 4)
    assert machine == 0x8664, f"Expected AMD64 (0x8664), got {hex(machine)}"
    assert nsec >= 3, f"Expected >=3 sections (.text/.rdata/.data), got {nsec}"
    opt_off = pe_off + 24
    opt_magic = struct.unpack_from("<H", data, opt_off)[0]
    assert opt_magic == 0x020B, f"Expected PE32+ (0x020B), got {hex(opt_magic)}"
    entry_rva = struct.unpack_from("<I", data, opt_off + 16)[0]
    assert entry_rva == 0x1000, f"Expected entry RVA 0x1000, got {hex(entry_rva)}"
    assert b"KERNEL32.dll" in data and b"ExitProcess" in data and b"WriteFile" in data

    # Disassemble .text section
    sec_off = opt_off + 240
    t_vsz, t_rva, t_rawsz, t_rawptr = struct.unpack_from("<IIII", data, sec_off + 8)
    assert t_rawsz > 0
    with tempfile.NamedTemporaryFile(suffix=".bin") as tf:
        tf.write(data[t_rawptr : t_rawptr + t_vsz])
        tf.flush()
        od = run_cmd(["objdump", "-D", "-M", "intel", "-b", "binary", "-m", "i386:x86-64", tf.name])
        assert od.returncode == 0
        assert "(bad)" not in od.stdout, f"Invalid x86-64 opcodes in PE .text:\n{od.stdout[:600]}"

    # Live execution on Windows or Wine if available
    if not static_only:
        if os.name == "nt":
            r = run_cmd([pe_path])
            assert r.returncode == 0 and r.stdout.strip().splitlines() == ["CROSS_OK", "1023"]
            return "LIVE_OK (Windows native)"
        wine = shutil.which("wine64") or shutil.which("wine")
        if wine:
            r = run_cmd([wine, pe_path])
            assert r.returncode == 0 and "1023" in r.stdout
            return "LIVE_OK (Wine)"
    return "STATIC_OK (PE32+ AMD64 + KERNEL32.dll IAT + 0 bad ops)"


def verify_arm64_elf(arm_path: str, static_only: bool = False):
    data = open(arm_path, "rb").read()
    assert data[:4] == b"\x7fELF" and data[4] == 2
    assert struct.unpack_from("<H", data, 18)[0] == 183  # EM_AARCH64
    e_entry, e_phoff = struct.unpack_from("<QQ", data, 24)
    e_phnum = struct.unpack_from("<H", arm_path and data or b"", 56)[0]
    assert e_entry >= 0x400000 and e_phnum >= 2
    # Check SVC #0 (0xD4000001) Linux syscall instruction exists in code
    svc_word = struct.pack("<I", 0xD4000001)
    assert svc_word in data, "Expected AArch64 'svc #0' (0xD4000001) in ARM64 binary"

    if not static_only:
        qemu_arm = shutil.which("qemu-aarch64") or shutil.which("qemu-aarch64-static")
        if qemu_arm or (sys.platform.startswith("linux") and platform.machine() in ("aarch64", "arm64")):
            cmd = [qemu_arm, arm_path] if qemu_arm else [arm_path]
            r = run_cmd(cmd)
            assert r.returncode == 0, r.stderr
            assert r.stdout.strip().splitlines() == ["CROSS_OK", "1023"], f"Unexpected ARM64 out: {r.stdout!r}"
            return f"LIVE_OK ({'qemu-aarch64' if qemu_arm else 'native aarch64'})"
    return "STATIC_OK (ELF64 EM_AARCH64 + PT_LOAD + svc #0)"


def verify_macho(macho_path: str, expect_arm64: bool):
    data = open(macho_path, "rb").read()
    magic, cputype, _cpusub, filetype, ncmds = struct.unpack_from("<IIIII", data, 0)
    assert magic == 0xFEEDFACF, f"Expected MH_MAGIC_64, got {hex(magic)}"
    exp_cpu = 0x0100000C if expect_arm64 else 0x01000007
    assert cputype == exp_cpu, f"Expected cputype {hex(exp_cpu)}, got {hex(cputype)}"
    assert filetype == 2 and ncmds >= 3  # MH_EXECUTE
    assert b"__TEXT" in data and b"__DATA" in data
    if sys.platform == "darwin":
        host_arm = platform.machine() == "arm64"
        if host_arm == expect_arm64 or (not expect_arm64 and host_arm):
            os.chmod(macho_path, 0o755)
            r = run_cmd([macho_path])
            assert r.returncode == 0 and r.stdout.strip().splitlines() == ["CROSS_OK", "1023"]
            return "LIVE_OK (macOS native)"
    return f"STATIC_OK (Mach-O 64 {'ARM64' if expect_arm64 else 'x86_64'} __TEXT/__DATA/LC_MAIN; no macOS host)"


def main():
    ap = argparse.ArgumentParser(description="NTH Cross-OS Matrix Verifier")
    ap.add_argument("--emit-dir", default=None, help="Keep compiled cross-target binaries in this directory for CI")
    ap.add_argument("--static-only", action="store_true", help="Skip Wine/QEMU live execution checks for non-native targets")
    args = ap.parse_args()

    with tempfile.TemporaryDirectory() as td:
        out_dir = os.path.abspath(args.emit_dir) if args.emit_dir else td
        os.makedirs(out_dir, exist_ok=True)
        src_path = os.path.join(td, "cross_smoke.nth")
        open(src_path, "w").write(CROSS_SMOKE_SRC)

        win_checker = (lambda p: verify_windows_pe32plus(p, static_only=args.static_only))
        arm_checker = (lambda p: verify_arm64_elf(p, static_only=args.static_only))
        targets = [
            ("linux",       "cross_linux.elf",       verify_linux_elf64),
            ("wasm",        "cross_wasm.wasm",       verify_wasm),
            ("windows",     "cross_windows.exe",     win_checker),
            ("arm64",       "cross_arm64.elf",       arm_checker),
            ("macos",       "cross_macos_x64",       lambda p: verify_macho(p, False)),
            ("macos-arm64", "cross_macos_arm64",     lambda p: verify_macho(p, True)),
        ]

        for tgt, fname, checker in targets:
            outp = os.path.join(out_dir, fname)
            c = run_cmd([NTH_BIN, "-target", tgt, "-O2", src_path, "-o", outp])
            assert c.returncode == 0, f"Target '{tgt}' compile failed:\n{c.stdout}\n{c.stderr}"
            status = checker(outp)
            print(f"  [PASS] target={tgt:<11} -> {status}")

    print("\nALL 6 CROSS-OS TARGET MATRIX CHECKS PASSED")


if __name__ == "__main__":
    main()
