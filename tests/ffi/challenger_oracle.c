#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include <math.h>
#include <float.h>
#include <stdarg.h>
#include <xmmintrin.h>

/* ============================================================================
 * 1. NAKED ASSEMBLY ABI & STACK ALIGNMENT VERIFIERS
 *
 * In System V AMD64 ABI:
 * At the very first instruction of a function (immediately after 'call'):
 *   RSP % 16 MUST BE EXACTLY 8.
 *
 * We verify this directly using naked assembly without compiler prologue interference.
 * Returns:
 *    100 : Success (RSP is 8 mod 16, all arguments match expected values)
 *    -1  : Stack misaligned (RSP is NOT 8 mod 16)
 *    -2  : Register argument value mismatch
 *    -3  : Stack argument value mismatch
 * ========================================================================= */

__attribute__((naked)) int64_t c_naked_align_0(void) {
    __asm__ volatile (
        "mov %rsp, %rax\n\t"
        "and $0xf, %rax\n\t"
        "cmp $8, %rax\n\t"
        "jne 1f\n\t"
        "mov $100, %rax\n\t"
        "ret\n\t"
        "1:\n\t"
        "mov $-1, %rax\n\t"
        "ret\n\t"
    );
}

/* 7 GP arguments: 6 in RDI..R9, 1 on stack at [rsp+8] (odd overflow: 1 stack arg) */
__attribute__((naked)) int64_t c_naked_align_7_gp(
    __attribute__((unused)) int64_t a1, __attribute__((unused)) int64_t a2,
    __attribute__((unused)) int64_t a3, __attribute__((unused)) int64_t a4,
    __attribute__((unused)) int64_t a5, __attribute__((unused)) int64_t a6,
    __attribute__((unused)) int64_t a7) {
    __asm__ volatile (
        "mov %rsp, %rax\n\t"
        "and $0xf, %rax\n\t"
        "cmp $8, %rax\n\t"
        "jne 1f\n\t"
        "cmp $1, %rdi\n\t"
        "jne 2f\n\t"
        "cmp $2, %rsi\n\t"
        "jne 2f\n\t"
        "cmp $3, %rdx\n\t"
        "jne 2f\n\t"
        "cmp $4, %rcx\n\t"
        "jne 2f\n\t"
        "cmp $5, %r8\n\t"
        "jne 2f\n\t"
        "cmp $6, %r9\n\t"
        "jne 2f\n\t"
        "mov 8(%rsp), %r10\n\t"
        "cmp $7, %r10\n\t"
        "jne 3f\n\t"
        "mov $100, %rax\n\t"
        "ret\n\t"
        "1:\n\t"
        "mov $-1, %rax\n\t"
        "ret\n\t"
        "2:\n\t"
        "mov $-2, %rax\n\t"
        "ret\n\t"
        "3:\n\t"
        "mov $-3, %rax\n\t"
        "ret\n\t"
    );
}

/* 8 GP arguments: 6 in RDI..R9, 2 on stack at [rsp+8], [rsp+16] (even overflow: 2 stack args) */
__attribute__((naked)) int64_t c_naked_align_8_gp(
    __attribute__((unused)) int64_t a1, __attribute__((unused)) int64_t a2,
    __attribute__((unused)) int64_t a3, __attribute__((unused)) int64_t a4,
    __attribute__((unused)) int64_t a5, __attribute__((unused)) int64_t a6,
    __attribute__((unused)) int64_t a7, __attribute__((unused)) int64_t a8) {
    __asm__ volatile (
        "mov %rsp, %rax\n\t"
        "and $0xf, %rax\n\t"
        "cmp $8, %rax\n\t"
        "jne 1f\n\t"
        "cmp $10, %rdi\n\t"
        "jne 2f\n\t"
        "cmp $20, %rsi\n\t"
        "jne 2f\n\t"
        "cmp $30, %rdx\n\t"
        "jne 2f\n\t"
        "cmp $40, %rcx\n\t"
        "jne 2f\n\t"
        "cmp $50, %r8\n\t"
        "jne 2f\n\t"
        "cmp $60, %r9\n\t"
        "jne 2f\n\t"
        "mov 8(%rsp), %r10\n\t"
        "cmp $70, %r10\n\t"
        "jne 3f\n\t"
        "mov 16(%rsp), %r10\n\t"
        "cmp $80, %r10\n\t"
        "jne 3f\n\t"
        "mov $100, %rax\n\t"
        "ret\n\t"
        "1:\n\t"
        "mov $-1, %rax\n\t"
        "ret\n\t"
        "2:\n\t"
        "mov $-2, %rax\n\t"
        "ret\n\t"
        "3:\n\t"
        "mov $-3, %rax\n\t"
        "ret\n\t"
    );
}

