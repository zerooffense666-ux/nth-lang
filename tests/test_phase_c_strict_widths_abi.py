#!/usr/bin/env python3
"""Phase C test suite: C1 strict widths & unsigned ops, C2 full SysV x86-64 C ABI."""
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NTH = os.environ.get("NTH_COMPILER", os.path.join(ROOT, "nth"))

failures = 0


def check(name, got, exp):
    global failures
    if got == exp:
        print(f"  PASS {name}")
    else:
        failures += 1
        print(f"  FAIL {name}: got {got!r} expected {exp!r}")


def build(td, src, name, extra=()):
    path = os.path.join(td, name + ".nth")
    out = os.path.join(td, name)
    with open(path, "w") as f:
        f.write(src)
    r = subprocess.run([NTH, *extra, path, "-o", out], capture_output=True, text=True)
    if "error:" in r.stdout + r.stderr:
        print(r.stdout + r.stderr)
        sys.exit(1)
    return out


C1_SRC = """x: u8 = 250
x = x + 10
print(x)
y: i8 = 127
y = y + 1
print(y)
a: u32 = 4000000000
print(a / 3)
print(a % 7)
print(a >> 4)
print(a > 5)
b: i32 = 0 - 5
print(b < 3)
c: u16 = 65535
c += 2
print(c)
d: u64 = 18446744073709551615
print(d > 1)
print(d / 2)
print(u8(300))
print(i8(200))
print(u16(70000))
print(i32(4294967295))
u: u32 = 100
u /= 7
print(u)
fn addu8(p: u8, q: u8) -> u8:
    give p + q
print(addu8(200, 100))
"""
C1_EXP = ["4", "-128", "1333333333", "3", "250000000", "1", "1", "1", "1",
          "9223372036854775807", "44", "-56", "4464", "-1", "14", "44"]

C2_NTH = """@c_abi
fn big(a: int, b: int, c: int, d: int, e: int, f: int, g: int, h: int, x: f64, y: f64, z: f32) -> f64:
    return a + b + c + d + e + f + g * 100 + h * 1000 + x + y + z
@c_abi
fn half(v: f32) -> f32:
    return v / 2.0
@c_abi
fn wrap(a: u8, b: u8) -> u8:
    return a + b
print(big(1,2,3,4,5,6,7,8,0.5,0.25,0.25))
print(half(5.0))
print(wrap(200, 100))
r: f32 = half(9.0)
print(r)
print(wrap(250, 10) + 1)
"""
C2_EXP = ["8722.0000", "2.5000", "44", "4.5000", "5"]

LIB_SRC = """fn mix(a: int, b: int, c: int, d: int, e: int, f: int, g: int, h: int, x: f64, y: f64) -> int:
    return a + b + c + d + e + f + g * 100 + h * 1000
fn fsum(a: f64, b: f64, c: f64, d: f64, e: f64, f: f64, g: f64, h: f64, i: f64, j: f64) -> f64:
    return a + b + c + d + e + f + g + h + i + j
fn f32mul(a: f32, b: f32) -> f32:
    return a * b
fn sub_u8(a: u8, b: u8) -> u8:
    return a - b
fn neg_i16(a: i16) -> i16:
    return 0 - a
fn mixed(n: int, x: f64, m: int, y: f32) -> f64:
    return n * x + m * y
fn ret_u32() -> u32:
    return 4294967295 + 2
"""

C_DRIVER = r"""
#include <stdio.h>
#include <stdint.h>
#include <dlfcn.h>
int main(int argc, char **argv){
  void*h=dlopen(argv[1],RTLD_NOW); if(!h){printf("dlopen fail\n");return 1;}
  long (*mix)(long,long,long,long,long,long,long,long,double,double)=dlsym(h,"mix");
  double (*fsum)(double,double,double,double,double,double,double,double,double,double)=dlsym(h,"fsum");
  float (*f32mul)(float,float)=dlsym(h,"f32mul");
  uint8_t (*sub_u8)(uint8_t,uint8_t)=dlsym(h,"sub_u8");
  int16_t (*neg_i16)(int16_t)=dlsym(h,"neg_i16");
  double (*mixed)(long,double,long,float)=dlsym(h,"mixed");
  uint32_t (*ret_u32)(void)=dlsym(h,"ret_u32");
  if(!mix||!fsum||!f32mul||!sub_u8||!neg_i16||!mixed||!ret_u32){printf("dlsym fail\n");return 1;}
  printf("%ld\n%g\n%g\n%u\n%d\n%g\n%u\n", mix(1,2,3,4,5,6,7,8,1.0,2.0),
         fsum(1,2,3,4,5,6,7,8,9,10), f32mul(2.5f,3.0f), sub_u8(5,10),
         neg_i16(1234), mixed(2,1.5,3,0.5f), ret_u32());
  return 0;
}
"""
LIB_EXP = ["8721", "55", "7.5", "251", "-1234", "4.5", "1"]


def main():
    if not os.path.exists(NTH):
        print("nth binary missing; run `make` first")
        return 1
    with tempfile.TemporaryDirectory() as td:
        print("[C1] strict widths & unsigned ops")
        exe = build(td, C1_SRC, "c1")
        out = subprocess.run([exe], capture_output=True, text=True).stdout.split()
        check("C1 output", out, C1_EXP)

        print("[C2] @c_abi NTH-to-NTH calls (GP/FP/stack args, f32, narrow ret)")
        exe = build(td, C2_NTH, "c2")
        out = subprocess.run([exe], capture_output=True, text=True).stdout.split()
        check("C2 output", out, C2_EXP)

        print("[C2] -shared library called from C via dlopen")
        build(td, LIB_SRC, "lib", extra=("-shared",))
        so = os.path.join(td, "lib")
        drv_c = os.path.join(td, "drv.c")
        drv = os.path.join(td, "drv")
        with open(drv_c, "w") as f:
            f.write(C_DRIVER)
        r = subprocess.run(["gcc", drv_c, "-o", drv, "-ldl"], capture_output=True, text=True)
        if r.returncode != 0:
            print("gcc failed:", r.stderr)
            return 1
        out = subprocess.run([drv, so], capture_output=True, text=True).stdout.split()
        check("C driver output", out, LIB_EXP)

    if failures:
        print(f"\nPHASE C: {failures} FAILED")
        return 1
    print("\nALL PHASE C (C1 + C2) TESTS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
