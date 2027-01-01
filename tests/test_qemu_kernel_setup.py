#!/usr/bin/env python3
"""
Milestone 4 Verification: QEMU Bare-Metal Kernel Boot Setup
Validates:
  - examples/kernel/ring0_demo.nth builds cleanly with -target kernel -O2
  - tools/qemu_boot.py generates:
      1) ELF64 Multiboot2 kernel (.elf) + flat binary (.bin)
      2) ELF32 Multiboot1 + 32->64-bit Long-Mode trampoline image (.qemu.elf)
      3) 512B BIOS MBR + Stage-2 16->32->64-bit raw disk image (.img)
  - Deep x86-64/x86-32/x86-16 disassembly + GDT/GDTR/MB1/MB2/MBR structure checks
  - Live QEMU execution on BOTH Multiboot1 (-kernel .qemu.elf) AND BIOS MBR
    (-drive format=raw,file=.img) when qemu-system-x86_64 is available
"""

import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NTH_BIN = os.environ.get("COMPILER", os.path.join(REPO_ROOT, "nth"))
PACKAGER = os.path.join(REPO_ROOT, "tools", "qemu_boot.py")
DEMO_NTH = os.path.join(REPO_ROOT, "examples", "kernel", "ring0_demo.nth")


def run_cmd(cmd, timeout=30):
    return subprocess.run(cmd, cwd=REPO_ROOT, capture_output=True, text=True, timeout=timeout)