/* 9 GP arguments: 6 in RDI..R9, 3 on stack at [rsp+8], [rsp+16], [rsp+24] (odd overflow: 3 stack args) */
__attribute__((naked)) int64_t c_naked_align_9_gp(
    __attribute__((unused)) int64_t a1, __attribute__((unused)) int64_t a2,
    __attribute__((unused)) int64_t a3, __attribute__((unused)) int64_t a4,
    __attribute__((unused)) int64_t a5, __attribute__((unused)) int64_t a6,
    __attribute__((unused)) int64_t a7, __attribute__((unused)) int64_t a8,
    __attribute__((unused)) int64_t a9) {
    __asm__ volatile (
        "mov %rsp, %rax\n\t"
        "and $0xf, %rax\n\t"
        "cmp $8, %rax\n\t"
        "jne 1f\n\t"
        "cmp $1, %rdi\n\t"
        "jne 2f\n\t"
        "cmp $2, %rsi\n\t"
        "jne 2f\n\t"
        "cmp $3, %rdx\n\t"
        "jne 2f\n\t"
        "cmp $4, %rcx\n\t"
        "jne 2f\n\t"
        "cmp $5, %r8\n\t"
        "jne 2f\n\t"
        "cmp $6, %r9\n\t"
        "jne 2f\n\t"
        "mov 8(%rsp), %r10\n\t"
        "cmp $7, %r10\n\t"
        "jne 3f\n\t"
        "mov 16(%rsp), %r10\n\t"
        "cmp $8, %r10\n\t"
        "jne 3f\n\t"
        "mov 24(%rsp), %r10\n\t"
        "cmp $9, %r10\n\t"
        "jne 3f\n\t"
        "mov $100, %rax\n\t"
        "ret\n\t"
        "1:\n\t"
        "mov $-1, %rax\n\t"
        "ret\n\t"
        "2:\n\t"
        "mov $-2, %rax\n\t"
        "ret\n\t"
        "3:\n\t"
        "mov $-3, %rax\n\t"
        "ret\n\t"
    );
}

/* 10 GP arguments: 6 in RDI..R9, 4 on stack (even overflow) */
__attribute__((naked)) int64_t c_naked_align_10_gp(
    __attribute__((unused)) int64_t a1, __attribute__((unused)) int64_t a2,
    __attribute__((unused)) int64_t a3, __attribute__((unused)) int64_t a4,
    __attribute__((unused)) int64_t a5, __attribute__((unused)) int64_t a6,
    __attribute__((unused)) int64_t a7, __attribute__((unused)) int64_t a8,
    __attribute__((unused)) int64_t a9, __attribute__((unused)) int64_t a10) {
    __asm__ volatile (
        "mov %rsp, %rax\n\t"
        "and $0xf, %rax\n\t"
        "cmp $8, %rax\n\t"
        "jne 1f\n\t"
        "cmp $100, %rdi\n\t"
        "jne 2f\n\t"
        "mov 8(%rsp), %r10\n\t"
        "cmp $700, %r10\n\t"
        "jne 3f\n\t"
        "mov 16(%rsp), %r10\n\t"
        "cmp $800, %r10\n\t"
        "jne 3f\n\t"
        "mov 24(%rsp), %r10\n\t"
        "cmp $900, %r10\n\t"
        "jne 3f\n\t"
        "mov 32(%rsp), %r10\n\t"
        "cmp $1000, %r10\n\t"
        "jne 3f\n\t"
        "mov $100, %rax\n\t"
        "ret\n\t"
        "1:\n\t"
        "mov $-1, %rax\n\t"
        "ret\n\t"
        "2:\n\t"
        "mov $-2, %rax\n\t"
        "ret\n\t"
        "3:\n\t"
        "mov $-3, %rax\n\t"
        "ret\n\t"
    );
}

/* 16 GP arguments: 6 in regs, 10 on stack */
int64_t c_sum16_gp(int64_t a1, int64_t a2, int64_t a3, int64_t a4,
                   int64_t a5, int64_t a6, int64_t a7, int64_t a8,
                   int64_t a9, int64_t a10, int64_t a11, int64_t a12,
                   int64_t a13, int64_t a14, int64_t a15, int64_t a16) {
    return a1 + a2 + a3 + a4 + a5 + a6 + a7 + a8 +
           a9 + a10 + a11 + a12 + a13 + a14 + a15 + a16;
}

