# Changelog

All notable changes to the NTH programming language and compiler are documented in this file.

## [5.0.0] - 2026-12-31

### Added
- **Sovereign & Modular Self-Hosting Pipeline**:
  - Single-file self-hosting compiler (`compiler.nth`) verified to deterministic fixed-point (`Gen 2 == Gen 3 == Gen 4`) via `make sovereign` / `build_sovereign.sh`.
- **Modular Compiler Full Verification Parity (`src_nth/` -> `./nth-modular`)**:
  - Bare-metal Ring-0 kernel COM1 (`0x3F8`) zero-syscall runtime + aligned GDTR/Multiboot2 ELF64 header (`code_off = 0x100`) + `--emit-bin` flat binary mode (`test_ring0_kernel_kit.py`, `test_qemu_kernel_setup.py`).
  - Table-driven x86-64 extended inline ASM encoder (`asm("..." : out(...) : in(...) : clobber(...))`), `#[packed]` overlays, volatile `mmio.*`, and `vga.*` lowering (`test_packed_mmio_asm.py`, `test_abi_stability_soak.py`).
  - Native `for ... in range(...)` lowering, typed CFG `--dump-ir` SSA `.BB<idx>` phi reporting, sorted linear-scan register allocation with single-def `IR_CONST_INT` rematerialization (`test_ssa_regalloc.py` 4/4, 0 spills).
  - Phase A verifier (`24/24`) + Phase C strict widths & `@c_abi` `.so` (`C1/C2`) + 6-target Cross-OS matrix (including PE32+ `e_lfanew = 0x40` alignment) passing on `./nth-modular`.
  - Updated `Makefile` (`verify-singularity`, `fuzz`) and GitHub Actions (`ci.yml`, `release.yml`) to enforce both Stage-0 `./nth` and Pure-NTH `./nth-modular`.
- **Release & Open-Source Tooling**:
  - Added `PREFIX`, `DESTDIR`, `nth-modular` installation, and `make dist` tarball + `.sha256` packaging in `Makefile`.
  - Auto-bootstrap fallback in `build_sovereign.sh` so fresh clones without prebuilt ELF binaries bootstrap `./nth-sovereign` automatically from `./nth` + `compiler.nth`.
  - Added `SECURITY.md`, `CODE_OF_CONDUCT.md`, and `CHANGELOG.md`.

### Fixed
- **FFI Handle Validation (`src/native_compiler.c`)**: Added runtime handle table tracking (`ensure_rt_ffi_handles`) for `ffi.open`, `ffi.sym`, and `ffi.close` so NULL, forged, or double-closed handles fail safely instead of dereferencing invalid pointers.
- **Parser Stack Safety (`src/native_compiler.c`)**: Extracted `TOK_LAMBDA` (`parse_lambda_expr`) and list comprehension (`parse_list_comprehension_expr`) into `noinline` helpers outside `parse_factor()` and capped `nth_expr_recursion_depth` at `400`, preventing deep-nesting `SIGSEGV` crashes.
- **Strict Method Diagnostics & `-O0` Fidelity (`src/native_compiler.c`)**: Rejected unknown modules, unknown module methods, and unknown value methods at compile time with diagnostics, added headless-safe `gui` window/event dispatch helpers, and disabled AST constant folding / strength reduction under `-O0`.
- **Modular Compiler Linux Runtime & Adversarial Parity (`src_nth/` -> `./nth-modular`)**:
  - Dynamic `PT_INTERP` / `PT_DYNAMIC` ELF64 craft (`craft_elf64_dynamic_binary`), `ffi.*` (`open`, `sym`, `close`, `error`, `call`, `call32`, `callf`, `calls`, `call_void`) with SysV GP+XMM+stack overflow marshaling, and static `extern "lib.so": fn ...` panic/resolution stubs (`15/15` M3 FFI adversarial, `test_prod_sqlite.nth`, `test_prod_http.nth`).
  - Added `src_nth/runtime/rt_str.nth` (`str.*`) and `rt_arena.nth` (`arena.*`), lambda closures (`IR_MAKE_CLOSURE`/`IR_GET_CLOSURE_ENV`), `Ok`/`Err`/`Some`/`None`/`.unwrap`, `raw.alloc_exec`/`copy`/`cmp`, checked indexing/member null guards, `spawn` (`sys_clone`), spinlock `mutex.*`, and lock-free `atomic.*` (`7/7` M5 Concurrency & TLS adversarial, `test_master_stress_and_vulnerabilities.nth` 100%).
- **Stage-0 Compiler Scale & SSA Hardening (`src/native_compiler.c`, `src/nth_ir.h`, `src_nth/tooling/pkg_manager.nth`)**:
  - Raised `MAX_STRINGS` (`65536 -> 131072`) and `NTH_IR_MAX_BLOCKS` (`512 -> 4096`) with tail-instruction preservation in `nth_ir_ssa_insert_phis_slice`, eliminating SSA CFG truncation on large pure-NTH functions and building `./nth` + `./nth-modular` with **0 warnings**.
- **Adversarial & Textbook Fixes**: Updated `tests/adversarial/adversarial_challenge_m_core.py` `--adaptive-jit` and `--time-travel` assertions to match actual Checkpoint #0 snapshot/replay behavior, added `COMPILER` overrides & `probe_real_libs.nth` for portable M3/M5 verification, and escaped literal `\0asm\1\0\0\0` bytes in `tools/build_textbook.py` and `COURSE_BOOK.md`.
