#!/usr/bin/env python3
"""
Milestone 2 & 3 Verification:
  - #[packed] structs, exact unaligned field widths (u8/u16/u32/u64), offsetof(), Struct.at(addr), Struct.size()
  - mmio module (read8/16/32/64, write8/16/32/64, barrier, rmb, wmb, mb) & IR non-elimination
  - Inline ASM: extended constraints (out/in/clobber), register-allocated NTH vars, Ring-0 instructions
"""

import os
import re
import subprocess
import sys
import tempfile

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NTH_BIN = os.environ.get("COMPILER", os.path.join(REPO_ROOT, "nth"))


def run_cmd(cmd, cwd=REPO_ROOT):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=30)


def compile_and_run(src: str, extra_flags=()):
    with tempfile.TemporaryDirectory() as td:
        src_path = os.path.join(td, "prog.nth")
        bin_path = os.path.join(td, "prog")
        with open(src_path, "w") as f:
            f.write(src)
        c = run_cmd([NTH_BIN, "-O2", *extra_flags, src_path, "-o", bin_path])
        assert c.returncode == 0, f"Compile failed:\n{c.stdout}\n{c.stderr}"
        r = run_cmd([bin_path])
        assert r.returncode == 0, f"Runtime failed ({r.returncode}):\n{r.stdout}\n{r.stderr}"
        return r.stdout.strip()


def dump_ir(src: str) -> str:
    with tempfile.TemporaryDirectory() as td:
        src_path = os.path.join(td, "prog.nth")
        with open(src_path, "w") as f:
            f.write(src)
        c = run_cmd([NTH_BIN, "--dump-ir", "-O2", src_path])
        assert c.returncode == 0, f"--dump-ir failed:\n{c.stdout}\n{c.stderr}"
        return c.stdout


def test_packed_struct_layout_and_overlay():
    print("[TEST 1] #[packed] struct layout, offsetof(), Struct.size(), and Struct.at(addr)...")
    src = """
#[packed]
struct IdtEntry:
    off_low: u16
    selector: u16
    ist: u8
    type_attr: u8
    off_mid: u16
    off_high: u32
    zero: u32

#[packed]
struct MixedBytes:
    tag: u8
    port: u16
    ctrl: u32
    base: u64
    tail: u8

print(sizeof(IdtEntry))
print(IdtEntry.size())
print(offsetof(IdtEntry, off_low))
print(offsetof(IdtEntry, selector))
print(offsetof(IdtEntry, ist))
print(offsetof(IdtEntry, type_attr))
print(offsetof(IdtEntry, off_mid))
print(offsetof(IdtEntry, off_high))
print(offsetof(IdtEntry, zero))

print(MixedBytes.size())
print(offsetof(MixedBytes, tag))
print(offsetof(MixedBytes, port))
print(offsetof(MixedBytes, ctrl))
print(offsetof(MixedBytes, base))
print(offsetof(MixedBytes, tail))

buf = raw.alloc(64)
m = MixedBytes.at(buf)
m.tag = 0x5A
m.port = 0x3F8
m.ctrl = 0xCAFEBABE
m.base = 0x1122334455667788
m.tail = 0xE7

m2 = MixedBytes.from_addr(buf)
print(m2.tag)
print(m2.port)
print(m2.ctrl)
print(m2.base)
print(m2.tail)
print(peek8(buf + 15))
"""
    out = compile_and_run(src)
    expected = [
        "16", "16",
        "0", "2", "4", "5", "6", "8", "12",
        "16", "0", "1", "3", "7", "15",
        str(0x5A), str(0x3F8), str(0xCAFEBABE), str(0x1122334455667788), str(0xE7),
        str(0xE7),
    ]
    assert out.splitlines() == expected, f"Expected:\n{expected}\nGot:\n{out.splitlines()}"
    print("  PASS (IdtEntry=16B, MixedBytes=16B, unaligned u8/u16/u32/u64 + Struct.at verified)")


def test_mmio_module_and_volatile_ir():
    print("[TEST 2] mmio module (read/write 8/16/32/64 + barriers) & non-eliminable IR...")
    src = """
buf = raw.alloc(64)
mmio.write8(buf, 0xAB)
mmio.write16(buf + 2, 0x1234)
mmio.write32(buf + 8, 0x89ABCDEF)
mmio.write64(buf + 16, 0x0FEDCBA987654321)
mmio.wmb()
mmio.rmb()
mmio.mb()
mmio.barrier()

a = mmio.read8(buf)
b = mmio.read16(buf + 2)
c = mmio.read32(buf + 8)
d = mmio.read64(buf + 16)
print(a)
print(b)
print(c)
print(d)
"""
    ir = dump_ir(src)
    for kw in ("vol_store8", "vol_store16", "vol_store32", "vol_store64",
               "vol_load8", "vol_load16", "vol_load32", "vol_load64",
               "mem_barrier"):
        assert kw in ir, f"Expected {kw} preserved in IR after optimization:\n{ir}"

    out = compile_and_run(src)
    expected = [str(0xAB), str(0x1234), str(0x89ABCDEF), str(0x0FEDCBA987654321)]
    assert out.splitlines() == expected, f"Unexpected MMIO output: {out.splitlines()}"
    print("  PASS (8/16/32/64 MMIO + barriers preserved in IR & exact values read back)")


