# Execution Plan: Porting native_compiler.c to Modular Self-Hosted Pure NTH

## Objective
Port all features, targets, optimizers, and tooling from `src/native_compiler.c` (34,000+ lines of C) into pure, self-hosted modular NTH code (`src_nth/`), achieving 100% feature parity, passing all 72 unit tests and 330 E2E tests, verifying fixed-point self-hosting, and eliminating `native_compiler.c` and any C compiler dependencies.

## Tracks
1. **Implementation Track**: Modular pure NTH compiler engineering (`src_nth/`).
2. **E2E Testing Track**: Autonomous test runner, feature coverage, boundary & corner cases, cross-feature combinations, and real-world stress test suites.

## Phases

### Phase 0: Survey & Specification Mining
- Spawn 3 parallel Explorers / Spec Miners:
  - Explorer 1 (`survey_compiler_core`): Analyze `src/native_compiler.c` architecture, lexer, AST, symbol table, IR, and type system.
  - Explorer 2 (`survey_backends_jit`): Map all emitters (PTX, SPIR-V, UEFI, Kernel, RISC-V, EVM, eBPF, Python/Node extensions, APK) and JIT/hot-reload engines.
  - Explorer 3 (`survey_tooling_tests`): Analyze REPL, CLI matrix, SMT verifier, time-travel debugger, package manager, and test suites (72 unit tests, 330 E2E tests).
- Output: Synthesize reports into `PROJECT.md` (Feature Inventory, Architecture, Interface Contracts).

### Phase 1: Repository Safety & Modular Architecture Foundation (R1)
- Git repository initialization and full history tracking.
- Establish clean modular package directory structure `src_nth/` (lexer, parser, ast, types, sema, ir, codegen, jit, backends, tooling, stdlib).
- Define module boundaries and clean interface contracts.

### Phase 2: CLI, Diagnostics & Interactive REPL (R2)
- Port CLI argument parsing matrix and options.
- Port rich diagnostics: source snippets, caret underlines, typo suggestions.
- Port interactive terminal REPL shell (`./nth`).

### Phase 3: In-Memory JIT & Dynamic Code Engines (R3)
- Port in-memory JIT execution engine (`--jit`) using native Linux kernel memory paging (`mprotect`).
- Port tiered dynamic adaptive JIT (`--adaptive-jit`).
- Port RAM trampoline hot-reloader (`--hot-reload`).

### Phase 4: Multi-Target Polyglot Emitters (R4)
- Port NVIDIA PTX 7.0 assembly emitter (`--emit-ptx`).
- Port Vulkan/OpenCL SPIR-V 1.5 binary emitter (`--emit-spirv`).
- Port Bare-Metal UEFI Bootloader (`uefi`) and Multiboot2 OS Kernel (`kernel`).
- Port RISC-V RV32I / RV64GC emitters (`riscv32`, `riscv64`).
- Port Blockchain EVM bytecode (`evm`) & Linux Kernel eBPF bytecode (`ebpf`).
- Port Python C-Extension (`--emit-py-ext`) & Node.js Native Addon bridge (`--emit-node-ext`).
- Port Android APK standalone synthesis (`apk`).

### Phase 5: Security, Formal Verification & Tooling (R5)
- Port ChaCha20 in-RAM encrypted bundler (`--bundle-ram`).
- Port Formal SMT mathematical verifier (`--verify`).
- Port Time-travel debugger (`--time-travel`).
- Port standalone Package Manager (`nth pkg add/pack/vendor`).

### Phase 6: Dual Track E2E Testing & Final Verification (R6)
- Verify 72 automated multi-file unit tests (`./nth test`).
- Verify 330 E2E tests across all 4 tiers (`tests/e2e/run_e2e_tests.py`).
- Fixed-point self-hosting verification (bit-for-bit self-compilation).

### Phase 7: C Source Elimination & Sovereign Build
- Remove `src/native_compiler.c`.
- Update build tooling to remove gcc/clang dependencies.
- Final gate verification & Sentinel report.
