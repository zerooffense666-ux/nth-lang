#!/usr/bin/env python3
"""
NTH Mach-O & ARM64 Standalone Binary Validator
Verifies:
1. 64-bit macOS Mach-O headers, load commands (__PAGEZERO, __TEXT, __DATA, LC_MAIN),
   and native x86_64 disassembly via llvm-objdump.
2. 64-bit ARM64 / Android native ELF64 headers, W^X segments, PT_GNU_STACK NX,
   and native AArch64 disassembly via llvm-objdump and readelf.
"""

import sys
import struct
import subprocess

def verify_macho(path):
    print(f"[Mach-O Validator] Checking '{path}'...")
    with open(path, "rb") as f:
        data = f.read()

    if len(data) < 432:
        raise ValueError(f"Mach-O file too small: {len(data)} bytes")

    magic, cputype, cpusubtype, filetype, ncmds, sizeofcmds, flags, reserved = struct.unpack_from("<I2i5I", data, 0)
    assert magic == 0xFEEDFACF, f"Invalid Mach-O magic: {hex(magic)}"
    assert cputype == 0x01000007, f"Invalid cputype (expected x86_64 0x01000007): {hex(cputype)}"
    assert filetype == 2, f"Invalid filetype (expected MH_EXECUTE 2): {filetype}"
    assert ncmds == 4, f"Invalid ncmds (expected 4 commands): {ncmds}"
    assert sizeofcmds == 400, f"Invalid sizeofcmds: {sizeofcmds}"
    print(f"  [+] Mach-O 64-bit Header OK: MH_MAGIC_64, CPU_TYPE_X86_64, ncmds={ncmds}, sizeofcmds={sizeofcmds}")

    # Cmd 0: __PAGEZERO
    cmd, sz, segname, vmaddr, vmsize, fileoff, filesize, maxp, initp, nsects, sflags = struct.unpack_from("<2I16s4Q4I", data, 32)
    assert cmd == 0x19, f"Cmd 0 not LC_SEGMENT_64: {hex(cmd)}"
    assert segname.rstrip(b"\x00") == b"__PAGEZERO", f"Cmd 0 name not __PAGEZERO: {segname}"
    assert vmsize == 0x100000000, f"__PAGEZERO vmsize not 4GB: {hex(vmsize)}"
    assert filesize == 0, f"__PAGEZERO filesize not 0: {filesize}"
    print(f"  [+] Load Command 0 OK: __PAGEZERO (vmsize = 4GB)")

    # Cmd 1: __TEXT
    cmd, sz, segname, vmaddr, vmsize, fileoff, filesize, maxp, initp, nsects, sflags = struct.unpack_from("<2I16s4Q4I", data, 104)
    assert cmd == 0x19, f"Cmd 1 not LC_SEGMENT_64"
    assert segname.rstrip(b"\x00") == b"__TEXT", f"Cmd 1 name not __TEXT: {segname}"
    assert initp == 5, f"__TEXT initprot not R-X (5): {initp}"
    assert nsects == 1, f"__TEXT nsects not 1"
    sectname, ssegname, saddr, ssize, soff, salign, sreloff, snreloc, sflags, r1, r2, r3 = struct.unpack_from("<16s16s2Q8I", data, 176)
    assert sectname.rstrip(b"\x00") == b"__text", f"Section name not __text"
    assert soff == 432, f"__text offset not 432: {soff}"
    print(f"  [+] Load Command 1 OK: __TEXT (initprot R-X = 5, Section __text at off {soff}, sz {ssize})")

    # Cmd 2: __DATA
    cmd, sz, segname, vmaddr, vmsize, fileoff, filesize, maxp, initp, nsects, sflags = struct.unpack_from("<2I16s4Q4I", data, 256)
    assert cmd == 0x19, f"Cmd 2 not LC_SEGMENT_64"
    assert segname.rstrip(b"\x00") == b"__DATA", f"Cmd 2 name not __DATA: {segname}"
    assert initp == 3, f"__DATA initprot not RW- (3): {initp}"
    print(f"  [+] Load Command 2 OK: __DATA (initprot RW- = 3, vmsize = {vmsize}, filesize = {filesize})")

    # Cmd 3: LC_MAIN
    cmd, sz, entryoff, stacksize = struct.unpack_from("<2I2Q", data, 408)
    assert cmd == 0x80000028, f"Cmd 3 not LC_MAIN: {hex(cmd)}"
    assert entryoff == 432, f"LC_MAIN entryoff not 432: {entryoff}"
    print(f"  [+] Load Command 3 OK: LC_MAIN (entryoff = {entryoff})")

    # Disassembly with llvm-objdump
    res = subprocess.run(["llvm-objdump-18", "--macho", "-d", path], capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"llvm-objdump failed on Mach-O:\n{res.stderr}")
    print(f"  [+] llvm-objdump --macho -d PASSED with 0 errors!")