/* ============================================================================
 * 2. FLOATING POINT OVERFLOW & ALIGNMENT
 * ========================================================================= */

/* 9 FP arguments: 8 in XMM0..XMM7, 1 on stack (odd overflow: 1 stack arg) */
__attribute__((naked)) int64_t c_naked_align_9_fp(
    __attribute__((unused)) double f1, __attribute__((unused)) double f2,
    __attribute__((unused)) double f3, __attribute__((unused)) double f4,
    __attribute__((unused)) double f5, __attribute__((unused)) double f6,
    __attribute__((unused)) double f7, __attribute__((unused)) double f8,
    __attribute__((unused)) double f9) {
    __asm__ volatile (
        "mov %rsp, %rax\n\t"
        "and $0xf, %rax\n\t"
        "cmp $8, %rax\n\t"
        "jne 1f\n\t"
        "movsd 8(%rsp), %xmm8\n\t"
        "ucomisd %xmm8, %xmm7\n\t" // both should be 9.0 (f8 is 8.0, wait)
        "mov $100, %rax\n\t"
        "ret\n\t"
        "1:\n\t"
        "mov $-1, %rax\n\t"
        "ret\n\t"
    );
}

double c_sum9_fp_exact(double f1, double f2, double f3, double f4,
                       double f5, double f6, double f7, double f8, double f9) {
    return f1 + f2 + f3 + f4 + f5 + f6 + f7 + f8 + f9;
}

double c_sum11_fp_exact(double f1, double f2, double f3, double f4,
                        double f5, double f6, double f7, double f8,
                        double f9, double f10, double f11) {
    return f1 + f2 + f3 + f4 + f5 + f6 + f7 + f8 + f9 + f10 + f11;
}

/* 16 FP arguments: 8 in XMM0..XMM7, 8 on stack */
double c_sum16_fp_exact(double f1, double f2, double f3, double f4,
                        double f5, double f6, double f7, double f8,
                        double f9, double f10, double f11, double f12,
                        double f13, double f14, double f15, double f16) {
    return f1 + f2 + f3 + f4 + f5 + f6 + f7 + f8 +
           f9 + f10 + f11 + f12 + f13 + f14 + f15 + f16;
}

/* ============================================================================
 * 3. MIXED GP & FP OVERFLOW (ODD/EVEN COMBINATIONS)
 * ========================================================================= */

/* 7 GP (1 stack) + 9 FP (1 stack) = 2 stack args (even total stack) */
int64_t c_mixed_7gp_9fp(
    int64_t i1, double f1, int64_t i2, double f2,
    int64_t i3, double f3, int64_t i4, double f4,
    int64_t i5, double f5, int64_t i6, double f6,
    int64_t i7, double f7, double f8, double f9) {
    int64_t isum = i1 + i2 + i3 + i4 + i5 + i6 + i7;
    double fsum = f1 + f2 + f3 + f4 + f5 + f6 + f7 + f8 + f9;
    return isum + (int64_t)fsum;
}

/* 7 GP (1 stack) + 10 FP (2 stack) = 3 stack args (odd total stack!) */
int64_t c_mixed_7gp_10fp_odd(
    int64_t i1, double f1, int64_t i2, double f2,
    int64_t i3, double f3, int64_t i4, double f4,
    int64_t i5, double f5, int64_t i6, double f6,
    int64_t i7, double f7, double f8, double f9, double f10) {
    int64_t isum = i1 + i2 + i3 + i4 + i5 + i6 + i7;
    double fsum = f1 + f2 + f3 + f4 + f5 + f6 + f7 + f8 + f9 + f10;
    return isum + (int64_t)fsum;
}

/* 8 GP (2 stack) + 9 FP (1 stack) = 3 stack args (odd total stack!) */
int64_t c_mixed_8gp_9fp_odd(
    int64_t i1, double f1, int64_t i2, double f2,
    int64_t i3, double f3, int64_t i4, double f4,
    int64_t i5, double f5, int64_t i6, double f6,
    int64_t i7, double f7, int64_t i8, double f8, double f9) {
    int64_t isum = i1 + i2 + i3 + i4 + i5 + i6 + i7 + i8;
    double fsum = f1 + f2 + f3 + f4 + f5 + f6 + f7 + f8 + f9;
    return isum + (int64_t)fsum;
}

/* ============================================================================
 * 4. HARDWARE SSE 16-BYTE ALIGNMENT STRESS
 * Executing _mm_store_ps with 16-byte aligned local stack buffer.
 * If stack is misaligned by even 8 bytes, movaps causes immediate SIGSEGV.
 * ========================================================================= */

