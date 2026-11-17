# Project: NTH Compiler Parity & Feature Completion

## Architecture
NTH is a high-performance native compiler (`nth`) written in C (`src/native_compiler.c`, `src/nth_ir.h`), generating standalone, statically self-contained native executables (ELF64, PE32+, Mach-O 64-bit, ARM64 ELF64) with **zero external runtime dependencies**.

### Pipeline Stages:
1. **Frontend**: Lexer (`tokenize_file`), Macro expansion, Import deduplication (`imported_files`), Recursive Descent AST Parser.
2. **Semantic Analysis & Type Checking**: Symbol table, Struct definitions, Function signatures, Trait conformance checking, Monomorphization of generic functions and structs.
3. **IR Generation & Optimization**: 3-Address Code (`nth_ir.h`, `NthIRInst`, 75 opcodes), Fixed-point multi-pass optimizer (`nth_ir_optimize` with copy propagation, constant folding, dead code elimination, and new Common Subexpression Elimination via Local Value Numbering).
4. **Backend Code Generation**: Direct machine code emitters for x86_64 and ARM64; binary packaging into native object formats (ELF64 with section headers & DWARF debug info, PE32+ with KERNEL32 IAT, Mach-O).
5. **Runtime**: Length-prefixed string, array, and dict representation; default Mark-Sweep Garbage Collector (40-byte header at offset +0x28); optional deterministic Reference Counting / ARC mode with `WeakBox` cycle handling; 2D RGBA length-prefixed framebuffers; socket/epoll networking; direct X11 wire protocol windowing with headless fallback.

---

## Feature Inventory
Every feature from the Survey phase appears here with its assigned milestone.

| # | Feature | Description | Milestone | Source |
|---|---------|-------------|-----------|--------|
| 1 | Generics (Functions & Structs) | User-defined type parameters, monomorphization, generic structs/methods | M1 | R1 (survey_1) |
| 2 | Traits & Interfaces | Declarations, impl blocks, conformance checks, trait inheritance | M1 | R1 (survey_1) |
| 3 | Core Intrinsics (`addr_of`, `ptr_cast`) | Missing address-of and pointer casting intrinsics in parser | M1 | R1 (survey_1) |
| 4 | Mangling Fix in `find_func` | Multi-parameter generic function lookup fix (`__` replacement) | M1 | R1 (survey_1) |
| 5 | Trait Specialization Syntax | `impl Trait<T> for Struct` syntax and lowercase error format | M1 | R1 (survey_1) |
| 6 | Generator Peephole Fix | Fix Pattern 7 load elision across generator loop boundaries | M1 | R1/R2 (survey_1) |
| 7 | `yield` Iterators & Generators | State machine resumption, lazy evaluation, early termination | M1 | R2 (survey_1) |
| 8 | Async/Await Concurrency | Native async tasks, await expressions, non-blocking runtime tasks | M1 | R2 (survey_1) |
| 9 | Mark-Sweep GC Invariants | Preserve existing mark-sweep GC (`gc.*`) as default mode | M2 | R3 (survey_1) |
| 10 | Reference Counting / ARC Mode | `--gc=arc` mode, 40-byte header with strong_rc, deterministic cleanup | M2 | R3 (survey_1) |
| 11 | Weak References (`weak.*`) | `weak.ref`, `weak.deref`, 16-byte `WeakBox`, use-after-free safety | M2 | R3 (survey_1) |
| 12 | ARC Cycle Resolution | Dual-mode backup cycle collector in `gc.collect()` under ARC | M2 | R3 (survey_1) |
| 13 | Optimizer CSE Pass | Local Value Numbering in `nth_ir_optimize`, eliminate duplicate pure ops | M3 | R4 (spec_miner_2) |
| 14 | Store/Call Invalidation | Invalidate cached values on stores, calls, and volatile peeks | M3 | R4 (spec_miner_2) |
| 15 | Branchless Lowering | `cmovcc` on x86_64, `cset`/`csel` on ARM64 for ternaries/conditionals | M3 | R7 (spec_miner_2) |
| 16 | Struct Alignment & Prefetch | `align(64)` cache-line alignment, `prefetcht0`/`prfm` hardware hints | M3 | R7 (spec_miner_2) |
| 17 | Direct Silicon Intrinsics | `hardware.fence()`, `stream_write()`, `peek_raw()`, `poke_raw()` | M3 | R7 (spec_miner_2) |
| 18 | Compile-Time Escape Analysis | Non-escaping object stack allocation (zero-cycle reclamation) | M3 | R7 (spec_miner_2) |
| 19 | LSP JSON-RPC Server | `--lsp` CLI mode, stdio JSON-RPC 2.0 loop, initialize/shutdown | M4 | R4 (spec_miner_2) |
| 20 | LSP Capabilities | `didOpen`, `didChange`, `publishDiagnostics`, `completion`, `hover`, `definition` | M4 | R4 (spec_miner_2) |
| 21 | ELF Section Header Table | Construct ELF section headers for `.text`, `.data`, `.symtab`, `.strtab`, `.shstrtab` | M4 | R4 (spec_miner_2) |
| 22 | DWARF Debug Information | Emit DWARF 4 `.debug_line`, `.debug_info`, `.debug_abbrev` for GDB | M4 | R4 (spec_miner_2) |
| 23 | Modular Standard Library | `stdlib.nth` root library importing `nth_stdlib/` modular hierarchy | M5 | R5 (survey_3) |
| 24 | Socket `net.connect` | Syscall 42 outbound client connection implementation in networking | M5 | R5 (survey_3) |
| 25 | Built-in HTTP Client & Server | Zero-dep `http.get`, `http.post`, `http.serve`, headers, status codes, bodies | M5 | R5 (survey_3) |
| 26 | Linear-Time Regex Engine | Thompson NFA / Pike VM: match, search, captures, replace, ReDoS immune | M5 | R5 (survey_3) |
| 27 | Cross-OS Window System | `gui.create_window`, `gui.poll_event`, `gui.present`, `gui.close_window` | M6 | R6 (survey_3) |
| 28 | Direct X11 Wire Protocol | Direct UNIX domain socket connection to `/tmp/.X11-unix/X0` (zero libX11) | M6 | R6 (survey_3) |
| 29 | Headless Fallback Mode | Seamless non-crashing fallback when display server is absent | M6 | R6 (survey_3) |
| 30 | Zero-Dependency PNG Decoder | Parse `IHDR`/`IDAT`/`IEND`, deflate inflate, Paeth unfilter to RGBA | M6 | R6 (survey_3) |
| 31 | TrueType/OpenType TTF Rasterizer | Parse `head`/`maxp`/`cmap`/`loca`/`glyf`, Bezier curves to framebuffer | M6 | R6 (survey_3) |
| 32 | E2E 4-Tier Verification | 100% pass across all 330 E2E tests (Tiers 1-4) | M_FINAL | AC (survey_3) |
| 33 | Adversarial Coverage Hardening | White-box Tier 5 gap analysis, stress testing, edge cases | M_FINAL | AC (survey_3) |

