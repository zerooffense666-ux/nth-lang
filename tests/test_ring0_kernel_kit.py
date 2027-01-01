#!/usr/bin/env python3
"""
Pillar 3 Verification: Complete Ring-0 Kernel Kit
Tests -target kernel ELF64 + --emit-bin flat binary, Multiboot2 headers,
64-bit GDT/GDTR, zero-syscall kernel print (COM1 0x3F8), @interrupt and
@interrupt_err (add rsp, 8; iretq), port I/O (inb/outb/inw/outw/inl/outl),
MSR/CPUID/CR/RFLAGS/CS/IDT helpers, and VGA text output.
"""

import os
import re
import struct
import subprocess
import sys
import tempfile


REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NTH_BIN = os.path.join(REPO_ROOT, "nth")

KERNEL_SRC = r"""#[no_std]

@interrupt
fn timer_isr():
    hardware.outb(0x20, 0x20)

@interrupt_err
fn pf_handler(err_code: int, rip: int):
    val fault_addr = hardware.read_cr2()
    if (err_code & 1) == 0:
        hardware.serial_putc(0x3F8, 80)
    if rip != 0 && fault_addr != 0:
        hardware.serial_putc(0x3F8, 70)

fn kernel_main():
    hardware.cli()
    hardware.serial_init(0x3F8)
    hardware.serial_putc(0x3F8, 75)
    print("NTH Ring-0 Kernel Ready")
    print(42)

    val attr = vga.color(15, 1)
    vga.clear(attr)
    vga.print(0, 0, "NTH RING0 OK", attr)

    val idt_base = 0x200000
    val idtr_addr = 0x201000
    hardware.idt_set_gate(idt_base, 14, pf_handler, 0x8E)
    hardware.idt_set_gate(idt_base, 32, timer_isr, 0x8E)
    poke16(idtr_addr, 4095)
    poke64(idtr_addr + 2, idt_base)
    hardware.lidt(idtr_addr)
    hardware.lgdt(0x1000B8)
    hardware.ltr(0x28)

    hardware.outb(0x80, 0xAA)
    val b = hardware.inb(0x80)
    hardware.outw(0xCF8, 0x1234)
    val w = hardware.inw(0xCF8)
    hardware.outl(0xCFC, 0x12345678)
    val d = hardware.inl(0xCFC)

    val efer = hardware.rdmsr(0xC0000080)
    hardware.wrmsr(0xC0000080, efer | 1)

    val leaf0 = hardware.cpuid(0)
    val ebx0 = hardware.cpuid_ebx(0)
    val ecx0 = hardware.cpuid_ecx(0)
    val edx0 = hardware.cpuid_edx(0)

    val cr0 = hardware.read_cr0()
    val cr3 = hardware.read_cr3()
    val cr4 = hardware.read_cr4()
    hardware.write_cr3(cr3)
    hardware.invlpg(0x1000)

    val rf = hardware.read_rflags()
    val cs = hardware.read_cs()
    if (b + w + d + leaf0 + ebx0 + ecx0 + edx0 + cr0 + cr4 + rf + cs) != 0:
        hardware.pause()

    hardware.sti()
    hardware.hlt()

kernel_main()
"""


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, check=False)


