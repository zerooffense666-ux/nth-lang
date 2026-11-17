# Project: Sovereign Self-Hosted Modular NTH Compiler

## Architecture
The Sovereign Self-Hosted NTH Compiler is structured as a modular, pure NTH codebase that completely eliminates `src/native_compiler.c` (34,000+ lines of C) and all external C compilers/dependencies (`gcc`, `clang`, `libc`).

### High-Level Architecture & Data Flow
```
Source Code (.nth)
       │
       ▼
[src_nth/core/lexer.nth] ──────────► Token Stream (Token structs with inline buffer)
       │
       ▼
[src_nth/core/parser.nth] ─────────► Abstract Syntax Tree (AST Nodes, Declarations, Exprs)
       │
       ├──────────────────────────► [src_nth/core/symbols.nth] (Scope frames, symbols, closures)
       ├──────────────────────────► [src_nth/core/types.nth] (Type checking, traits, monomorphization)
       │
       ▼
[src_nth/core/ir_builder.nth] ─────► NTH-IR (75 3AC Opcodes in SSA form)
       │
       ▼
[src_nth/core/ir_opt.nth] ─────────► 16-Pass Fixed-Point Optimizer (CSE, Mem2Reg, DCE, AVX2 SIMD)
       │
       ├──────────────────────────► [src_nth/jit/engine.nth] (In-Memory JIT via Linux mprotect)
       ├──────────────────────────► [src_nth/backends/x86_64/] (Native ELF64, PE32+, Mach-O, DWARF)
       ├──────────────────────────► [src_nth/backends/arm64/] (Native Linux ARM64, macOS Apple Silicon)
       └──────────────────────────► [src_nth/backends/polyglot/] (PTX, SPIR-V, UEFI, Kernel, RISC-V, EVM, eBPF, APK, WebAssembly)
```

## Feature Inventory
Every feature identified during Phase 0 survey is mapped to an assigned milestone.

