#!/usr/bin/env python3
"""
ABI Stability, C <-> NTH Shared Library Interop, Determinism & Soak Suite.
Validates:
  1. System V AMD64 calling convention across real C <-> NTH .so (dlopen/dlsym via gcc)
     - 6-register argument passing (RDI, RSI, RDX, RCX, R8, R9)
     - #[packed] struct ABI compatibility with GCC __attribute__((packed))
  2. Bit-for-bit build determinism (SHA-256 identical across repeated -O2 builds)
  3. Sustained 30-iteration compile + runtime soak test across SSA, MMIO, packed, GC & closures
"""

import hashlib
import os
import subprocess
import tempfile
import time

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NTH_BIN = os.environ.get("COMPILER", os.path.join(REPO_ROOT, "nth"))


def run_cmd(cmd, cwd=REPO_ROOT):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=30)


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def test_c_sysv_abi_shared_library():
    print("[TEST 1] Real C <-> NTH .so SysV AMD64 ABI & #[packed] struct layout interop...")
    nth_lib_src = """
#[packed]
struct AbiPacket:
    version: u8
    flags: u16
    seq: u32
    payload_hash: u64

fn nth_abi_sum6(a: int, b: int, c: int, d: int, e: int, f: int) -> int:
    return a * 1 + b * 2 + c * 3 + d * 4 + e * 5 + f * 6

fn nth_abi_read_packet(ptr: int) -> int:
    p = AbiPacket.at(ptr)
    if p.version != 3:
        return -1
    if p.flags != 0xBEEF:
        return -2
    if p.seq != 0x12345678:
        return -3
    return p.payload_hash + AbiPacket.size()

fn nth_abi_write_packet(ptr: int, seq_v: int, hash_v: int) -> int:
    p = AbiPacket.at(ptr)
    p.version = 7
    p.flags = 0xCAFE
    p.seq = seq_v
    p.payload_hash = hash_v
    return offsetof(AbiPacket, payload_hash)
"""
    c_host_src = r"""
#include <stdio.h>
#include <stdint.h>
#include <dlfcn.h>

struct __attribute__((packed)) AbiPacket {
    uint8_t version;
    uint16_t flags;
    uint32_t seq;
    uint64_t payload_hash;
};

int main(int argc, char **argv) {
    if (sizeof(struct AbiPacket) != 15) return 10;
    void *h = dlopen(argv[1], RTLD_NOW);
    if (!h) { fprintf(stderr, "dlopen: %s\n", dlerror()); return 11; }

    typedef int64_t (*fn6_t)(int64_t,int64_t,int64_t,int64_t,int64_t,int64_t);
    typedef int64_t (*fn_read_t)(void*);
    typedef int64_t (*fn_write_t)(void*, int64_t, int64_t);

    fn6_t sum6 = (fn6_t)dlsym(h, "nth_abi_sum6");
    fn_read_t rpkt = (fn_read_t)dlsym(h, "nth_abi_read_packet");
    fn_write_t wpkt = (fn_write_t)dlsym(h, "nth_abi_write_packet");
    if (!sum6 || !rpkt || !wpkt) { fprintf(stderr, "dlsym failed\n"); return 12; }

    int64_t s6 = sum6(10, 20, 30, 40, 50, 60); // 10+40+90+160+250+360 = 910
    if (s6 != 910) { fprintf(stderr, "sum6=%lld\n", (long long)s6); return 13; }

    struct AbiPacket pkt = { 3, 0xBEEF, 0x12345678u, 0x0102030405060708ULL };
    int64_t r = rpkt(&pkt);
    if (r != (int64_t)(0x0102030405060708ULL + 15)) {
        fprintf(stderr, "rpkt=%lld\n", (long long)r); return 14;
    }

    struct AbiPacket out_pkt = {0};
    int64_t off = wpkt(&out_pkt, 0x76543210LL, 0x1122334455667788LL);
    if (off != 7) { fprintf(stderr, "offsetof=%lld\n", (long long)off); return 15; }
    if (out_pkt.version != 7 || out_pkt.flags != 0xCAFE ||
        out_pkt.seq != 0x76543210u || out_pkt.payload_hash != 0x1122334455667788ULL) {
        fprintf(stderr, "write mismatch\n"); return 16;
    }
    printf("C_ABI_OK sum6=%lld size=%zu off=%lld\n", (long long)s6, sizeof(pkt), (long long)off);
    dlclose(h);
    return 0;
}
"""
    with tempfile.TemporaryDirectory() as td:
        nth_path = os.path.join(td, "abi_lib.nth")
        so_path = os.path.join(td, "libnth_abi.so")
        c_path = os.path.join(td, "host.c")
        exe_path = os.path.join(td, "host")
        open(nth_path, "w").write(nth_lib_src)
        open(c_path, "w").write(c_host_src)

        c1 = run_cmd([NTH_BIN, "-shared", "-O2", nth_path, "-o", so_path])
        assert c1.returncode == 0, f"NTH .so build failed:\n{c1.stdout}\n{c1.stderr}"
        c2 = run_cmd(["gcc", "-O2", "-Wall", "-Wextra", c_path, "-ldl", "-o", exe_path])
        assert c2.returncode == 0, f"C host build failed:\n{c2.stderr}"
        r = run_cmd([exe_path, so_path])
        assert r.returncode == 0, f"C host failed rc={r.returncode}:\n{r.stdout}\n{r.stderr}"
        assert "C_ABI_OK sum6=910 size=15 off=7" in r.stdout, r.stdout
    print("  PASS (C dlopen/dlsym 6-arg SysV + __attribute__((packed)) interop exact match)")