def run_qemu_serial(qemu_bin, extra_args):
    try:
        r = subprocess.run(
            [qemu_bin, "-m", "128M", *extra_args, "-serial", "stdio", "-display", "none", "-no-reboot"],
            capture_output=True, text=True, timeout=5,
        )
        return r.stdout + r.stderr
    except subprocess.TimeoutExpired as exc:
        out = exc.stdout.decode("utf-8", errors="replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
        err = exc.stderr.decode("utf-8", errors="replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
        return out + err


def main():
    assert os.path.exists(NTH_BIN), f"Missing compiler: {NTH_BIN}"
    assert os.path.exists(PACKAGER), f"Missing packager: {PACKAGER}"
    assert os.path.exists(DEMO_NTH), f"Missing demo kernel: {DEMO_NTH}"

    with tempfile.TemporaryDirectory() as td:
        build_dir = os.path.join(td, "ring0_demo")
        res = run_cmd([sys.executable, PACKAGER, DEMO_NTH, "--nth", NTH_BIN, "--out-dir", build_dir])
        assert res.returncode == 0, f"qemu_boot.py failed:\n{res.stdout}\n{res.stderr}"

        elf_path = os.path.join(build_dir, "ring0_demo.elf")
        bin_path = os.path.join(build_dir, "ring0_demo.bin")
        qemu_elf_path = os.path.join(build_dir, "ring0_demo.qemu.elf")
        img_path = os.path.join(build_dir, "ring0_demo.img")
        for p in (elf_path, bin_path, qemu_elf_path, img_path):
            assert os.path.exists(p), f"Expected output missing: {p}"

        # 1. Verify Kernel ELF64 + Multiboot2 header + GDTR/GDT
        elf_bytes = open(elf_path, "rb").read()
        assert elf_bytes[:4] == b"\x7fELF" and elf_bytes[4] == 2
        e_entry = struct.unpack_from("<Q", elf_bytes, 24)[0]
        assert e_entry == 0x100100, f"Expected kernel e_entry=0x100100, got {hex(e_entry)}"
        mb2_magic, mb2_arch, mb2_len, mb2_chk = struct.unpack_from("<IIII", elf_bytes, 0xE0)
        assert mb2_magic == 0xE85250D6
        assert ((mb2_magic + mb2_arch + mb2_len + mb2_chk) & 0xFFFFFFFF) == 0

        # 2. Disassemble Ring-0 Demo Kernel flat binary
        od = run_cmd(["objdump", "-D", "-M", "intel", "-b", "binary", "-m", "i386:x86-64", "--adjust-vma=0x100100", bin_path])
        assert od.returncode == 0, od.stderr
        dis = od.stdout.lower()
        assert not re.search(r"\bsyscall\b", dis), "Bare-metal kernel emitted syscall!"
        for pat in (
            r"\biretq\b",
            r"add\s+rsp,0x8\s*\n[^\n]*\biretq\b",
            r"\blidt\b",
            r"\brdtsc\b",
            r"\bsfence\b",
            r"\bmfence\b",
            r"\bmov\s+\w+,cr3\b",
            r"\bmov\s+\w+,cr2\b",
            r"0x3f8",
            r"0xb8000",
        ):
            assert re.search(pat, dis), f"Ring-0 kernel missing pattern '{pat}'"

        # 3. Verify QEMU Multiboot1 ELF32 + 32->64-bit Long Mode trampoline + 64-bit stub
        qbytes = open(qemu_elf_path, "rb").read()
        assert qbytes[:4] == b"\x7fELF" and qbytes[4] == 1, "Expected 32-bit ELF wrapper"
        q_machine = struct.unpack_from("<H", qbytes, 18)[0]
        q_entry, q_phoff = struct.unpack_from("<II", qbytes, 24)
        assert q_machine == 3 and q_entry == 0x00300010
        mb1_magic, mb1_flags, mb1_chk = struct.unpack_from("<III", qbytes, 0x1000)
        assert mb1_magic == 0x1BADB002
        assert ((mb1_magic + mb1_flags + mb1_chk) & 0xFFFFFFFF) == 0

        p0_filesz = struct.unpack_from("<I", qbytes, q_phoff + 16)[0]
        tramp_bytes = qbytes[0x1010 : 0x1000 + p0_filesz]
        tramp_path = os.path.join(td, "tramp.bin")
        open(tramp_path, "wb").write(tramp_bytes)
        od_tramp = run_cmd(["objdump", "-D", "-M", "intel", "-b", "binary", "-m", "i386", "--adjust-vma=0x300010", tramp_path])
        assert od_tramp.returncode == 0
        tdis = od_tramp.stdout.lower()
        for pat in (r"mov\s+cr4,eax", r"mov\s+cr3,eax", r"\brdmsr\b", r"\bwrmsr\b", r"mov\s+cr0,eax", r"\blgdtd\b", r"jmp\s+0x8:0x300"):
            assert re.search(pat, tdis), f"32->64 trampoline missing '{pat}':\n{tdis}"

        # Verify 64-bit jump stub and 64-bit GDT descriptors in trampoline
        m_lm = re.search(r"jmp\s+0x8:(0x[0-9a-f]+)", tdis)
        assert m_lm, "Could not locate far jump target in trampoline"
        lm64_addr = int(m_lm.group(1), 16)
        lm64_off = lm64_addr - 0x00300010
        lm64_path = os.path.join(td, "lm64.bin")
        open(lm64_path, "wb").write(tramp_bytes[lm64_off : lm64_off + 36])
        od_lm = run_cmd(["objdump", "-D", "-M", "intel", "-b", "binary", "-m", "i386:x86-64", f"--adjust-vma={hex(lm64_addr)}", lm64_path])
        assert od_lm.returncode == 0
        lmdis = od_lm.stdout.lower()
        assert "movabs rax,0x100100" in lmdis and "movabs rsp,0x200000" in lmdis and "jmp    rax" in lmdis, lmdis

        # Verify GDTR & GDT in trampoline
        m_gdtr = re.search(r"lgdtd\s+ds:(0x[0-9a-f]+)", tdis)
        assert m_gdtr
        gdtr_off = int(m_gdtr.group(1), 16) - 0x00300010
        gdt_lim, gdt_base = struct.unpack_from("<HI", tramp_bytes, gdtr_off)
        assert gdt_lim == 23
        gdt_off = gdt_base - 0x00300010
        g0, g1, g2 = struct.unpack_from("<QQQ", tramp_bytes, gdt_off)
        assert g0 == 0 and g1 == 0x00AF9A000000FFFF and g2 == 0x00AF92000000FFFF

        # 4. Verify 512B BIOS MBR + Stage-2 raw disk image
        img = open(img_path, "rb").read()
        assert len(img) >= 1440 * 1024
        assert img[510:512] == b"\x55\xaa", "Missing MBR 0x55AA signature"
        assert img[5 * 512 : 5 * 512 + len(elf_bytes)] == elf_bytes, "Payload at LBA 5 does not match ELF64 kernel image"

        mbr_path = os.path.join(td, "mbr.bin")
        open(mbr_path, "wb").write(img[:512])
        od_mbr = run_cmd(["objdump", "-D", "-M", "intel", "-b", "binary", "-m", "i8086", "--adjust-vma=0x7c00", mbr_path])
        assert od_mbr.returncode == 0 and "int    0x13" in od_mbr.stdout.lower()

        st2_path = os.path.join(td, "st2.bin")
        open(st2_path, "wb").write(img[512 : 512 + 0x90])
        od_st2 = run_cmd(["objdump", "-D", "-M", "intel", "-b", "binary", "-m", "i8086", "--adjust-vma=0x7e00", st2_path])
        assert od_st2.returncode == 0
        st2_dis = od_st2.stdout.lower()
        assert "in     al,0x92" in st2_dis and "out    0x92,al" in st2_dis and "lgdtd" in st2_dis, st2_dis

        # 5. Live QEMU boot tests (both Multiboot1 ELF32 AND BIOS MBR disk) when qemu-system-x86_64 exists
        qemu_bin = shutil.which("qemu-system-x86_64")
        if qemu_bin:
            out_kernel = run_qemu_serial(qemu_bin, ["-kernel", qemu_elf_path])
            assert "NTH Bare-Metal Kernel Boot OK" in out_kernel, f"QEMU -kernel boot missing banner:\n{out_kernel}"
            assert "MMIO Scratch OK" in out_kernel, f"QEMU -kernel boot missing MMIO check:\n{out_kernel}"

            out_disk = run_qemu_serial(qemu_bin, ["-drive", f"format=raw,file={img_path}"])
            assert "NTH Bare-Metal Kernel Boot OK" in out_disk, f"QEMU MBR boot missing banner:\n{out_disk}"
            assert "MMIO Scratch OK" in out_disk, f"QEMU MBR boot missing MMIO check:\n{out_disk}"
            print("[PASS] QEMU Boot Setup verified WITH live qemu-system-x86_64 execution (-kernel ELF32 + BIOS MBR disk)!")
        else:
            print(
                f"[PASS] QEMU Boot Setup statically verified: ELF64={len(elf_bytes)}B, "
                f"QEMU_ELF32={len(qbytes)}B (MB1=0x{mb1_magic:08X}), MBR_IMG={len(img)}B (0x55AA), "
                f"0 syscalls (qemu-system-x86_64 not installed on host for runtime emulation)"
            )


if __name__ == "__main__":
    main()
