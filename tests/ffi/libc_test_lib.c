#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <math.h>

/* ============================================================================
 * 1. Integer Arithmetic & Sign-Extension
 * ========================================================================= */

int64_t c_add_i64(int64_t a, int64_t b) {
    return a + b;
}

int32_t c_sub_i32(int32_t a, int32_t b) {
    return a - b;
}

int32_t c_negate_i32(int32_t a) {
    return -a;
}

int64_t c_bitwise_ops_i64(int64_t a, int64_t b, int64_t c) {
    return (a ^ b) | c;
}

/* ============================================================================
 * 2. Floating Point Operations & Widening
 * ========================================================================= */

double c_mul_f64(double a, double b) {
    return a * b;
}

float c_mul_f32(float a, float b) {
    return a * b;
}

double c_calc_hypot(double a, double b) {
    return sqrt(a * a + b * b);
}

float c_scale_f32(float a, float factor) {
    return a * factor;
}

/* ============================================================================
 * 3. String Operations
 * ========================================================================= */

int64_t c_strlen(const char *s) {
    if (!s) return -1;
    return (int64_t)strlen(s);
}

const char* c_get_greeting(void) {
    return "Hello from Host C Shared Library!";
}

const char* c_return_null(void) {
    return NULL;
}

const char* c_echo_str(const char *s) {
    return s;
}

/* ============================================================================
 * 4. Pointer & Buffer Manipulation
 * ========================================================================= */

void c_fill_buf(int64_t *ptr, int64_t count, int64_t base) {
    if (!ptr) return;
    for (int64_t i = 0; i < count; i++) {
        ptr[i] = base + i * 10;
    }
}

int64_t c_sum_buf(const int64_t *ptr, int64_t count) {
    if (!ptr) return 0;
    int64_t sum = 0;
    for (int64_t i = 0; i < count; i++) {
        sum += ptr[i];
    }
    return sum;
}

int64_t c_mutate_point(int64_t *pt, int64_t dx, int64_t dy) {
    if (!pt) return -1;
    pt[0] += dx;
    pt[1] += dy;
    return pt[0] + pt[1];
}

/* ============================================================================
 * 5. Overflow Arguments (>6 GP, >8 FP, Mixed Stack Arguments)
 * ========================================================================= */

int64_t c_sum8_ints(int64_t a1, int64_t a2, int64_t a3, int64_t a4,
                    int64_t a5, int64_t a6, int64_t a7, int64_t a8) {
    return a1 + a2 + a3 + a4 + a5 + a6 + a7 + a8;
}

int64_t c_sum10_ints(int64_t a1, int64_t a2, int64_t a3, int64_t a4,
                     int64_t a5, int64_t a6, int64_t a7, int64_t a8,
                     int64_t a9, int64_t a10) {
    return a1 + a2 + a3 + a4 + a5 + a6 + a7 + a8 + a9 + a10;
}

double c_sum9_floats(double f1, double f2, double f3, double f4,
                     double f5, double f6, double f7, double f8, double f9) {
    return f1 + f2 + f3 + f4 + f5 + f6 + f7 + f8 + f9;
}

double c_sum12_floats(double f1, double f2, double f3, double f4,
                      double f5, double f6, double f7, double f8,
                      double f9, double f10, double f11, double f12) {
    return f1 + f2 + f3 + f4 + f5 + f6 + f7 + f8 + f9 + f10 + f11 + f12;
}

double c_mixed_overflow(int64_t i1, double f1, int64_t i2, double f2,
                        int64_t i3, double f3, int64_t i4, double f4,
                        int64_t i5, double f5, int64_t i6, double f6,
                        int64_t i7, double f7, int64_t i8, double f8,
                        int64_t i9, double f9) {
    int64_t sum_i = i1 + i2 + i3 + i4 + i5 + i6 + i7 + i8 + i9;
    double sum_f = f1 + f2 + f3 + f4 + f5 + f6 + f7 + f8 + f9;
    return (double)sum_i + sum_f;
}

/* ============================================================================
 * 6. Dynamic Reflection Test Functions
 * ========================================================================= */

int64_t c_dyn_multiply_add(int64_t a, int64_t b, int64_t c) {
    return a * b + c;
}

double c_dyn_power_sum(double a, double b) {
    return a * a + b * b;
}

static char s_greeting_buf[256];

const char* c_dyn_concat_greeting(const char *name) {
    if (!name) name = "Guest";
    snprintf(s_greeting_buf, sizeof(s_greeting_buf), "Welcome, %s!", name);
    return s_greeting_buf;
}

int32_t c_dyn_clamp32(int32_t val, int32_t min_val, int32_t max_val) {
    if (val < min_val) return min_val;
    if (val > max_val) return max_val;
    return val;
}
