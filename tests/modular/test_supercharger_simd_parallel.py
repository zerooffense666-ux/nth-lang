#!/usr/bin/env python3
"""Dual-Compiler Test Suite for the NTH Compute Supercharger Pack:
  - CPUID probes: simd.available(), simd.fma_available(), simd.avx512_available(),
                  simd.vnni_available(), simd.cores()
  - Hardware FMA3: simd.f32x8_fma, simd.f32x16_fma, simd.f32_dot_fma
  - AI Quantized SIMD: simd.i8x32_add/sub/dot, simd.i8x64_add/dot, simd.i32x8_add/mul
  - AVX-512 Runtime Dispatch (seamless AVX2 fallback on AVX2-only CPUs):
      simd.f32x16_add, simd.f32x16_mul, simd.f32x16_fma, simd.i64x8_add, simd.i8x64_add
  - Multi-core `parallel for` & `parallel(N) for` + determinism guard
  - Real-world combo: 8 OS threads running FMA3 + i8x32_dot concurrently + lib/simd.nth
"""
import struct
import subprocess
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
COMPILERS = [REPO_ROOT / "nth", REPO_ROOT / "nth-modular"]


def f32_bits(x: float) -> int:
    return struct.unpack("<I", struct.pack("<f", x))[0]


def bits_to_f32(b: int) -> float:
    return struct.unpack("<f", struct.pack("<I", b & 0xFFFFFFFF))[0]


def compile_and_run(compiler: Path, code: str, run_bin: bool = True):
    with tempfile.TemporaryDirectory() as td:
        src = Path(td) / "test.nth"
        out = Path(td) / "test.bin"
        src.write_text(code)
        comp = subprocess.run(
            [str(compiler), str(src), "-o", str(out)],
            capture_output=True, text=True, cwd=str(REPO_ROOT)
        )
        if comp.returncode != 0 or not run_bin:
            return comp.returncode, comp.stdout + comp.stderr, None, ""
        run = subprocess.run(
            [str(out)], capture_output=True, text=True, cwd=str(REPO_ROOT), timeout=15
        )
        return comp.returncode, comp.stdout + comp.stderr, run.returncode, run.stdout + run.stderr


