#!/usr/bin/env python3
"""
NTH Bare-Metal QEMU / GRUB / BIOS Kernel Boot Packager & Launcher.

Takes an NTH bare-metal kernel (.nth or prebuilt -target kernel .elf) and builds:
  1. <stem>.elf      : NTH Multiboot2 x86_64 Kernel ELF64 (entry 0x100100)
  2. <stem>.bin      : NTH flat machine-code image (--emit-bin)
  3. <stem>.qemu.elf : Multiboot1 ELF32 + 32->64-bit Long-Mode trampoline ELF
                       (boots directly via `qemu-system-x86_64 -kernel <stem>.qemu.elf`)
  4. <stem>.img      : Standalone 512B BIOS MBR + Stage-2 16->32->64-bit raw disk image
                       (boots via `qemu-system-x86_64 -drive format=raw,file=<stem>.img`)
  5. <stem>.iso      : GRUB2 Multiboot2 ISO (built automatically if grub-mkrescue + xorriso exist)
"""

import argparse
import os
import shutil
import struct
import subprocess
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_NTH = os.path.join(REPO_ROOT, "nth")


def p16(v: int) -> bytes:
    return struct.pack("<H", v & 0xFFFF)


def p32(v: int) -> bytes:
    return struct.pack("<I", v & 0xFFFFFFFF)


def p64(v: int) -> bytes:
    return struct.pack("<Q", v & 0xFFFFFFFFFFFFFFFF)


def s8(v: int) -> bytes:
    return struct.pack("<b", v)


def extract_elf64_kernel(elf_path: str):
    """Extract contiguous physical image, base_vaddr, entry, and memsz from ELF64 PT_LOAD segments."""
    with open(elf_path, "rb") as f:
        data = f.read()

    if len(data) < 64 or data[:4] != b"\x7fELF" or data[4] != 2:
        raise ValueError(f"{elf_path} is not a valid 64-bit ELF binary")

    e_entry, e_phoff = struct.unpack_from("<QQ", data, 24)
    e_phentsize, e_phnum = struct.unpack_from("<HH", data, 54)

    segments = []
    for i in range(e_phnum):
        off = e_phoff + i * e_phentsize
        p_type, _p_flags = struct.unpack_from("<II", data, off)
        p_offset, p_vaddr, _p_paddr, p_filesz, p_memsz, _p_align = struct.unpack_from("<QQQQQQ", data, off + 8)
        if p_type == 1 and p_memsz > 0:
            segments.append((p_offset, p_vaddr, p_filesz, p_memsz))

    if not segments:
        raise ValueError(f"{elf_path} has no PT_LOAD segments")

    base_vaddr = min(s[1] for s in segments)
    max_file_end = max(s[1] + s[2] for s in segments)
    max_mem_end = max(s[1] + s[3] for s in segments)

    img = bytearray(max_file_end - base_vaddr)
    for p_offset, p_vaddr, p_filesz, _ in segments:
        if p_filesz > 0:
            start = p_vaddr - base_vaddr
            img[start : start + p_filesz] = data[p_offset : p_offset + p_filesz]

    return {
        "entry": e_entry,
        "base_vaddr": base_vaddr,
        "image": bytes(img),
        "memsz": max_mem_end - base_vaddr,
    }


