#!/usr/bin/env python3
"""Side-by-side native performance benchmark: ./nth -O2 vs gcc -O2."""
import os
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NTH = os.path.join(ROOT, "nth")

BENCHMARKS = [
    (
        "fib_38",
        """
fn fib(n: int) -> int:
    if n <= 1:
        give n
    give fib(n - 1) + fib(n - 2)
print(fib(38))
""",
        """
#include <stdio.h>
#include <stdint.h>
__attribute__((noinline))
int64_t fib(int64_t n) {
    if (n <= 1) return n;
    return fib(n - 1) + fib(n - 2);
}
int main(void) {
    printf("%lld\\n", (long long)fib(38));
    return 0;
}
""",
    ),
    (
        "sieve_2m",
        """
fn run_sieve(n: int) -> int:
    is_p = raw.alloc(n)
    i = 0
    while i < n:
        poke8(is_p + i, 1)
        i += 1
    p = 2
    while p * p < n:
        if peek8(is_p + p) != 0:
            m = p * p
            while m < n:
                poke8(is_p + m, 0)
                m += p
        p += 1
    cnt = 0
    i = 2
    while i < n:
        if peek8(is_p + i) != 0:
            cnt += 1
        i += 1
    raw.free(is_p)
    give cnt
print(run_sieve(2000000))
""",
        """
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
__attribute__((noinline))
int64_t run_sieve(int64_t n) {
    uint8_t *is_p = (uint8_t *)malloc((size_t)n);
    for (int64_t i = 0; i < n; i++) is_p[i] = 1;
    for (int64_t p = 2; p * p < n; p++) {
        if (is_p[p]) {
            for (int64_t m = p * p; m < n; m += p) is_p[m] = 0;
        }
    }
    int64_t cnt = 0;
    for (int64_t i = 2; i < n; i++) if (is_p[i]) cnt++;
    free(is_p);
    return cnt;
}
int main(void) {
    printf("%lld\\n", (long long)run_sieve(2000000));
    return 0;
}
""",
    ),
    (
        "matmul_160",
        """
fn run_matmul(n: int) -> int:
    sz = n * n * 8
    a = raw.alloc(sz)
    b = raw.alloc(sz)
    c = raw.alloc(sz)
    for i in range(n):
        for j in range(n):
            poke64(a + (i * n + j) * 8, (i + j) % 7 + 1)
            poke64(b + (i * n + j) * 8, (i * 3 - j) % 5 + 2)
    for i in range(n):
        for j in range(n):
            s = 0
            for k in range(n):
                s += peek64(a + (i * n + k) * 8) * peek64(b + (k * n + j) * 8)
            poke64(c + (i * n + j) * 8, s)
    ans = peek64(c + (n * n - 1) * 8)
    raw.free(a)
    raw.free(b)
    raw.free(c)
    give ans
print(run_matmul(160))
""",
        """
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
__attribute__((noinline))
int64_t run_matmul(int64_t n) {
    size_t sz = (size_t)(n * n) * sizeof(int64_t);
    int64_t *a = (int64_t *)malloc(sz);
    int64_t *b = (int64_t *)malloc(sz);
    int64_t *c = (int64_t *)malloc(sz);
    for (int64_t i = 0; i < n; i++) {
        for (int64_t j = 0; j < n; j++) {
            a[i * n + j] = (i + j) % 7 + 1;
            b[i * n + j] = (i * 3 - j) % 5 + 2;
        }
    }
    for (int64_t i = 0; i < n; i++) {
        for (int64_t j = 0; j < n; j++) {
            int64_t s = 0;
            for (int64_t k = 0; k < n; k++) {
                s += a[i * n + k] * b[k * n + j];
            }
            c[i * n + j] = s;
        }
    }
    int64_t ans = c[n * n - 1];
    free(a); free(b); free(c);
    return ans;
}
int main(void) {
    printf("%lld\\n", (long long)run_matmul(160));
    return 0;
}
""",
    ),
    (
        "loop_red_50m",
        """
fn sum_loop(n: int) -> int:
    acc = 0
    for i in range(n):
        acc += (i * 3) ^ (i >> 2)
    give acc
print(sum_loop(50000000))
""",
        """
#include <stdio.h>
#include <stdint.h>
__attribute__((noinline))
int64_t sum_loop(int64_t n) {
    int64_t acc = 0;
    for (int64_t i = 0; i < n; i++) {
        acc += (i * 3) ^ (i >> 2);
    }
    return acc;
}
int main(void) {
    volatile int64_t n = 50000000;
    printf("%lld\\n", (long long)sum_loop(n));
    return 0;
}
""",
    ),
    (
        "quicksort_200k",
        """
fn qsort_rec(arr: int, lo: int, hi: int) -> int:
    if lo >= hi:
        give 0
    pivot = peek64(arr + ((lo + hi) >> 1) * 8)
    i = lo
    j = hi
    while i <= j:
        while peek64(arr + i * 8) < pivot:
            i += 1
        while peek64(arr + j * 8) > pivot:
            j -= 1
        if i <= j:
            tmp = peek64(arr + i * 8)
            poke64(arr + i * 8, peek64(arr + j * 8))
            poke64(arr + j * 8, tmp)
            i += 1
            j -= 1
    if lo < j:
        qsort_rec(arr, lo, j)
    if i < hi:
        qsort_rec(arr, i, hi)
    give 0

fn run_qsort(n: int) -> int:
    arr = raw.alloc(n * 8)
    seed = 123456789
    for i in range(n):
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        poke64(arr + i * 8, seed)
    qsort_rec(arr, 0, n - 1)
    chk = peek64(arr) + peek64(arr + (n >> 1) * 8) + peek64(arr + (n - 1) * 8)
    raw.free(arr)
    give chk

print(run_qsort(200000))
""",
        """
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
__attribute__((noinline))
void qsort_rec(int64_t *arr, int64_t lo, int64_t hi) {
    if (lo >= hi) return;
    int64_t pivot = arr[(lo + hi) >> 1];
    int64_t i = lo, j = hi;
    while (i <= j) {
        while (arr[i] < pivot) i++;
        while (arr[j] > pivot) j--;
        if (i <= j) {
            int64_t tmp = arr[i];
            arr[i] = arr[j];
            arr[j] = tmp;
            i++;
            j--;
        }
    }
    if (lo < j) qsort_rec(arr, lo, j);
    if (i < hi) qsort_rec(arr, i, hi);
}
__attribute__((noinline))
int64_t run_qsort(int64_t n) {
    int64_t *arr = (int64_t *)malloc((size_t)n * sizeof(int64_t));
    int64_t seed = 123456789;
    for (int64_t i = 0; i < n; i++) {
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF;
        arr[i] = seed;
    }
    qsort_rec(arr, 0, n - 1);
    int64_t chk = arr[0] + arr[n >> 1] + arr[n - 1];
    free(arr);
    return chk;
}
int main(void) {
    printf("%lld\\n", (long long)run_qsort(200000));
    return 0;
}
""",
    ),
]