def run_suite_for(compiler: Path):
    assert compiler.exists(), f"Missing {compiler}"
    passed = []

    # 1. CPUID probes & core count
    c_rc, c_out, r_rc, r_out = compile_and_run(compiler, '''
print(simd.available())
print(simd.fma_available())
print(simd.avx512_available())
print(simd.vnni_available())
print(simd.cores())
''')
    assert c_rc == 0 and r_rc == 0, (compiler.name, c_rc, c_out, r_rc, r_out)
    vals = [int(x.strip()) for x in r_out.strip().splitlines() if x.strip()]
    assert len(vals) == 5, (compiler.name, vals)
    import os
    assert vals[0] == 1 and vals[1] == 1 and 1 <= vals[4] <= (os.cpu_count() or 256), (compiler.name, vals)
    assert vals[2] in (0, 1) and vals[3] in (0, 1), (compiler.name, vals)
    passed.append("s01_cpuid_probes_and_cores")

    # 2. FMA3: f32x8_fma, f32x16_add/mul/fma, i64x8_add
    c_rc, c_out, r_rc, r_out = compile_and_run(compiler, f'''
a = raw.alloc(64)
b = raw.alloc(64)
c = raw.alloc(64)
d8 = raw.alloc(32)
d16 = raw.alloc(64)
i = 0
while i < 16:
    poke32(a + i * 4, {f32_bits(2.0)})
    poke32(b + i * 4, {f32_bits(3.0)})
    poke32(c + i * 4, {f32_bits(1.5)})
    i = i + 1
simd.f32x8_fma(d8, a, b, c)
simd.f32x16_fma(d16, a, b, c)
print(peek32(d8 + 0) & 0xFFFFFFFF)
print(peek32(d8 + 28) & 0xFFFFFFFF)
print(peek32(d16 + 0) & 0xFFFFFFFF)
print(peek32(d16 + 60) & 0xFFFFFFFF)
simd.f32x16_add(d16, a, b)
print(peek32(d16 + 60) & 0xFFFFFFFF)
simd.f32x16_mul(d16, a, b)
print(peek32(d16 + 60) & 0xFFFFFFFF)
ia = raw.alloc(64)
ib = raw.alloc(64)
idst = raw.alloc(64)
k = 0
while k < 8:
    poke64(ia + k * 8, 100 + k)
    poke64(ib + k * 8, 200 + k)
    k = k + 1
simd.i64x8_add(idst, ia, ib)
print(peek64(idst + 0))
print(peek64(idst + 56))
''')
    assert c_rc == 0 and r_rc == 0, (compiler.name, c_rc, c_out, r_rc, r_out)
    nums = [int(x.strip()) for x in r_out.strip().splitlines() if x.strip()]
    assert abs(bits_to_f32(nums[0]) - 7.5) < 1e-5, (compiler.name, nums)
    assert abs(bits_to_f32(nums[1]) - 7.5) < 1e-5, (compiler.name, nums)
    assert abs(bits_to_f32(nums[2]) - 7.5) < 1e-5, (compiler.name, nums)
    assert abs(bits_to_f32(nums[3]) - 7.5) < 1e-5, (compiler.name, nums)
    assert abs(bits_to_f32(nums[4]) - 5.0) < 1e-5, (compiler.name, nums)
    assert abs(bits_to_f32(nums[5]) - 6.0) < 1e-5, (compiler.name, nums)
    assert nums[6] == 300 and nums[7] == 314, (compiler.name, nums)
    passed.append("s02_f32x8_and_f32x16_fma")

    # 3. AI Quantized SIMD: i8x32_add/sub/dot & i8x64_add/dot (including negative signed i8)
    c_rc, c_out, r_rc, r_out = compile_and_run(compiler, '''
a = raw.alloc(64)
b = raw.alloc(64)
d = raw.alloc(64)
i = 0
while i < 64:
    poke8(a + i, i % 7)
    if (i % 2) == 0:
        poke8(b + i, 2)
    else:
        poke8(b + i, 255)
    i = i + 1
simd.i8x32_add(d, a, b)
print(peek(d + 0) & 255)
print(peek(d + 1) & 255)
simd.i8x32_sub(d, a, b)
print(peek(d + 0) & 255)
print(simd.i8x32_dot(a, b))
simd.i8x64_add(d, a, b)
print(peek(d + 62) & 255)
print(simd.i8x64_dot(a, b))
''')
    assert c_rc == 0 and r_rc == 0, (compiler.name, c_rc, c_out, r_rc, r_out)
    a_vals = [i % 7 for i in range(64)]
    b_vals = [2 if (i % 2) == 0 else -1 for i in range(64)]
    exp_dot32 = sum(a_vals[i] * b_vals[i] for i in range(32))
    exp_dot64 = sum(a_vals[i] * b_vals[i] for i in range(64))
    nums = [int(x.strip()) for x in r_out.strip().splitlines() if x.strip()]
    assert nums == [2, 0, 254, exp_dot32, (62 % 7) + 2, exp_dot64], (compiler.name, nums, exp_dot32, exp_dot64)
    passed.append("s03_i8x32_and_i8x64_ai_simd")

    # 4. i32x8 add/mul + vectorized f32_dot_fma with tail (n = 1027)
    c_rc, c_out, r_rc, r_out = compile_and_run(compiler, f'''
ia = raw.alloc(32)
ib = raw.alloc(32)
idst = raw.alloc(32)
i = 0
while i < 8:
    poke32(ia + i * 4, i + 1)
    poke32(ib + i * 4, 10)
    i = i + 1
simd.i32x8_add(idst, ia, ib)
print(peek32(idst + 0) & 0xFFFFFFFF)
print(peek32(idst + 28) & 0xFFFFFFFF)
simd.i32x8_mul(idst, ia, ib)
print(peek32(idst + 0) & 0xFFFFFFFF)
print(peek32(idst + 28) & 0xFFFFFFFF)
fa = raw.alloc(1027 * 4)
fb = raw.alloc(1027 * 4)
j = 0
while j < 1027:
    poke32(fa + j * 4, {f32_bits(1.5)})
    poke32(fb + j * 4, {f32_bits(2.0)})
    j = j + 1
print(simd.f32_dot_fma(fa, fb, 1027))
''')
    assert c_rc == 0 and r_rc == 0, (compiler.name, c_rc, c_out, r_rc, r_out)
    lines = [x.strip() for x in r_out.strip().splitlines() if x.strip()]
    assert [int(x) for x in lines[:4]] == [11, 18, 10, 80], (compiler.name, lines)
    assert abs(float(lines[4]) - 3081.0) < 0.01, (compiler.name, lines)
    passed.append("s04_i32x8_and_f32_dot_fma")

    # 5. Multi-core parallel for with captured outer buffer & atomic counter
    c_rc, c_out, r_rc, r_out = compile_and_run(compiler, '''
fn run_par(): int:
    n = 10000
    buf = raw.alloc(n * 8)
    scale = 3
    parallel for i in range(0, n):
        poke64(buf + i * 8, i * scale + 1)
    s = 0
    k = 0
    while k < n:
        s = s + peek64(buf + k * 8)
        k = k + 1
    print(s)
    give 0
run_par()
''')
    assert c_rc == 0 and r_rc == 0, (compiler.name, c_rc, c_out, r_rc, r_out)
    exp_sum = sum(i * 3 + 1 for i in range(10000))
    assert int(r_out.strip()) == exp_sum, (compiler.name, r_out, exp_sum)
    passed.append("s05_parallel_for_multicore_captured")

    # 6. Combo: parallel(8) for running FMA3 + i8x32_dot concurrently + lib/simd.nth + deterministic fn check
    c_rc, c_out, r_rc, r_out = compile_and_run(compiler, f'''
import "lib/simd.nth"
fn combo(): int:
    nb = 256
    res_buf = raw.alloc(nb * 8)
    vds = raw.alloc(nb * 32)
    a = raw.alloc(32)
    b = raw.alloc(32)
    j = 0
    while j < 32:
        poke8(a + j, 2)
        poke8(b + j, 3)
        j = j + 1
    va = raw.alloc(32)
    vb = raw.alloc(32)
    vc = raw.alloc(32)
    m = 0
    while m < 8:
        poke32(va + m * 4, {f32_bits(2.0)})
        poke32(vb + m * 4, {f32_bits(4.0)})
        poke32(vc + m * 4, {f32_bits(1.0)})
        m = m + 1
    parallel(8) for bi in range(0, nb):
        vec8f_fma(vds + bi * 32, va, vb, vc)
        d = vec32i8_dot(a, b)
        poke64(res_buf + bi * 8, d + bi)
    tot = 0
    k = 0
    while k < nb:
        tot = tot + peek64(res_buf + k * 8)
        k = k + 1
    print(simd_is_fma_available())
    print(simd_cores() >= 1)
    print(tot)
    print(peek32(vds + 0) & 0xFFFFFFFF)
    print(peek32(vds + (nb - 1) * 32 + 28) & 0xFFFFFFFF)
    give 0
combo()
''')
    assert c_rc == 0 and r_rc == 0, (compiler.name, c_rc, c_out, r_rc, r_out)
    lines = [int(x.strip()) for x in r_out.strip().splitlines() if x.strip()]
    exp_tot = sum(32 * 6 + bi for bi in range(256))
    assert lines[:3] == [1, 1, exp_tot], (compiler.name, lines, exp_tot)
    assert abs(bits_to_f32(lines[3]) - 9.0) < 1e-5, (compiler.name, lines)
    assert abs(bits_to_f32(lines[4]) - 9.0) < 1e-5, (compiler.name, lines)
    # Deterministic fn must reject parallel for
    c_bad, bad_out, _, _ = compile_and_run(compiler, '''
deterministic fn illegal_par(): int:
    parallel for i in range(0, 10):
        x = i
    give 0
illegal_par()
''', run_bin=False)
    assert c_bad != 0 and "Determinism Violation" in bad_out, (compiler.name, c_bad, bad_out)
    passed.append("s06_parallel_for_plus_fma_and_i8x32_combo")

    print(f"[NTH Supercharger Suite: {compiler.name}] {len(passed)}/6 passed, 0 failed")
    for p in passed:
        print(f"  PASS {p}")


def main():
    for comp in COMPILERS:
        run_suite_for(comp)
    print("[NTH Supercharger Suite] ALL COMPILERS PASSED (100% parity)")


if __name__ == "__main__":
    main()