def build_32to64_trampoline(base_addr: int, kernel_entry: int, pre_pm32: bytes = b"") -> bytes:
    """
    Emit shared 32-bit Protected Mode -> 64-bit Long Mode identity-paging trampoline:
      - Optional pre_pm32 32-bit code (e.g. MBR Stage-2 payload relocation)
      - Identity-maps first 1 GiB using 512 x 2MiB pages (PML4 at 0x70000)
      - Enables CR4.PAE, CR3, IA32_EFER.LME, CR0.PG|PE
      - Loads 64-bit GDT, far-jumps to CS=0x08 Long Mode
      - Reloads DS/ES/SS/FS/GS=0x10, sets RSP=0x200000, jumps to kernel_entry
    """
    buf = bytearray()
    buf += pre_pm32
    buf += b"\xfa\xfc"                          # cli; cld
    buf += b"\x31\xc0"                          # xor eax, eax
    buf += b"\xbf" + p32(0x00070000)            # mov edi, 0x70000
    buf += b"\xb9" + p32(3072)                  # mov ecx, 3072 (3 x 4KiB tables)
    buf += b"\xf3\xab"                          # rep stosd

    buf += b"\xc7\x05" + p32(0x00070000) + p32(0x00071003)  # mov dword [0x70000], 0x71003 (PML4[0])
    buf += b"\xc7\x05" + p32(0x00071000) + p32(0x00072003)  # mov dword [0x71000], 0x72003 (PDPT[0])

    buf += b"\xbf" + p32(0x00072000)            # mov edi, 0x72000
    buf += b"\xb8" + p32(0x00000083)            # mov eax, 0x83 (Present | RW | 2MiB PS)
    buf += b"\xb9" + p32(512)                   # mov ecx, 512
    loop_pd = len(buf)
    buf += b"\x89\x07"                          # mov [edi], eax
    buf += b"\x05" + p32(0x00200000)            # add eax, 2MiB
    buf += b"\x83\xc7\x08"                      # add edi, 8
    buf += b"\x49"                              # dec ecx
    buf += b"\x75" + s8(loop_pd - (len(buf) + 2))  # jnz loop_pd

    buf += b"\x0f\x20\xe0"                      # mov eax, cr4
    buf += b"\x83\xc8\x20"                      # or eax, 0x20 (PAE)
    buf += b"\x0f\x22\xe0"                      # mov cr4, eax

    buf += b"\xb8" + p32(0x00070000)            # mov eax, 0x70000
    buf += b"\x0f\x22\xd8"                      # mov cr3, eax

    buf += b"\xb9" + p32(0xC0000080)            # mov ecx, IA32_EFER
    buf += b"\x0f\x32"                          # rdmsr
    buf += b"\x0d" + p32(0x00000100)            # or eax, LME
    buf += b"\x0f\x30"                          # wrmsr

    buf += b"\x0f\x20\xc0"                      # mov eax, cr0
    buf += b"\x0d" + p32(0x80000001)            # or eax, PG | PE
    buf += b"\x0f\x22\xc0"                      # mov cr0, eax

    buf += b"\x0f\x01\x15"                      # lgdt [disp32]
    gdtr_patch = len(buf)
    buf += p32(0)

    buf += b"\xea"                              # jmp far ptr16:32
    lm64_patch = len(buf)
    buf += p32(0) + p16(0x0008)

    # 64-bit Long Mode entry
    lm64_off = len(buf)
    buf += b"\x66\xb8\x10\x00"                  # mov ax, 0x10
    buf += b"\x8e\xd8\x8e\xc0\x8e\xd0\x8e\xe0\x8e\xe8"  # ds/es/ss/fs/gs = 0x10
    buf += b"\x48\xbc" + p64(0x00200000)        # mov rsp, 0x200000
    buf += b"\x48\xb8" + p64(kernel_entry)      # mov rax, kernel_entry
    buf += b"\xff\xe0"                          # jmp rax

    while len(buf) % 8 != 0:
        buf += b"\x90"

    gdt64_off = len(buf)
    buf += p64(0x0000000000000000)              # 0x00: Null
    buf += p64(0x00AF9A000000FFFF)              # 0x08: 64-bit Code
    buf += p64(0x00AF92000000FFFF)              # 0x10: 64-bit Data

    gdtr64_off = len(buf)
    buf += p16(23) + p32(base_addr + gdt64_off)

    struct.pack_into("<I", buf, gdtr_patch, base_addr + gdtr64_off)
    struct.pack_into("<I", buf, lm64_patch, base_addr + lm64_off)
    return bytes(buf)