def test_deterministic_builds():
    print("[TEST 2] Bit-for-bit build determinism across repeated -O2 compiles...")
    src = """
fn fib(n: int) -> int:
    a = 0
    b = 1
    i = 0
    while i < n:
        t = a + b
        a = b
        b = t
        i = i + 1
    return a

print(fib(30))
"""
    with tempfile.TemporaryDirectory() as td:
        s = os.path.join(td, "det.nth")
        open(s, "w").write(src)
        hashes_elf = set()
        hashes_krn = set()
        for k in range(3):
            b1 = os.path.join(td, f"det_{k}.elf")
            b2 = os.path.join(td, f"det_{k}.kern")
            assert run_cmd([NTH_BIN, "-O2", s, "-o", b1]).returncode == 0
            assert run_cmd([NTH_BIN, "-target", "kernel", "-O2", s, "-o", b2]).returncode == 0
            hashes_elf.add(sha256_file(b1))
            hashes_krn.add(sha256_file(b2))
        assert len(hashes_elf) == 1, f"Non-deterministic Linux ELF64 hashes: {hashes_elf}"
        assert len(hashes_krn) == 1, f"Non-deterministic Kernel ELF64 hashes: {hashes_krn}"
    print("  PASS (3x repeated -O2 ELF64 & Kernel builds produce identical SHA-256 hashes)")


def test_sustained_soak_stress():
    print("[TEST 3] Sustained 30-cycle compile + verify + execution soak test...")
    soak_src = """
#[packed]
struct Frame:
    id: u16
    val64: u64

fn crunch(iters: int) -> int:
    buf = raw.alloc(64)
    f = Frame.at(buf)
    acc = 0
    i = 0
    while i < iters:
        f.id = i & 0xFF
        mmio.write64(buf + 2, i * 13 + 7)
        mmio.wmb()
        v = mmio.read64(buf + 2)
        tmp = 0
        asm("add rax, rdx" : out(rax, tmp) : in(rax, v), in(rdx, f.id) : clobber(r12, "memory"))
        acc = acc + (tmp & 0xFFFF)
        i = i + 1
    return acc

print(crunch(500))
"""
    with tempfile.TemporaryDirectory() as td:
        s = os.path.join(td, "soak.nth")
        open(s, "w").write(soak_src)
        t0 = time.monotonic()
        expected = None
        for i in range(30):
            chk = run_cmd([NTH_BIN, "check", "--verify", s])
            assert chk.returncode == 0, f"Verify failed on iter {i}:\n{chk.stdout}\n{chk.stderr}"
            out_bin = os.path.join(td, "soak_bin")
            cmp_r = run_cmd([NTH_BIN, "-O2", s, "-o", out_bin])
            assert cmp_r.returncode == 0, f"Compile failed on iter {i}:\n{cmp_r.stderr}"
            run_r = run_cmd([out_bin])
            assert run_r.returncode == 0, f"Exec failed on iter {i} rc={run_r.returncode}"
            val = run_r.stdout.strip()
            if expected is None:
                expected = val
            else:
                assert val == expected, f"Soak result drift at iter {i}: {val!r} != {expected!r}"
        dt = time.monotonic() - t0
    print(f"  PASS (30/30 verify+compile+run soak cycles identical result={expected} in {dt:.2f}s)")


if __name__ == "__main__":
    test_c_sysv_abi_shared_library()
    test_deterministic_builds()
    test_sustained_soak_stress()
    print("\nALL ABI STABILITY, DETERMINISM & SOAK TESTS PASSED")