| # | Feature | Description | Milestone | Source |
|---|---------|-------------|-----------|--------|
| 1 | Git Repository Tracking | Initialize local Git repository with full commit history for sovereign tracking | M1 | ORIGINAL_REQUEST §R1 |
| 2 | Modular Directory Hierarchy | Establish `src_nth/` package hierarchy (`core/`, `cli/`, `jit/`, `backends/`, `tooling/`) | M1 | ORIGINAL_REQUEST §R1 |
| 3 | Lexer & Tokenizer | 75 `TokenType` enums, bilingual keywords (English + Hindi/Hinglish), f-strings | M1 | survey_core |
| 4 | Import Engine | Deduplication table (128 entries), module resolution paths (`packages/`, `nth_stdlib/`) | M1 | survey_core |
| 5 | AST & Grammar Parsing | Operator precedence climbing, control flow, pattern matching, tuples, coroutines | M1 | survey_core |
| 6 | Symbol Table & Scoping | Global/local symbol tables, scope stacks, upward lexical closure capture analysis | M1 | survey_core |
| 7 | Type System & Conformance | 14 `ValType` enums, structs, traits, vtables, tagged unions (`Option`, `Result`) | M1 | survey_core |
| 8 | Generics Monomorphization | Template token-stream substitution, type argument validation, specialization | M1 | survey_core |
| 9 | Coroutines & Concurrency | `GeneratorFrame` (`yield`) lazy state machines, `AsyncTask` (`async`/`await`) | M1 | survey_core |
| 10 | Memory Runtime & ARC | Tri-color Mark-Sweep GC, deterministic ARC mode, `WeakBox`, cycle collector | M1 | survey_core |
| 11 | NTH-IR & Optimizer | 75 3AC opcodes, 16-pass fixed-point optimizer (CSE, Mem2Reg, loop vectorization) | M1 | survey_core |
| 12 | CLI Matrix & Options | 15 commands (`repl`, `test`, `pkg`, etc.) and 25+ flags (`--jit`, `--verify`, etc.) | M2 | survey_tooling |
| 13 | Rich Diagnostics Engine | ANSI colors, source snippets, caret underlines, Levenshtein typo suggestions | M2 | survey_tooling |
| 14 | Interactive REPL Shell | Zero-disk in-RAM interactive REPL (`./nth`) with multiline buffer & persistent state | M2 | survey_tooling |
| 15 | In-Memory JIT Engine | Zero-disk execution in RAM via Linux `mmap`/`mprotect` W^X page protection | M3 | survey_backends |
| 16 | Adaptive Tiered JIT | Backedge profiling (1000 threshold), Tier-0 baseline to Tier-1 optimized native | M3 | survey_backends |
| 17 | RAM Trampoline Hot-Reloader | Atomic 12-byte indirect jump trampoline (`hot_reload.swap`) over function entries | M3 | survey_backends |
| 18 | Dynamic Closure Trampolines | 64KB RWX slabs in RAM for 32-byte aligned closure trampolines | M3 | survey_backends |
| 19 | Reversible Time-Travel Debugger | Circular 64K delta snapshot buffer in RAM with reverse rewind & forward replay | M3 | survey_backends |
| 20 | NVIDIA PTX 7.0 GPU Assembly | Compute kernels (`nth_gpu_*`) targeting PTX 7.0 sm_70 with thread index mapping | M4 | survey_backends |
| 21 | Vulkan/OpenCL SPIR-V 1.5 | 32-bit word binary stream (magic `0x07230203`, v1.5) GLCompute entry points | M4 | survey_backends |
| 22 | Bare-Metal UEFI Bootloader | PE32+ Subsystem 10 (`BOOTX64.EFI`) binary with zero Win32 imports | M4 | survey_backends |
| 23 | Multiboot 1 & 2 OS Kernel | Bare-metal ELF64 loaded at 1MB with Multiboot headers, 64-bit GDT, halt loop | M4 | survey_backends |
| 24 | RISC-V RV64GC & RV32I | ELF64 RISC-V binary (`e_machine=0xF3`) and raw 32-bit RV32I firmware binary | M4 | survey_backends |
| 25 | Blockchain EVM Bytecode | Dynamic EVM contract bytecode with memory setup & function selector dispatch | M4 | survey_backends |
| 26 | Linux Kernel eBPF | 64-bit eBPF bytecode instructions (`BPF_ALU64`, `BPF_EXIT`) | M4 | survey_backends |
| 27 | Python C-Extension Bridge | Generates `<mod>.py` ctypes wrapper and `<mod>_ext.c` CPython extension | M4 | survey_backends |
| 28 | Node.js Native Addon Bridge | Generates `<mod>_addon.c` N-API module, `binding.gyp`, and `<mod>.js` wrapper | M4 | survey_backends |
| 29 | Standalone Android APK | Zero-SDK APK synthesis (AXML, `classes.dex`, ARM64 `libnth.so`, ZIP packaging) | M4 | survey_backends |
| 30 | SystemVerilog RTL Emitter | Synthesizable SystemVerilog HDL netlists with FSMs & `nth_soc_top` arbiter | M4 | survey_backends |
| 31 | OpenQASM 3.0 Quantum Emitter | Quantum circuits with Hadamard superposition, parameterized gates, measurement | M4 | survey_backends |
| 32 | Zero-Knowledge SNARK R1CS | BN254 / Alt-BN128 R1CS constraint matrix emission in JSON format | M4 | survey_backends |
| 33 | Native Codegen & Binary Formats | x86_64 ELF64, PE32+, Mach-O, ARM64, WebAssembly, DWARF 4 debug information | M4 | survey_backends |
| 34 | RFC 8439 ChaCha20 Bundler | In-RAM encrypted payload dispatched via Linux `SYS_memfd_create` and `execve` | M5 | survey_tooling |
| 35 | Formal SMT Verifier | Interval domain arithmetic, memory bounds, heap partitioning, loop invariants | M5 | survey_tooling |
| 36 | Standalone Package Manager | `nth pkg` (`init`, `add`, `remove`, `list`, `pack`, `install`) with `nth.lock` | M5 | survey_tooling |
| 37 | LSP Language Server | stdio JSON-RPC 2.0 server with diagnostics, completion, hover, and definition | M5 | survey_tooling |
| 38 | 72 Automated Unit Tests | 100% pass rate on all 72 test suites (`./nth test`) using pure sovereign binary | M6 | ORIGINAL_REQUEST §R6 |
| 39 | 330 Automated E2E Tests | 100% pass rate across Tiers 1-4 (`tests/e2e/run_e2e_tests.py`) | M6 | ORIGINAL_REQUEST §R6 |
| 40 | Enterprise Titan Matrix | 7-phase validation (Multi-OS, 10K fuzzing, crypto parity, enterprise scale) | M6 | ORIGINAL_REQUEST §R6 |
| 41 | Bit-for-Bit Self-Hosting | Fixed-point self-hosting verification (compiler compiles itself identically) | M6 | ORIGINAL_REQUEST §R6 |
| 42 | Complete C Source Elimination | Permanently remove `src/native_compiler.c` and eliminate GCC/Clang dependencies | M7 | ORIGINAL_REQUEST §R6 |

## Milestones
| # | Name | Scope | Dependencies | Status |
|---|------|-------|-------------|--------|
| M1 | Core Architecture & Foundation | Git tracking, directory layout `src_nth/`, lexer, parser, AST, symbols, types, IR, memory model | None | IN_PROGRESS |
| M2 | CLI, Diagnostics & REPL Shell | CLI command matrix, ANSI caret underlines, Levenshtein hints, interactive REPL | M1 | PLANNED |
| M3 | Dynamic Execution & JIT Engines | In-memory JIT (`--jit`), adaptive JIT (`--adaptive-jit`), trampoline hot-reloader (`--hot-reload`) | M1 | PLANNED |
| M4 | Multi-Target Polyglot Emitters | PTX, SPIR-V, UEFI, Kernel, RISC-V, EVM, eBPF, Python/Node bridges, APK, Native (x86/ARM/WASM) | M1 | PLANNED |
| M5 | Security, Formal SMT & Tooling | ChaCha20 RAM bundler, Formal SMT verifier (`--verify`), Time-travel debugger, Package manager, LSP | M1, M2 | PLANNED |
| M6 | Dual Track E2E Verification | Pass all 72 unit tests, 330 E2E tests, Titan matrix, and fixed-point self-hosting | M1-M5 | PLANNED |
| M7 | C Elimination & Sovereign Handover | Permanently remove `src/native_compiler.c`, update sovereign build chain, final Sentinel report | M6 | PLANNED |