def build_multiboot1_qemu_elf(kernel: dict, out_path: str):
    """
    Build an ELF32 Multiboot1 wrapper loadable directly by `qemu-system-x86_64 -kernel`.
    PT_LOAD[0] -> 0x00300000 (Multiboot1 header + 32->64 trampoline, >=1MiB for QEMU -kernel)
    PT_LOAD[1] -> kernel['base_vaddr'] (0x100000 NTH kernel ELF image)
    """
    mb1_magic = 0x1BADB002
    mb1_flags = 0x00000003
    mb1_chk = (0 - (mb1_magic + mb1_flags)) & 0xFFFFFFFF

    tramp_vaddr = 0x00300000
    entry_vaddr = 0x00300010
    tramp_code = build_32to64_trampoline(entry_vaddr, kernel["entry"])

    seg0 = bytearray()
    seg0 += p32(mb1_magic) + p32(mb1_flags) + p32(mb1_chk)
    seg0 += b"\x90" * 4  # align entry to 0x300010
    seg0 += tramp_code

    hdr_sz = 52 + 2 * 32  # ELF32 Ehdr + 2 x Phdr32
    seg0_off = (hdr_sz + 0xFFF) & ~0xFFF  # 0x1000 page aligned
    seg1_off = (seg0_off + len(seg0) + 0xFFF) & ~0xFFF

    ehdr32 = bytearray(52)
    ehdr32[0:16] = b"\x7fELF\x01\x01\x01" + b"\x00" * 9  # ELF32 LE
    struct.pack_into("<HHIIIIIHHHHHH", ehdr32, 16,
                     2, 3, 1, entry_vaddr, 52, 0, 0, 52, 32, 2, 0, 0, 0)

    ph0 = struct.pack("<IIIIIIII",
                      1, seg0_off, tramp_vaddr, tramp_vaddr,
                      len(seg0), len(seg0), 7, 0x1000)
    ph1 = struct.pack("<IIIIIIII",
                      1, seg1_off, kernel["base_vaddr"], kernel["base_vaddr"],
                      len(kernel["image"]), kernel["memsz"], 7, 0x1000)

    blob = bytearray(seg1_off + len(kernel["image"]))
    blob[0:52] = ehdr32
    blob[52:84] = ph0
    blob[84:116] = ph1
    blob[seg0_off : seg0_off + len(seg0)] = seg0
    blob[seg1_off : seg1_off + len(kernel["image"])] = kernel["image"]

    with open(out_path, "wb") as f:
        f.write(blob)
    os.chmod(out_path, 0o755)


