#include <stdio.h>
#include <dlfcn.h>
#include <assert.h>

int main(void) {
    void *h = dlopen("./libnth_math.so", RTLD_NOW | RTLD_LOCAL);
    if (!h) {
        fprintf(stderr, "dlopen failed: %s\n", dlerror());
        return 1;
    }
    long (*fn_add)(long, long) = (long (*)(long, long))dlsym(h, "nth_math_add");
    long (*fn_mul)(long, long) = (long (*)(long, long))dlsym(h, "nth_math_mul");
    long (*fn_fact)(long) = (long (*)(long))dlsym(h, "nth_math_factorial");

    if (!fn_add || !fn_mul || !fn_fact) {
        fprintf(stderr, "dlsym failed: %s\n", dlerror());
        dlclose(h);
        return 1;
    }

    assert(fn_add(10, 32) == 42);
    assert(fn_mul(6, 7) == 42);
    assert(fn_fact(5) == 120);

    dlclose(h);
    printf("[C dlopen Test] Successfully loaded libnth_math.so and executed functions!\n");
    return 0;
}