---

## Milestones

| # | Name | Scope | Dependencies | Status |
|---|------|-------|-------------|--------|
| M1 | Language Core & Type System | Features 1-8: Generics, traits, conformance, `addr_of`, `ptr_cast`, mangling, generator peephole fix | None | DONE |
| M2 | Memory Management: ARC & GC | Features 9-12: `--gc=arc`, `weak.*` module, WeakBox, cycle handling | M1 | IN_PROGRESS |
| M3 | Optimizer CSE & Silicon Engine | Features 13-18: IR CSE value numbering, branchless lowering, `align(64)`, `hardware.*` intrinsics, escape analysis | M1 | PLANNED |
| M4 | Compiler Tooling: LSP & DWARF | Features 19-22: `--lsp` stdio JSON-RPC server, ELF section headers, DWARF 4 debug info for GDB | M1 | PLANNED |
| M5 | Stdlib, HTTP & Regex Engine | Features 23-26: `stdlib.nth`, `net.connect`, zero-dep HTTP client/server, Thompson NFA regex | M1 | PLANNED |
| M6 | Cross-OS GUI, PNG & TTF | Features 27-31: X11 wire protocol + headless fallback, pure PNG decoder, TTF Bezier font rasterizer | M1 | PLANNED |
| M_FINAL | Full Acceptance & Hardening | Features 32-33: 100% E2E test pass (Tiers 1-4) + Tier 5 adversarial coverage hardening | M1-M6 | PLANNED |

---

## Interface Contracts

### M1 ↔ M2 (Core Types ↔ ARC)
- Object Header: 40 bytes preceding user pointer (`base + 40`).
- Header fields: `magic` (0x4E54484743363421 for GC, 0x4E54484152433634 for ARC), `next`, `alloc_sz`, `user_sz`, `rc/marked`.
- User pointer offset: `+0x28` (40 bytes), keeping low 6 bits clean of DICT (`0x20`), ARRAY (`0x18`), RAW (`0x10`), ARENA (`0x00`).
- `WeakBox` struct: 16 bytes `[target_ptr: uint64, is_alive: uint64]`.

### M3 ↔ M4 (IR Optimizer ↔ Tooling)
- `nth_ir_optimize`: takes `NthIRProgram*`, returns optimized `NthIRProgram*`. Does not alter AST symbol table or line mapping.
- `line_map`: Global array of `(code_off, line, func)` consumed by DWARF `.debug_line` emitter.

### M1/M5 ↔ M6 (Net / Framebuffer ↔ Windowing & Image/Font)
- Framebuffer format: `[fb-16] = width (uint64)`, `[fb-8] = height (uint64)`, `fb = 32-bit RGBA pixels`.
- `gui.alloc(w, h)` produces standard framebuffer pointer used by `gui.clear`, `gui.load_png`, `gui.text`, `gui.load_font`, and `gui.present`.
- `gui.create_window(title, w, h)` returns window handle (or headless handle 0).

---

## Code Layout
- `src/native_compiler.c`: Single-source native compiler driver, lexer, parser, code generator, and binary craft modules.
- `src/nth_ir.h`: Intermediate Representation instruction definitions, structures, and optimization passes.
- `stdlib.nth`: Umbrella standard library module at root.
- `nth_stdlib/`: Modular standard library components (`http.nth`, `regex.nth`, `json.nth`, etc.).
- `tests/`: Baseline verification suites (`test_gc.nth`, `enterprise_workload.nth`, `test_graphics_2d.nth`).
- `tests/e2e/`: 4-Tier opaque-box test suites (`tier1_features`, `tier2_boundaries`, `tier3_combinations`, `tier4_applications`).
- `tests/enterprise_titan_matrix.py`: 7-Phase verification matrix.
- `tests/verify_pe.py`: Windows PE32+ static verification script.
- `tests/verify_macho_and_arm64.py`: macOS Mach-O and ARM64 ELF64 verification script.