def build_bios_mbr_disk_image(kernel: dict, out_path: str):
    """
    Build a bootable raw disk image:
      LBA 0     (512B, 0x7C00): 16-bit Real-Mode MBR loading Stage-2 (4 sectors at 0x7E00)
      LBA 1..4  (2048B, 0x7E00): Stage-2 16->32 loader reading kernel at LBA 5.. into 0x10000,
                                 enabling A20, PM32 relocate -> 0x100000, then Long-Mode -> 0x100100
      LBA 5..N  : NTH kernel image (padded to 1.44 MiB disk image for BIOS compatibility)
    """
    k_img = kernel["image"]
    k_sectors = (len(k_img) + 511) // 512
    bss_bytes = max(0, kernel["memsz"] - len(k_img))

    # ---- Sector 0: 512-byte Real Mode MBR at 0x7C00 ----
    mbr = bytearray()
    mbr += b"\xfa\xfc"              # cli; cld
    mbr += b"\x31\xc0"              # xor ax, ax
    mbr += b"\x8e\xd8\x8e\xc0\x8e\xd0"  # ds = es = ss = 0
    mbr += b"\xbc\x00\x7c"          # mov sp, 0x7C00
    mbr += b"\xb4\x42"              # mov ah, 0x42 (INT 13h Extended Read)
    mbr += b"\xbe"                  # mov si, dap_addr
    mbr_dap_patch = len(mbr)
    mbr += p16(0)
    mbr += b"\xcd\x13"              # int 0x13
    mbr += b"\x73\x03"              # jnc ok (+3)
    mbr += b"\xf4\xeb\xfd"          # hlt; jmp $-3
    mbr += b"\xea\x00\x7e\x00\x00"  # jmp 0x0000:0x7E00

    dap_off = len(mbr)
    # Read 4 sectors (2KiB Stage 2) at LBA 1 -> 0x0000:0x7E00
    mbr += struct.pack("<BBHHHQ", 16, 0, 4, 0x7E00, 0x0000, 1)
    struct.pack_into("<H", mbr, mbr_dap_patch, 0x7C00 + dap_off)

    if len(mbr) > 510:
        raise RuntimeError(f"MBR overflow: {len(mbr)} bytes")
    mbr += b"\x00" * (510 - len(mbr))
    mbr += b"\x55\xaa"

    # ---- Stage 2 (loaded at 0x7E00, 4 sectors = 2048B) ----
    st2_base = 0x7E00
    st2 = bytearray()
    # Jump over data variables placed at fixed start, or put data after 16-bit loader!
    st2 += b"\x88\x16"              # mov [boot_drv], dl
    drv_patch1 = len(st2); st2 += p16(0)

    st2 += b"\xb9" + p16(k_sectors)  # mov cx, k_sectors
    rd_loop = len(st2)
    st2 += b"\x83\xf9\x40"          # cmp cx, 64
    st2 += b"\x76\x05"              # jbe .last (+5)
    st2 += b"\xb8\x40\x00"          # mov ax, 64
    st2 += b"\xeb\x02"              # jmp .do_rd (+2)
    st2 += b"\x89\xc8"              # .last: mov ax, cx
    st2 += b"\xa3"                  # .do_rd: mov [dap_cnt], ax
    cnt_patch1 = len(st2); st2 += p16(0)
    st2 += b"\xb4\x42"              # mov ah, 0x42
    st2 += b"\x8a\x16"              # mov dl, [boot_drv]
    drv_patch2 = len(st2); st2 += p16(0)
    st2 += b"\xbe"                  # mov si, dap2
    dap2_patch = len(st2); st2 += p16(0)
    st2 += b"\xcd\x13"              # int 0x13
    st2 += b"\x73\x03\xf4\xeb\xfd"  # jnc ok; hlt; jmp $-3
    st2 += b"\x81\x06"              # add word [dap_seg], 0x0800 (next 32KiB)
    seg_patch = len(st2); st2 += p16(0); st2 += p16(0x0800)
    st2 += b"\xa1"                  # mov ax, [dap_cnt]
    cnt_patch2 = len(st2); st2 += p16(0)
    st2 += b"\x01\x06"              # add [dap_lba_lo], ax
    lba0_patch = len(st2); st2 += p16(0)
    st2 += b"\x83\x16"              # adc word [dap_lba_lo+2], 0
    lba2_patch = len(st2); st2 += p16(0); st2 += b"\x00"
    st2 += b"\x29\xc1"              # sub cx, ax
    st2 += b"\x75" + s8(rd_loop - (len(st2) + 2))  # jnz rd_loop

    # Enable Fast A20 gate
    st2 += b"\xe4\x92\x0c\x02\xe6\x92"  # in al, 0x92; or al, 2; out 0x92, al

    # Enter 32-bit Protected Mode
    st2 += b"\x66\x0f\x01\x16"      # lgdtd [gdtr32]
    gdtr32_patch = len(st2); st2 += p16(0)
    st2 += b"\x0f\x20\xc0\x0c\x01\x0f\x22\xc0"  # mov eax,cr0; or al,1; mov cr0,eax
    st2 += b"\x66\xea"              # jmp far ptr16:32 0x08:pm32_start
    pm32_patch = len(st2); st2 += p32(0); st2 += p16(0x0008)

    # Data inside Stage 2 (before 32-bit block)
    drv_off = len(st2); st2 += b"\x00\x00"
    dap2_off = len(st2)
    # Initial DAP: count=0, offset=0, seg=0x1000 (0x10000), lba=5
    st2 += struct.pack("<BBHHHQ", 16, 0, 0, 0x0000, 0x1000, 5)

    while len(st2) % 8 != 0:
        st2 += b"\x90"
    gdt32_off = len(st2)
    st2 += p64(0x0000000000000000)  # Null
    st2 += p64(0x00CF9A000000FFFF)  # 32-bit Code 0x08
    st2 += p64(0x00CF92000000FFFF)  # 32-bit Data 0x10
    gdtr32_off = len(st2)
    st2 += p16(23) + p32(st2_base + gdt32_off)

    while len(st2) % 16 != 0:
        st2 += b"\x90"
    pm32_off = len(st2)

    # 32-bit pre-trampoline relocation: copy kernel from 0x10000 -> kernel["base_vaddr"] & clear BSS
    pre_pm32 = bytearray()
    pre_pm32 += b"\x66\xb8\x10\x00"              # mov ax, 0x10
    pre_pm32 += b"\x8e\xd8\x8e\xc0\x8e\xd0"      # ds=es=ss=0x10
    pre_pm32 += b"\xfc"                          # cld
    pre_pm32 += b"\xbe" + p32(0x00010000)        # mov esi, 0x10000
    pre_pm32 += b"\xbf" + p32(kernel["base_vaddr"])  # mov edi, 0x100000
    pre_pm32 += b"\xb9" + p32(len(k_img))        # mov ecx, len(k_img)
    pre_pm32 += b"\xf3\xa4"                      # rep movsb
    if bss_bytes > 0:
        pre_pm32 += b"\x31\xc0"                  # xor eax, eax
        pre_pm32 += b"\xb9" + p32(bss_bytes)     # mov ecx, bss_bytes
        pre_pm32 += b"\xf3\xaa"                  # rep stosb

    st2 += build_32to64_trampoline(st2_base + pm32_off, kernel["entry"], bytes(pre_pm32))

    # Patch Stage-2 16-bit addresses
    struct.pack_into("<H", st2, drv_patch1, st2_base + drv_off)
    struct.pack_into("<H", st2, drv_patch2, st2_base + drv_off)
    struct.pack_into("<H", st2, dap2_patch, st2_base + dap2_off)
    struct.pack_into("<H", st2, cnt_patch1, st2_base + dap2_off + 2)
    struct.pack_into("<H", st2, cnt_patch2, st2_base + dap2_off + 2)
    struct.pack_into("<H", st2, seg_patch, st2_base + dap2_off + 6)
    struct.pack_into("<H", st2, lba0_patch, st2_base + dap2_off + 8)
    struct.pack_into("<H", st2, lba2_patch, st2_base + dap2_off + 10)
    struct.pack_into("<H", st2, gdtr32_patch, st2_base + gdtr32_off)
    struct.pack_into("<I", st2, pm32_patch, st2_base + pm32_off)

    if len(st2) > 2048:
        raise RuntimeError(f"Stage-2 overflow: {len(st2)} > 2048 bytes")
    st2_padded = bytes(st2) + b"\x00" * (2048 - len(st2))

    # Kernel sectors starting LBA 5, padded to 1.44 MiB floppy/disk minimum
    k_padded = k_img + b"\x00" * ((512 - (len(k_img) % 512)) % 512)
    disk = bytearray(mbr) + bytearray(st2_padded) + bytearray(k_padded)
    min_disk = 1440 * 1024
    if len(disk) < min_disk:
        disk += b"\x00" * (min_disk - len(disk))

    with open(out_path, "wb") as f:
        f.write(disk)