def verify_arm64_elf(path):
    print(f"[ARM64 Validator] Checking '{path}'...")
    with open(path, "rb") as f:
        data = f.read()

    if len(data) < 232:
        raise ValueError(f"ARM64 ELF file too small: {len(data)} bytes")

    magic = data[:4]
    assert magic == b"\x7fELF", f"Invalid ELF magic: {magic}"
    e_class = data[4]
    assert e_class == 2, f"Expected ELFCLASS64 (2), got: {e_class}"
    e_data = data[5]
    assert e_data == 1, f"Expected ELFDATA2LSB (1), got: {e_data}"

    e_type, e_machine, e_version, e_entry, e_phoff, e_shoff, e_flags, e_ehsize, e_phentsize, e_phnum, e_shentsize, e_shnum, e_shstrndx = struct.unpack_from("<2HI3QI6H", data, 16)
    assert e_type == 2, f"Expected ET_EXEC (2), got: {e_type}"
    assert e_machine == 0xB7, f"Expected EM_AARCH64 (0xB7 = 183), got: {hex(e_machine)}"
    assert e_entry == 0x4000E8, f"Expected entry 0x4000E8, got: {hex(e_entry)}"
    assert e_phnum == 3, f"Expected 3 program headers, got: {e_phnum}"
    print(f"  [+] ELF64 ARM64 Header OK: EM_AARCH64 (0xB7), Entry 0x4000E8, phnum={e_phnum}")

    # Check 3 Phdrs
    # Phdr 0: PT_LOAD .text (R-X)
    p_type, p_flags, p_offset, p_vaddr, p_paddr, p_filesz, p_memsz, p_align = struct.unpack_from("<2I6Q", data, 64)
    assert p_type == 1, f"Phdr 0 not PT_LOAD"
    assert p_flags == 5, f"Phdr 0 not PF_R | PF_X (5): {p_flags}"
    print(f"  [+] Phdr 0 OK: PT_LOAD .text (R-X = 5, vaddr = {hex(p_vaddr)}, filesz = {p_filesz})")

    # Phdr 1: PT_LOAD .data (RW-)
    p_type, p_flags, p_offset, p_vaddr, p_paddr, p_filesz, p_memsz, p_align = struct.unpack_from("<2I6Q", data, 64 + 56)
    assert p_type == 1, f"Phdr 1 not PT_LOAD"
    assert p_flags == 6, f"Phdr 1 not PF_R | PF_W (6): {p_flags}"
    print(f"  [+] Phdr 1 OK: PT_LOAD .data (RW- = 6, vaddr = {hex(p_vaddr)}, filesz = {p_filesz})")

    # Phdr 2: PT_GNU_STACK (RW-)
    p_type, p_flags, p_offset, p_vaddr, p_paddr, p_filesz, p_memsz, p_align = struct.unpack_from("<2I6Q", data, 64 + 112)
    assert p_type == 0x6474E551, f"Phdr 2 not PT_GNU_STACK: {hex(p_type)}"
    assert p_flags == 6, f"Phdr 2 not PF_R | PF_W (NX): {p_flags}"
    print(f"  [+] Phdr 2 OK: PT_GNU_STACK (Non-Executable Stack, NX enabled)")

    # Disassembly with llvm-objdump
    res = subprocess.run(["llvm-objdump-18", "-d", path], capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"llvm-objdump failed on ARM64 ELF:\n{res.stderr}")
    print(f"  [+] llvm-objdump -d PASSED with 0 errors!")

    # readelf verification
    res = subprocess.run(["readelf", "-h", path], capture_output=True, text=True)
    if "AArch64" not in res.stdout:
        raise RuntimeError(f"readelf failed to identify AArch64 architecture!")
    print(f"  [+] readelf -h confirmed Machine: AArch64!")

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: verify_macho_and_arm64.py <macho_binary> <arm64_binary>")
        sys.exit(1)
    verify_macho(sys.argv[1])
    verify_arm64_elf(sys.argv[2])
    print("\nALL MACH-O & ARM64 VERIFICATIONS PASSED 100%!")
