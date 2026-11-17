# Original User Request

## 2026-11-12T12:11:52Z

Implement all remaining missing and partial features in the NTH programming language and native compiler (`nth`), bringing NTH to full language, optimizer, standard library, debugging/IDE tooling, and cross-OS graphical parity with strict zero external runtime dependencies in compiled binaries.

Working directory: /home/zero/Documents/NTH/NTH-binary
Integrity mode: demo

## Constraints

- **Zero External Runtime Dependencies:** Compiled NTH binaries must remain standalone with no external runtime libraries, third-party frameworks, or external helper scripts/tools required for core execution.
- **Backward Compatibility:** Keep NTH's existing Mark-Sweep garbage collector (`gc.*`) as the default mode alongside the new optional Reference Counting / ARC mode, and preserve all existing CLI commands, targets, and language semantics.
- **No Regressions:** Existing targets (`linux`, `windows`, `macos`, `macos-arm64`, `arm64`, `apk`, `wasm`, `all`) and test suites must continue to build cleanly and pass.

## Existing Verification Resources

- `/home/zero/Documents/NTH/NTH-binary/tests/` (existing language and runtime test suites)
- `/home/zero/Documents/NTH/NTH-binary/tests/enterprise_titan_matrix.py` (multi-phase compiler, ABI, fuzz, and bootstrap verification matrix)
- `/home/zero/Documents/NTH/NTH-binary/tests/verify_pe.py` (Windows PE32+ static verification)
- `/home/zero/Documents/NTH/NTH-binary/tests/verify_macho_and_arm64.py` (macOS Mach-O / ARM64 static verification)

## Requirements

### R1. Type System Extensions (Generics & Traits/Interfaces)
Add user-defined generic type parameters for functions and structs, plus trait/interface declarations and implementations with compile-time conformance checking, polymorphism/dispatch, and clear compiler errors on missing or mismatched trait methods or type arguments.

### R2. Generators, Iterators & Async/Await Concurrency
Add iterator support and generator functions using `yield` that pause and resume lazily across loops/iteration, plus native `async` functions and `await` expressions integrated with NTH's non-blocking runtime/concurrency support.

### R3. Optional Reference Counting / ARC GC Mode
Retain existing Mark-Sweep GC (`gc.*`) as the default memory management mode and add an explicit Reference Counting / ARC mode supporting deterministic object retention/release and cycle handling without breaking existing GC programs.

### R4. Optimizer CSE & Compiler Tooling (LSP Server & DWARF Debug Info)
Add Common Subexpression Elimination (CSE) to the multi-pass optimizer so redundant pure computations are eliminated, implement an interactive Language Server Protocol (LSP) stdio mode supporting diagnostics, completion, hover, and go-to-definition, and emit standard DWARF debug information (e.g. via a debug build flag) compatible with `gdb`.

### R5. Standard Library (`stdlib.nth`), HTTP Client/Server & Regex Engine
Create a real modular `stdlib.nth` standard library accessible via imports, provide a full built-in HTTP server and client API (`GET`/`POST`/headers/status codes/body handling) built cleanly atop NTH networking, and provide a built-in regular expression engine supporting matching, searching, captures, and replacement with zero external libraries.

### R6. Cross-OS Window System, PNG/Image Loading & TTF Font Rendering
Add a Cross-OS interactive GUI window and event-loop API (with clean Linux X11 and Windows GUI support plus non-crashing headless verification support), a built-in PNG image loader/decoder that loads images into framebuffers, and a TrueType/OpenType (`.ttf`/`.otf`) font renderer for arbitrary sizes alongside the existing 8x8 bitmap text engine.

### R7. Silicon-Ceiling Physical Engine & Zero-Anxiety Escape Analysis
Implement hardware branchless lowering (`cmov` on x86, `cset`/`csel` on ARM64) to eliminate branch mispredictions, 64-byte cache-line struct alignment (`align(64)`) with L1/L2 hardware prefetch hints, the `hardware.*` direct silicon intrinsics namespace (`hardware.rdtsc()`, `hardware.cpuid()`, `hardware.fence()`, `hardware.pause()`, `hardware.stream_write()`, `hardware.peek_raw()`, `hardware.poke_raw()`), and compile-time escape analysis to automatically allocate non-escaping objects on the stack (zero-cycle reclamation) while routing shared references to deterministic ARC without developer memory anxiety.

## Acceptance Criteria

### Build & Zero-Regressions
- [ ] Rebuilding the NTH compiler from source with `-Wall -Wextra -Werror` succeeds with zero warnings and zero errors.
- [ ] Running the existing test runner across `tests/`, `tests/enterprise_titan_matrix.py`, `tests/verify_pe.py`, and `tests/verify_macho_and_arm64.py` passes completely with zero regressions across Linux and cross-OS target outputs.
- [ ] Compiled feature test binaries on Linux require no external third-party shared libraries (`ldd` / dynamic check shows no non-standard external deps or remains statically standalone).

### Language Features (R1, R2, R3)
- [ ] Automated `.nth` test programs compile, execute, and produce verified output for: generic functions and structs across distinct types, trait/interface definitions with multiple concrete implementations (plus compile-time failure tests for invalid conformance), `yield` iterators/generators (including stateful resumption and early termination), and `async`/`await` tasks completing out-of-order/concurrently without deadlock.
- [ ] Automated tests verify both default Mark-Sweep GC (`tests/test_gc.nth`) and deterministic cleanup/deallocation metrics in the Reference Counting / ARC mode.

