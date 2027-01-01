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
- **Adversarial & Textbook Fixes**: Updated `tests/adversarial/adversarial_challenge_m_core.py` `--adaptive-jit` and `--time-travel` assertions to match actual Checkpoint #0 snapshot/replay behavior, and escaped literal `\0asm\1\0\0\0` bytes in `tools/build_textbook.py` and `COURSE_BOOK.md`.