def maybe_build_grub_iso(elf_path: str, iso_path: str) -> bool:
    if not (shutil.which("grub-mkrescue") and shutil.which("xorriso")):
        return False
    iso_root = os.path.join(os.path.dirname(iso_path), ".iso_root")
    grub_dir = os.path.join(iso_root, "boot", "grub")
    os.makedirs(grub_dir, exist_ok=True)
    shutil.copy2(elf_path, os.path.join(iso_root, "boot", "kernel.elf"))
    with open(os.path.join(grub_dir, "grub.cfg"), "w") as f:
        f.write('set timeout=0\nset default=0\nmenuentry "NTH Ring-0 Kernel" {\n    multiboot2 /boot/kernel.elf\n    boot\n}\n')
    r = subprocess.run(["grub-mkrescue", "-o", iso_path, iso_root], capture_output=True, text=True)
    shutil.rmtree(iso_root, ignore_errors=True)
    return r.returncode == 0


def main():
    ap = argparse.ArgumentParser(description="NTH Bare-Metal QEMU Kernel Packager & Runner")
    ap.add_argument("source", help="Input .nth kernel source file (or .elf if --prebuilt-elf)")
    ap.add_argument("--nth", default=DEFAULT_NTH, help="Path to nth compiler binary")
    ap.add_argument("--out-dir", default=None, help="Output build directory (default: build/<stem>)")
    ap.add_argument("--prebuilt-elf", action="store_true", help="Treat input as prebuilt -target kernel ELF64")
    ap.add_argument("--run", action="store_true", help="Launch qemu-system-x86_64 if installed")
    ap.add_argument("--boot-mode", choices=["kernel", "disk"], default="kernel",
                    help="QEMU boot mode: 'kernel' (-kernel .qemu.elf) or 'disk' (MBR .img)")
    ap.add_argument("--no-display", action="store_true", help="Pass -display none -serial stdio to QEMU")
    args = ap.parse_args()

    src_abs = os.path.abspath(args.source)
    stem = os.path.splitext(os.path.basename(src_abs))[0]
    out_dir = os.path.abspath(args.out_dir or os.path.join(REPO_ROOT, "build", stem))
    os.makedirs(out_dir, exist_ok=True)

    elf_path = os.path.join(out_dir, f"{stem}.elf")
    bin_path = os.path.join(out_dir, f"{stem}.bin")
    qemu_elf_path = os.path.join(out_dir, f"{stem}.qemu.elf")
    img_path = os.path.join(out_dir, f"{stem}.img")
    iso_path = os.path.join(out_dir, f"{stem}.iso")

    if args.prebuilt_elf:
        shutil.copy2(src_abs, elf_path)
    else:
        for extra, outp in (([], elf_path), (["--emit-bin"], bin_path)):
            cmd = [args.nth, "-target", "kernel", "-O2", *extra, src_abs, "-o", outp]
            r = subprocess.run(cmd, cwd=REPO_ROOT, capture_output=True, text=True)
            if r.returncode != 0:
                sys.stderr.write(r.stdout + r.stderr)
                sys.exit(r.returncode)

    kernel = extract_elf64_kernel(elf_path)
    build_multiboot1_qemu_elf(kernel, qemu_elf_path)
    build_bios_mbr_disk_image(kernel, img_path)
    iso_ok = maybe_build_grub_iso(elf_path, iso_path)

    print(f"[NTH QEMU Setup] Kernel entry : 0x{kernel['entry']:X} (base 0x{kernel['base_vaddr']:X}, {len(kernel['image'])}B)")
    print(f"[NTH QEMU Setup] ELF64 Kernel : {elf_path}")
    print(f"[NTH QEMU Setup] QEMU ELF32   : {qemu_elf_path}")
    print(f"[NTH QEMU Setup] BIOS MBR Img : {img_path} ({os.path.getsize(img_path)} bytes)")
    if iso_ok:
        print(f"[NTH QEMU Setup] GRUB2 ISO    : {iso_path}")

    qemu_bin = shutil.which("qemu-system-x86_64")
    if args.boot_mode == "kernel":
        qemu_cmd = ["qemu-system-x86_64", "-m", "128M", "-kernel", qemu_elf_path, "-serial", "stdio"]
    else:
        qemu_cmd = ["qemu-system-x86_64", "-m", "128M", "-drive", f"format=raw,file={img_path}", "-serial", "stdio"]
    if args.no_display:
        qemu_cmd += ["-display", "none"]

    if args.run:
        if not qemu_bin:
            print("[NTH QEMU Setup] 'qemu-system-x86_64' is not installed on this machine.")
            print("  Direct ELF boot : qemu-system-x86_64 -m 128M -kernel " + qemu_elf_path + " -serial stdio -display none")
            print("  BIOS MBR boot   : qemu-system-x86_64 -m 128M -drive format=raw,file=" + img_path + " -serial stdio")
            print("  GDB Debug stub  : qemu-system-x86_64 -s -S -kernel " + qemu_elf_path + " -serial stdio")
            sys.exit(0)
        os.execvp(qemu_bin, qemu_cmd)
    else:
        print("\nLaunch commands:")
        print(f"  1) Direct QEMU -kernel (serial) : qemu-system-x86_64 -m 128M -kernel {qemu_elf_path} -serial stdio -display none")
        print(f"  2) BIOS MBR Disk (VGA + serial) : qemu-system-x86_64 -m 128M -drive format=raw,file={img_path} -serial stdio")
        print(f"  3) Kernel GDB Debug (-s -S)     : qemu-system-x86_64 -s -S -m 128M -kernel {qemu_elf_path} -serial stdio")


if __name__ == "__main__":
    main()
