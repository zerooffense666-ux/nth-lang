---
trigger: always_on
description: Core invariants and build standards for the NTH native compiler and test suites.
---

# NTH Compiler Engineering & Verification Invariants

1. **Zero External Runtime Dependencies**:
   - Emitted binaries (Linux ELF64, Windows PE32+, macOS Mach-O, ARM64 ELF, Android APK, WASM) must remain fully standalone with no external runtime dependencies (`no libc, no gcc runtime, no llvm runtime`).

2. **Clean Compiler Builds**:
   - Every modification to `src/native_compiler.c` must compile cleanly with `gcc -O2 -Wall -Wextra -Werror` with zero warnings and zero errors.

3. **Multi-Tier E2E Test Suite**:
   - Every feature must be validated against `python3 tests/e2e/run_e2e_tests.py --compiler ./nth` maintaining a 100% pass rate across all 330 tests.

4. **Zero-Tolerance Anti-Facade Mandate**:
   - No hardcoded test strings or synthetic dummy structs. All constructs must be backed by generalized AST parsing and native machine code generation.

5. **Universal CLI Flag Parsing**:
   - CLI flags (`--gc=arc`, `-target`, `-o`, `--dump-ir`, `--run`) must be order-independent and parseable whether they appear before or after positional file arguments.

6. **Unified Dual-Mode Memory Layout**:
   - 40-byte unified object header at user pointer offset `+0x28` bridges both Mark-Sweep GC and deterministic Reference Counting (ARC) with WeakBox tracking.