### Optimizer, LSP & DWARF (R4)
- [ ] IR inspection (`--dump-ir`) and execution tests confirm CSE eliminates duplicate pure subexpressions while preserving semantics for side-effecting calls and mutations.
- [ ] An automated JSON-RPC test script feeds `initialize`, `textDocument/didOpen`, `completion`, `hover`, `definition`, and `shutdown` requests over stdio to NTH's LSP mode and verifies valid JSON-RPC responses and accurate diagnostic/symbol locations.
- [ ] Running `gdb -batch` on a debug-compiled NTH binary resolves function symbols, sets a source line breakpoint, hits it, prints source line numbers, and outputs a readable stack backtrace (`bt`) and variable/frame state.

### Stdlib, HTTP & Regex (R5)
- [ ] Programs importing modules from `stdlib.nth` compile and pass functional assertions across provided modules.
- [ ] An automated local loopback (`127.0.0.1`) integration test runs an NTH HTTP server and NTH HTTP client performing `GET` and `POST` requests with custom headers, query/body payloads, and status codes end-to-end.
- [ ] Automated regex tests verify literal matching, character classes, quantifiers (`*`, `+`, `?`), anchors (`^`, `$`), capture groups, search, and replace behavior including negative cases.

### Cross-OS Windowing, PNG & Fonts (R6)
- [ ] PNG loading tests decode valid PNG files (generated programmatically or fixture-based) into RGBA framebuffers, verify expected dimensions and pixel values, and cleanly handle malformed/non-PNG inputs.
- [ ] TTF/OTF font tests rasterize text from a real `.ttf`/`.otf` font file onto a framebuffer at multiple sizes, producing verified non-empty glyph pixels alongside existing bitmap `gui.text`.
- [ ] Window/event-loop tests compile cleanly for both Linux and Windows targets (verified via Win32 PE32+ import/header inspection for Windows targets, and live event-loop verification under `Xvfb`/display if available plus clean programmatic error/headless handling if no display server is running).


## 2026-11-17T16:48:10Z

Port all features and compiler subsystems from `src/native_compiler.c` (34,000+ lines of C) into pure, self-hosted modular NTH code, achieving 100% feature parity and completely eliminating `native_compiler.c` and any C compiler dependencies.

Working directory: `/home/zero/Documents/NTH/NTH-binary`
Integrity mode: demo

## Requirements

### R1. Repository Safety & Modular Architecture Foundation
Initialize a local git repository to track all changes with full commit history. Establish a modular compiler package directory structure (e.g. `src_nth/` with dedicated modules for lexer, parser, JIT, backends, and tooling) so that compiler code is clean, maintainable, and modular.

### R2. CLI, Diagnostics & Interactive REPL
Port the interactive terminal REPL shell (`./nth`), source-code snippet formatting with caret underlines, typo suggestions, and the complete CLI command matrix into pure NTH code.

### R3. In-Memory JIT & Dynamic Code Engines
Port the in-memory JIT execution engine (`--jit`), tiered dynamic adaptive JIT (`--adaptive-jit`), and RAM trampoline hot-reloader (`--hot-reload`) natively using Linux kernel memory paging (`mprotect`) in pure NTH.

### R4. Complete Multi-Target Polyglot Emitters
Port all target backends that are currently only in C into pure NTH modules:
- NVIDIA PTX 7.0 GPU assembly generator (`--emit-ptx`)
- Vulkan / OpenCL SPIR-V 1.5 binary emitter (`--emit-spirv`)
- Bare-Metal UEFI Bootloader (`uefi`), Multiboot2 OS Kernel (`kernel`), RISC-V RV32I / RV64GC (`riscv32`, `riscv64`)
- Blockchain EVM bytecode (`evm`) & Linux Kernel eBPF bytecode (`ebpf`)
- Python C-Extension (`--emit-py-ext`) & Node.js Native Addon bridge (`--emit-node-ext`)
- Android APK standalone synthesis (`apk`)

### R5. Built-in Security, Verification & Tooling
Port built-in ChaCha20 in-RAM encrypted bundler (`--bundle-ram`), Formal SMT mathematical verifier (`--verify`), Time-travel debugger (`--time-travel`), and the standalone Package Manager (`nth pkg add/pack/vendor`).

### R6. 100% Verification & Elimination of C Source
Verify that all existing tests compile and execute cleanly using only the pure NTH sovereign compiler:
- 72 automated multi-file unit tests (`./nth test`)
- 330 end-to-end tests across all 4 tiers (`tests/e2e/run_e2e_tests.py`)
- Self-hosting determinism: The pure NTH compiler must compile itself bit-for-bit.
Upon achieving 100% verified parity, completely remove `src/native_compiler.c` and update the build system so zero C compiler or libc is required.

## Acceptance Criteria

### Feature Parity
- [ ] Every single CLI flag, argument, and compilation target supported by `native_compiler.c` is fully supported and functional in the pure NTH compiler.
- [ ] No `.c` files or external C compilers (`gcc`, `clang`) are present or required in the build chain.

### Objective Automated Test Verification
- [ ] All 72 unit tests in `tests/` pass (100% pass rate) using the sovereign pure NTH binary.
- [ ] All 330 E2E tests in `tests/e2e/` pass (100% pass rate) using the sovereign pure NTH binary.
- [ ] Fixed-point verification succeeds: The new pure NTH compiler compiles itself into an identical executable.