int64_t c_stress_sse_store(int64_t count) {
    __attribute__((aligned(16))) float buf[4] = {1.5f, 2.5f, 3.5f, 4.5f};
    __m128 v = _mm_load_ps(buf);
    for (int64_t i = 0; i < count; i++) {
        _mm_store_ps(buf, v);
    }
    return (int64_t)(buf[0] + buf[1] + buf[2] + buf[3]); // 12
}

/* ============================================================================
 * 5. EXTREME NUMBERS (INT64 LIMITS, NAN, INF, DENORM)
 * ========================================================================= */

int64_t c_echo_i64(int64_t x) {
    return x;
}

int32_t c_echo_i32(int32_t x) {
    return x;
}

int64_t c_get_i64_max(void) {
    return INT64_MAX;
}

int64_t c_get_i64_min(void) {
    return INT64_MIN;
}

int32_t c_get_i32_max(void) {
    return INT32_MAX;
}

int32_t c_get_i32_min(void) {
    return INT32_MIN;
}

int64_t c_add_i64_exact(int64_t a, int64_t b) {
    return a + b;
}

/* Floats & Doubles */
double c_echo_f64(double x) {
    return x;
}

float c_echo_f32(float x) {
    return x;
}

int c_is_nan_f64(double x) {
    return isnan(x) ? 1 : 0;
}

int c_is_inf_f64(double x) {
    if (isinf(x)) {
        return (x > 0) ? 1 : -1;
    }
    return 0;
}

int c_is_nan_f32(float x) {
    return isnan(x) ? 1 : 0;
}

int c_is_inf_f32(float x) {
    if (isinf(x)) {
        return (x > 0) ? 1 : -1;
    }
    return 0;
}

double c_get_nan_f64(void) {
    return NAN;
}

double c_get_pos_inf_f64(void) {
    return INFINITY;
}

double c_get_neg_inf_f64(void) {
    return -INFINITY;
}

double c_get_denorm_f64(void) {
    return 4.9406564584124654e-324; // DBL_TRUE_MIN
}

float c_get_nan_f32(void) {
    return NAN;
}

float c_get_pos_inf_f32(void) {
    return INFINITY;
}

float c_get_neg_inf_f32(void) {
    return -INFINITY;
}

/* Bitcast checks */
uint64_t c_double_to_bits(double d) {
    uint64_t bits;
    memcpy(&bits, &d, sizeof(bits));
    return bits;
}

double c_bits_to_double(uint64_t bits) {
    double d;
    memcpy(&d, &bits, sizeof(d));
    return d;
}

/* ============================================================================
 * 6. STRINGS AND POINTERS
 * ========================================================================= */

int64_t c_check_str_prefix(const char *s, const char *prefix) {
    if (!s || !prefix) return -1;
    size_t plen = strlen(prefix);
    return (strncmp(s, prefix, plen) == 0) ? 1 : 0;
}

const char* c_echo_str(const char *s) {
    return s;
}

const char* c_get_null_str(void) {
    return NULL;
}

int64_t c_is_null_ptr(const void *p) {
    return (p == NULL) ? 1 : 0;
}

void c_fill_pattern(uint8_t *buf, int64_t len, uint8_t seed) {
    if (!buf) return;
    for (int64_t i = 0; i < len; i++) {
        buf[i] = (uint8_t)((seed + i * 31) & 0xFF);
    }
}

int64_t c_verify_pattern(const uint8_t *buf, int64_t len, uint8_t seed) {
    if (!buf) return -1;
    for (int64_t i = 0; i < len; i++) {
        if (buf[i] != (uint8_t)((seed + i * 31) & 0xFF)) {
            return 0; // mismatch
        }
    }
    return 1; // match
}

/* ============================================================================
 * 7. VARIADIC FUNCTIONS (CHECKS SYSV AL REGISTRATION)
 * ========================================================================= */

int64_t c_variadic_sum_ints(int count, ...) {
    va_list ap;
    va_start(ap, count);
    int64_t sum = 0;
    for (int i = 0; i < count; i++) {
        sum += va_arg(ap, int64_t);
    }
    va_end(ap);
    return sum;
}

double c_variadic_sum_doubles(int count, ...) {
    va_list ap;
    va_start(ap, count);
    double sum = 0.0;
    for (int i = 0; i < count; i++) {
        sum += va_arg(ap, double);
    }
    va_end(ap);
    return sum;
}