def main():
    assert os.path.exists(NTH_BIN), f"Compiler not found at {NTH_BIN}"

    with tempfile.TemporaryDirectory() as tmp:
        src_path = os.path.join(tmp, "ring0_kernel.nth")
        elf_path = os.path.join(tmp, "ring0_kernel.elf")
        bin_path = os.path.join(tmp, "ring0_kernel.bin")
        with open(src_path, "w", encoding="utf-8") as f:
            f.write(KERNEL_SRC)

        # 1. Compile Multiboot2 ELF64 kernel
        res_elf = run([NTH_BIN, "-target", "kernel", src_path, "-o", elf_path])
        if res_elf.returncode != 0:
            print("ELF compile failed:\n", res_elf.stdout, res_elf.stderr)
            sys.exit(1)

        # 2. Compile flat bare-metal binary
        res_bin = run([NTH_BIN, "-target", "kernel", "--emit-bin", src_path, "-o", bin_path])
        if res_bin.returncode != 0:
            print("Flat binary compile failed:\n", res_bin.stdout, res_bin.stderr)
            sys.exit(1)

        with open(bin_path, "rb") as f:
            flat_bytes = f.read()
        with open(elf_path, "rb") as f:
            elf_bytes = f.read()

        assert len(flat_bytes) > 0x100, f"Flat binary too small: {len(flat_bytes)}"
        assert elf_bytes[:4] == b"\x7fELF", "Invalid ELF magic"

        # 3. Verify ELF64 header via readelf
        re_res = run(["readelf", "-h", "-l", elf_path])
        assert re_res.returncode == 0, f"readelf failed: {re_res.stderr}"
        assert "ELF64" in re_res.stdout, "Expected ELF64"
        assert "EXEC" in re_res.stdout, "Expected EXEC ELF type"
        assert "Advanced Micro Devices X86-64" in re_res.stdout, "Expected x86-64 machine"
        assert "0x100100" in re_res.stdout, "Expected kernel entry point 0x100100"
        assert "0x0000000000100000" in re_res.stdout, "Expected PT_LOAD at 0x100000"

        # 4. Verify GDTR at 0xB8, 64-bit GDT at 0xC8, Multiboot2 header at 0xE0 in kernel ELF header
        gdtr_limit, gdtr_base = struct.unpack_from("<HQ", elf_bytes, 0xB8)
        assert gdtr_limit == 23, f"Expected GDTR limit 23, got {gdtr_limit}"
        assert gdtr_base == 0x1000C8, f"Expected GDTR base 0x1000C8, got {hex(gdtr_base)}"

        gdt_null, gdt_code, gdt_data = struct.unpack_from("<QQQ", elf_bytes, 0xC8)
        assert gdt_null == 0, f"Expected null GDT entry 0, got {hex(gdt_null)}"
        assert (gdt_code & (1 << 53)) != 0, f"Expected 64-bit L-bit set in GDT code: {hex(gdt_code)}"
        assert gdt_data != 0, "Expected non-zero GDT data descriptor"

        mb2_magic, mb2_arch, mb2_len, mb2_chk = struct.unpack_from("<IIII", elf_bytes, 0xE0)
        assert mb2_magic == 0xE85250D6, f"Expected Multiboot2 magic 0xE85250D6, got {hex(mb2_magic)}"
        assert mb2_arch == 0, f"Expected Multiboot2 arch 0, got {mb2_arch}"
        assert mb2_len == 24, f"Expected Multiboot2 length 24, got {mb2_len}"
        assert ((mb2_magic + mb2_arch + mb2_len + mb2_chk) & 0xFFFFFFFF) == 0, "Multiboot2 checksum mismatch"

        # 5. Disassemble flat binary (raw kernel machine code)
        od_res = run([
            "objdump", "-D", "-M", "intel",
            "-b", "binary", "-m", "i386:x86-64",
            "--adjust-vma=0x100100",
            bin_path,
        ])
        assert od_res.returncode == 0, f"objdump failed: {od_res.stderr}"
        dis = od_res.stdout

        # Zero syscall instructions anywhere in kernel code
        syscall_lines = [ln for ln in dis.splitlines() if re.search(r"\bsyscall\b", ln)]
        assert not syscall_lines, f"Kernel code must not emit syscall! Found:\n" + "\n".join(syscall_lines)

        # @interrupt and @interrupt_err epilogues
        iretq_count = len(re.findall(r"\biretq\b", dis))
        assert iretq_count >= 2, f"Expected >=2 iretq instructions, got {iretq_count}"
        assert re.search(r"add\s+rsp,0x8\s*\n[^\n]*\biretq\b", dis), (
            "Expected 'add rsp, 0x8' immediately before 'iretq' for @interrupt_err"
        )

        # Port I/O instructions
        for pat in [
            r"\bout\s+dx,al\b",
            r"\bout\s+dx,ax\b",
            r"\bout\s+dx,eax\b",
            r"\bin\s+al,dx\b",
            r"\bin\s+ax,dx\b",
            r"\bin\s+eax,dx\b",
        ]:
            assert re.search(pat, dis), f"Missing instruction matching {pat}"

        # Privileged Ring-0 instructions
        for pat in [
            r"\blgdt\b",
            r"\blidt\b",
            r"\bltr\b",
            r"\brdmsr\b",
            r"\bwrmsr\b",
            r"\bcpuid\b",
            r"\binvlpg\b",
            r"\bhlt\b",
            r"\bpause\b",
            r"\bcli\b",
            r"\bsti\b",
        ]:
            assert re.search(pat, dis), f"Missing privileged instruction matching {pat}"

        # COM1 0x3F8 and VGA 0xB8000 constants
        assert "0x3f8" in dis.lower(), "Expected COM1 port 0x3F8 in kernel disassembly"
        assert "0xb8000" in dis.lower(), "Expected VGA buffer 0xB8000 in kernel disassembly"

        print(
            f"[PASS] Ring-0 Kernel Kit verified: ELF64={len(elf_bytes)}B, "
            f"flat_bin={len(flat_bytes)}B, Multiboot2=0x{mb2_magic:08X}, "
            f"iretq={iretq_count} (with add rsp,8 before iretq), syscalls=0"
        )


if __name__ == "__main__":
    main()