def bench_binary(bin_path: str, runs: int = 3):
    best = float("inf")
    out = ""
    for _ in range(runs):
        t0 = time.perf_counter()
        res = subprocess.run([bin_path], capture_output=True, text=True, check=True, timeout=30)
        dt = time.perf_counter() - t0
        if dt < best:
            best = dt
        out = res.stdout.strip()
    return best * 1000.0, out


def main():
    print(f"{'Kernel':<16} {'NTH -O2 (ms)':>14} {'GCC -O2 (ms)':>14} {'Ratio (NTH/GCC)':>16} {'Output Match':>14}")
    print("-" * 78)
    with tempfile.TemporaryDirectory() as td:
        for name, nth_src, c_src in BENCHMARKS:
            nth_file = os.path.join(td, f"{name}.nth")
            nth_bin = os.path.join(td, f"{name}_nth")
            c_file = os.path.join(td, f"{name}.c")
            c_bin = os.path.join(td, f"{name}_gcc")
            with open(nth_file, "w") as f:
                f.write(nth_src)
            with open(c_file, "w") as f:
                f.write(c_src)
            subprocess.run([NTH, "-O2", nth_file, "-o", nth_bin], check=True, stdout=subprocess.DEVNULL)
            subprocess.run(["gcc", "-O2", c_file, "-o", c_bin], check=True)
            nth_ms, nth_out = bench_binary(nth_bin)
            gcc_ms, gcc_out = bench_binary(c_bin)
            assert nth_out == gcc_out, f"{name}: output mismatch NTH={nth_out!r} vs GCC={gcc_out!r}"
            ratio = nth_ms / max(gcc_ms, 0.05)
            print(f"{name:<16} {nth_ms:>14.2f} {gcc_ms:>14.2f} {ratio:>15.2f}x {'MATCH':>14}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