def test_inline_asm_constraints_and_regalloc_vars():
    print("[TEST 3] Inline ASM out/in/clobber constraints & reg-allocated NTH vars...")
    src = """
fn asm_compute(x: int, y: int) -> int:
    res = 0
    keep = x * 10 + 3
    i = 0
    while i < 5:
        asm("add rax, rdx", "imul rax, 2" : out(rax, res) : in(rax, x), in(rdx, y + i) : clobber(r12, r13, "memory"))
        i = i + 1
    return res + keep

fn asm_multi_out_and_local_ref(n: int) -> int:
    acc = n + 7
    lo = 0
    hi = 0
    asm("rdtsc" : out(rax, lo), out(rdx, hi))
    # Verify acc (possibly register-allocated in r12..r15) works inside asm directly:
    asm("add rax, acc")
    # Also check inline expression form:
    v = asm("mov rax, rbx", "add rax, 9" : out(rax) : in(rbx, 33) : clobber(rbx))
    if lo == 0 && hi == 0:
        return -1
    return v + acc

print(asm_compute(4, 10))
print(asm_multi_out_and_local_ref(100))
"""
    out = compile_and_run(src)
    # Last iteration i=4: (4 + (10+4)) * 2 = 36; keep = 43 -> 79
    # asm_multi_out_and_local_ref(100): v = 42, acc = 107 -> 149
    assert out.splitlines() == ["79", "149"], f"Unexpected asm result: {out.splitlines()}"
    print("  PASS (in/out/clobber + multi-out rdtsc + regalloc local ref verified)")


def test_ring0_asm_encodings():
    print("[TEST 4] Ring-0 kernel inline asm encodings (CR/MSR/GDT/IDT/INVLPG/PORT IO)...")
    src = """#[no_std]
fn ring0_probe(tbl_ptr: int, vaddr: int) -> int:
    cr3_val = 0
    asm("mov rax, cr3" : out(rax, cr3_val))
    asm("mov cr3, rax" : : in(rax, cr3_val))
    asm("mov rax, rdi", "lgdt [rax]", "lidt [rax]" : : in(rdi, tbl_ptr))
    asm("mov rax, rdi", "invlpg [rax]" : : in(rdi, vaddr))
    asm("rdmsr" : : in(rcx, 0xC0000080))
    asm("wrmsr" : : in(rcx, 0xC0000080), in(rax, 0x501), in(rdx, 0))
    port_val = 0
    asm("in al, dx" : out(rax, port_val) : in(rdx, 0x3F8))
    asm("out dx, al" : : in(rdx, 0x3F8), in(rax, 0x4B))
    return cr3_val + port_val

fn kernel_main():
    val x = ring0_probe(0x1000B8, 0x200000)
    print(x)
"""
    with tempfile.TemporaryDirectory() as td:
        src_path = os.path.join(td, "r0.nth")
        bin_path = os.path.join(td, "r0.bin")
        with open(src_path, "w") as f:
            f.write(src)
        c = run_cmd([NTH_BIN, "-target", "kernel", "--emit-bin", "-O2", src_path, "-o", bin_path])
        assert c.returncode == 0, f"Kernel compile failed:\n{c.stdout}\n{c.stderr}"
        od = run_cmd([
            "objdump", "-D", "-M", "intel",
            "-b", "binary", "-m", "i386:x86-64",
            "--adjust-vma=0x100100", bin_path,
        ])
        assert od.returncode == 0, f"objdump failed: {od.stderr}"
        dis = od.stdout.lower()
        assert not re.search(r"\bsyscall\b", dis), f"Unexpected syscall in kernel binary:\n{dis}"
        for pat in (
            r"\bmov\s+\w+,cr3\b",
            r"\bmov\s+cr3,\w+\b",
            r"\blgdt\b",
            r"\blidt\b",
            r"\binvlpg\b",
            r"\brdmsr\b",
            r"\bwrmsr\b",
            r"\bin\s+al,dx\b",
            r"\bout\s+dx,al\b",
        ):
            assert re.search(pat, dis), f"Missing '{pat}' in objdump disassembly:\n{dis}"
    print("  PASS (CR3, LGDT, LIDT, INVLPG, RDMSR, WRMSR, IN/OUT encoded cleanly, 0 syscalls)")


if __name__ == "__main__":
    test_packed_struct_layout_and_overlay()
    test_mmio_module_and_volatile_ir()
    test_inline_asm_constraints_and_regalloc_vars()
    test_ring0_asm_encodings()
    print("\nALL PACKED / MMIO / INLINE ASM TESTS PASSED")