## Interface Contracts

### Frontend ↔ IR Builder (`src_nth/core/parser.nth` ↔ `src_nth/core/ir_builder.nth`)
- `ast_to_ir(prog: AstProgram) -> IrProgram`: Traverses AST nodes, validates types against `SymbolTable`, and lowers expressions and statements to SSA 3AC instructions.
- Data structures: `AstNode`, `Token`, `ValType`, `IrProgram`, `IrInstruction`.

### IR Builder ↔ Optimizer (`src_nth/core/ir_builder.nth` ↔ `src_nth/core/ir_opt.nth`)
- `nth_ir_optimize(prog: *IrProgram, passes: int) -> int`: Runs 16 fixed-point passes over basic blocks. Returns total transformations applied.

### IR ↔ JIT Engine (`src_nth/core/ir.nth` ↔ `src_nth/jit/engine.nth`)
- `jit_compile_and_run(prog: *IrProgram, flags: int) -> int64`: Allocates executable memory via `sys_mprotect`, lowers IR to host machine code (x86_64), executes entry function, and returns execution result.

### IR ↔ Native Backends (`src_nth/core/ir.nth` ↔ `src_nth/backends/`)
- `emit_target_binary(prog: *IrProgram, target: CompilationTarget, out_path: str) -> bool`: Translates IR into target binary format (ELF64, PE32+, Mach-O, PTX, SPIR-V, etc.) and writes output to disk or memory.

## Code Layout
```
/home/zero/Documents/NTH/NTH-binary/
├── src_nth/                      # Pure Modular Sovereign NTH Compiler
│   ├── core/                     # Compiler frontend & core
│   │   ├── token.nth             # Token definitions & bilingual keywords
│   │   ├── lexer.nth             # Scanner, indentation, f-strings
│   │   ├── import_engine.nth     # Module discovery & deduplication
│   │   ├── ast.nth               # AST node tree definitions
│   │   ├── symbols.nth           # Scoping, symbol table, closure capture
│   │   ├── types.nth             # ValType, structs, enums, tagged unions
│   │   ├── traits.nth            # Trait conformance, vtables, fat pointers
│   │   ├── generics.nth          # Token-stream substitution monomorphization
│   │   ├── parser_expr.nth       # Operator precedence climbing
│   │   ├── parser_stmt.nth       # Statements, control flow, pattern matching
│   │   ├── parser.nth            # Module driver & declaration parsing
│   │   ├── ir.nth                # 75 3AC opcode definitions
│   │   ├── ir_builder.nth        # AST to IR lowering
│   │   ├── ir_opt.nth            # 16-pass fixed-point optimizer
│   │   ├── borrow_checker.nth    # Affine ownership & mutability
│   │   ├── escape_analysis.nth   # Stack allocation promotion
│   │   └── memory_runtime.nth    # Tri-color GC & deterministic ARC
│   ├── cli/                      # CLI & Diagnostics
│   │   ├── args.nth              # CLI argument parser & option matrix
│   │   ├── diagnostics.nth       # ANSI colors, caret snippets, Levenshtein
│   │   └── repl.nth              # Interactive in-RAM REPL shell
│   ├── jit/                      # Dynamic Execution Engines
│   │   ├── engine.nth            # In-memory JIT execution via mprotect
│   │   ├── adaptive.nth          # Tiered adaptive JIT & backedge profiling
│   │   ├── trampoline.nth        # RAM trampoline hot-reloader & closure slabs
│   │   └── timetravel.nth        # Reversible snapshot debugger
│   ├── backends/                 # Code generation & format emitters
│   │   ├── x86_64/               # AMD64 native codegen & peephole opt
│   │   ├── arm64/                # AArch64 native codegen & Darwin/Linux ABI
│   │   ├── formats/              # ELF64, PE32+, Mach-O, WASM binary crafters
│   │   ├── polyglot/             # PTX, SPIR-V, UEFI, Kernel, RISC-V, EVM, eBPF, APK, Verilog, QASM
│   │   └── dwarf/                # DWARF 4 debug information generator
│   └── tooling/                  # Security, verification & package management
│       ├── bundler.nth           # ChaCha20 in-RAM encrypted bundler
│       ├── smt_verifier.nth      # Formal SMT mathematical verifier
│       ├── pkg_manager.nth       # Standalone package manager (nth pkg)
│       └── lsp_server.nth        # stdio JSON-RPC 2.0 LSP server
├── tests/                        # 72 Automated unit test suites
├── tests/e2e/                    # 330 E2E tests across Tiers 1-4
├── build_sovereign.sh            # Sovereign bootstrap build & fixed-point check
├── PROJECT.md                    # Project blueprint, feature inventory & milestones
└── TEST_INFRA.md                 # E2E test infra index & verification plan
```
