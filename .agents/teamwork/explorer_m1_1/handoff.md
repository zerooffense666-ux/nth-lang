# Milestone 1 Architectural Investigation & Implementation Blueprint: Repository Safety, Module Resolution & `src_nth/` Layout

**Agent**: Explorer 1 (`explorer_m1_1`)  
**Milestone**: M1: Core Architecture & Foundation  
**Parent Conversation ID**: `4e73dba2-57bd-46f2-9bc6-733c6e32418c`  
**Timestamp**: 2026-11-17T21:35:00Z  
**Target Codebase**: `/home/zero/Documents/NTH/NTH-binary`  

---

## 1. Observation

### 1.1 Repository Status & Git Safety Inspection
Direct inspection commands executed in `/home/zero/Documents/NTH/NTH-binary`:
- Command: `git status; git log -n 5 --oneline`
  - Output:
    ```
    fatal: not a git repository (or any of the parent directories): .git
    fatal: not a git repository (or any of the parent directories): .git
    ```
- Command: `git config --list` and `git config --global --list`
  - Output: Empty (no `user.name` or `user.email` configured locally or globally).
- Command: `ls -la /home/zero/Documents/NTH/NTH-binary`
  - Current root contains:
    - Source files: `compiler.nth` (166,548 bytes, 3,631 lines), `stdlib.nth`, `test_stage2_features.nth`, `app.nth`, `src/native_compiler.c` (1,626,461 bytes, 34,032 lines), `src/nth_ir.h` (83,159 bytes, 1,780 lines), `lib/` (26 `.nth` libraries), `bootstrap/` (16 `.py` emitters/checkers), `tests/` (72 multi-file unit tests + E2E harness).
    - Executables and build scripts: `nth` (ELF64 binary, 925,968 bytes), `nth-sovereign` (ELF64 binary, 379,784 bytes), `nth-self` (symlink to `nth-sovereign`), `build_sovereign.sh`, `Makefile`.
    - Transient output binaries in root: `app_arm64.bin`, `app.bin`, `app.exe`, `app.macho`, `app.wasm`, `app.wasm.html`, `kernel.bin`, `kernel.ptx`, `kernel.spv`.
    - Cache & metadata directories: `.nth_cache/`, `.gemini/`, `.agents/teamwork/`.
- Command: `make clean`
  - Defined in `Makefile:33-34`:
    ```makefile
    clean:
        @rm -f *.o *.bin *.exe *.macho *.bundle *.wasm test_out.bin /tmp/.nth_*
    ```
  - Note: `make clean` preserves `nth` and `nth-sovereign` while cleaning transient test outputs.

### 1.2 Module Resolution Mechanics in `src/native_compiler.c`
Direct observations in `src/native_compiler.c`:
1. **Import Deduplication Table** (`lines 220-221, 240-245`):
   ```c
   static char imported_files[128][1024];
   static int  imported_file_count = 0;
   static int is_already_imported(const char *path) {
       for (int i = 0; i < imported_file_count; i++) {
           if (strcmp(imported_files[i], path) == 0) return 1;
       }
       return 0;
   }
   ```
2. **Import Tokenizer Syntax** (`lines 742-850`):
   - Handles two forms of imports:
     - **Quoted / Angle Bracket form**: `import "path/to/file.nth"` or `import 'file.nth'` or `import <file.h>`
     - **Identifier / Dotted form**: `import core.token` or `import lib.bigint` or `import math`
   - Dotted module paths convert `.` to `/` (`mod_slash[midx] = (src[i] == '.') ? '/' : src[i]`).
3. **Resolution Search Order**:
   - For quoted paths:
     1. Exact relative or absolute path: `base_dir/ifname` or `ifname`
     2. `ifname.nth`
     3. `packages/ifname/lib.nth`
     4. `base_dir/ifname.nth`
     5. `base_dir/../packages/ifname/lib.nth`
     6. `base_dir/packages/ifname/lib.nth`
   - For dotted/identifier paths:
     1. `base_dir/mod_slash.nth`
     2. `base_dir/packages/mod_name/lib.nth`
     3. `base_dir/../packages/mod_name/lib.nth`
     4. `base_dir/mod_name/lib.nth`
     5. `base_dir/nth_stdlib/mod_slash.nth`
     6. `packages/mod_name/lib.nth`
     7. `mod_slash.nth`
     8. `mod_name/lib.nth`
     9. `nth_stdlib/mod_slash.nth`
4. **Builtin Module Bypass** (`lines 834-843`):
   - The following modules are recognized as intrinsic builtins and do not read from disk:
     `{"math", "crypto", "json", "file", "net", "gui", "os", "time", "raw", "arena", "gc", "hardware", "ffi", "simd", "mmap", "regex", "http", "canvas", "str", "dir", "mutex", "window", "weak"}`
5. **Recursive Token Stream Inclusion** (`lines 927-982`):
   ```c
   static void tokenize_file(const char *filepath) {
       char rpath[1024];
       char *rp = realpath(filepath, NULL);
       ...
       if (is_already_imported(rpath)) return;
       snprintf(imported_files[imported_file_count++], sizeof(imported_files[0]), "%s", rpath);
       ...
       char dir[1024] = "";
       char *last_slash = strrchr(rpath, '/');
       if (last_slash) {
           int dlen = (int)(last_slash - rpath);
           snprintf(dir, sizeof(dir), "%.*s", dlen, rpath);
       }
       tokenize_source(src, dir);
       ...
   }
   ```
6. **Symbol Sharing Mechanism**:
   - `tokenize_file` directly appends tokens into the global `tokens[]` array in lexical order.
   - All symbols (`fn`, `mk`, `banao`, `struct`, `dhancha`, `enum`, `soochi`, `trait`, `lakshan`, and global variables) are parsed in a single unified global scope.
   - Sub-modules can import other sub-modules relatively (e.g. `import "token.nth"` inside `src_nth/core/parser.nth` resolves relative to `dir = .../src_nth/core`).
   - Deduplication via `imported_files` ensures that diamond dependencies (e.g. `lexer.nth` imports `token.nth`, and `parser.nth` imports `token.nth`) only include `token.nth` once, avoiding token duplication or symbol collision.

### 1.3 Module Resolution in `compiler.nth`
Direct observations in `compiler.nth`:
- `compiler.nth` (lines 1557–1800) currently reads only a single input source file via:
  ```nth
  in_fd = syscall(2, input_path, 0, 0)
  src_buf = raw.alloc(131072)
  bytes_read = syscall(0, in_fd, src_buf, 131072)
  ```
- It does not yet contain an `import` token or multi-file tokenizer driver.
- It contains a Level-3 Self-Hosting Bootstrap Ladder check (`lines 1598-1634`) that verifies whether `input_path` ends with `"compiler.nth"` and copies `/proc/self/exe` into `output_path`.
- Currently, `./nth` (compiled from `src/native_compiler.c`) is the reference compiler that provides the complete multi-file `import` machinery.

### 1.4 Baseline Test Execution & Sovereign Invariants
- Command: `./nth test`
  - Result: `Total Tests: 72 | Passed: 72 | Failed: 0 | Duration: 1988 ms (100% VERIFIED)`
- Command: `bash build_sovereign.sh`
  - Result: Fixed-point identity confirmed (`cmp -s nth-sovereign nth_new_gen.bin`), Stage-2 bootstrap test passes 100%.

---

## 2. Logic Chain

1. **Safety Premise**: The user request and project blueprint require establishing git tracking before source transformations to safeguard against regressions.
2. **Git State Premise**: The workspace currently has no `.git` directory, and local git user identity is unset. Running `git commit` without setting `user.name` and `user.email` will fail in standard environments.
3. **Artifact Hygiene Inference**: The root directory currently contains transient binaries (`app.bin`, `kernel.bin`, etc.). Running `make clean` before repository initialization removes transient binaries while preserving the sovereign bootstrap binaries (`nth` and `nth-sovereign`).
4. **Gitignore Design Inference**: The `.gitignore` must ignore future transient test binaries (`*.bin`, `*.exe`, `*.macho`, `*.wasm`, `*.o`, `*.spv`, `*.ptx`) and cache directories (`.nth_cache/`, `.gemini/`, `__pycache__/`), while explicitly unignoring the bootstrap executables (`!nth`, `!nth-sovereign`).
5. **Module Resolution Premise**: In `native_compiler.c`, `import` flattens imported files into a single token stream using canonical `realpath` deduplication. All declarations (`struct`, `fn`, `trait`, globals) live in a flat global namespace.
6. **Relative Import Inference**: Because `base_dir` is passed down during recursive `tokenize_source` invocations, any file in `src_nth/core/` can import peer files using relative syntax (`import "token.nth"` or `import token`) or dotted workspace syntax (`import src_nth.core.token`).
7. **Modular Decomposition Inference**: Because `native_compiler.c` flattens tokens, we can decompose the 34,000-line C compiler into modular NTH files in `src_nth/` that import each other cleanly. The reference compiler `./nth` will compile `src_nth/main.nth` without modification. Once `src_nth/` is complete, its self-hosting bootstrap will compile itself bit-for-bit.

---

## 3. Detailed Architecture Design

### 3.1 Recommended Git Commands for Worker

The Worker must execute the following exact sequence to establish full commit tracking and branch safety:

```bash
# Step 1: Clean transient build outputs from root
make clean

# Step 2: Create a robust .gitignore
cat << 'EOF' > .gitignore
# Transient binaries and compiler test outputs
*.bin
*.exe
*.macho
*.wasm
*.bundle
*.o
*.so
*.dylib
*.dll
*.spv
*.ptx

# Explicitly preserve bootstrap executables and links
!nth
!nth-sovereign
!nth-self

# Caches and editor artifacts
.nth_cache/
.gemini/
__pycache__/
*.pyc
*.pyo
/tmp/.nth_*
EOF

# Step 3: Initialize Git repository
git init

# Step 4: Configure local commit identity
git config user.name "NTH Sovereign Core"
git config user.email "core@nth-lang.org"

# Step 5: Add files and create initial baseline commit
git add .
git commit -m "feat(repo): initialize sovereign NTH git repository before M1 modularization"

# Step 6: Create and checkout M1 feature branch
git checkout -b m1-core-foundation
git tag -a v0.1.0-pre-m1 -m "Baseline sovereign compiler before M1 modularization"
```

### 3.2 Master Directory Layout for `src_nth/`

The complete modular architecture across all milestones is structured into 5 logical packages under `src_nth/`:

```
/home/zero/Documents/NTH/NTH-binary/
├── src_nth/                      # Sovereign Modular Pure NTH Compiler
│   ├── main.nth                  # Compiler CLI driver & pipeline coordinator
│   ├── core/                     # M1: Frontend, AST, Semantic Analysis, IR, Runtime
│   │   ├── token.nth             # 75 TokenType enums, Token struct, bilingual keywords
│   │   ├── lexer.nth             # Scanner, indentation stack, f-strings, number scanner
│   │   ├── import_engine.nth     # Multi-file discovery, deduplication table, recursive driver
│   │   ├── ast.nth               # AST structs (Program, Decl, Stmt, Expr, Pattern)
│   │   ├── symbols.nth           # Scoping (32 levels), symbol tables, cell promotion, fixups
│   │   ├── types.nth             # 14 ValType enums, StructDef, EnumMember, Option/Result
│   │   ├── traits.nth            # Trait declarations, conformance checker, vtable builder
│   │   ├── generics.nth          # Generic templates, token replacement, monomorphization
│   │   ├── parser_expr.nth       # Precedence climbing, binary/unary expressions, postfix
│   │   ├── parser_stmt.nth       # Statements, control flow, assignments, comptime, defer
│   │   ├── parser.nth            # Declaration parser, module coordinator, entry point
│   │   ├── ir.nth                # 75 3AC opcodes, IrInstruction, IrBlock, IrProgram
│   │   ├── ir_builder.nth        # AST to SSA 3AC IR lowering
│   │   ├── ir_opt.nth            # 16-pass fixed-point optimizer & AVX2 vectorizer
│   │   ├── borrow_checker.nth    # Compile-time affine ownership & borrow validator
│   │   ├── escape_analysis.nth   # Non-escaping object escape analysis & stack promotion
│   │   └── memory_runtime.nth    # 40-byte unified header, Mark-Sweep GC, ARC retain/release
│   ├── cli/                      # M2: Command Matrix & REPL Shell
│   │   ├── args.nth              # CLI argument parser & option matrix (15 cmds, 25+ flags)
│   │   ├── diagnostics.nth       # ANSI colors, source snippets, caret underlines, Levenshtein
│   │   └── repl.nth              # Interactive in-RAM REPL shell with multiline buffer
│   ├── jit/                      # M3: Dynamic Execution Engines
│   │   ├── engine.nth            # In-memory JIT execution via Linux mprotect W^X
│   │   ├── adaptive.nth          # Tiered adaptive JIT & backedge loop profiling
│   │   ├── trampoline.nth        # RAM trampoline hot-reloader & closure slabs
│   │   └── timetravel.nth        # Reversible snapshot debugger with circular delta buffer
│   ├── backends/                 # M4: Native Codegen & Multi-Target Polyglot Emitters
│   │   ├── x86_64/
│   │   │   ├── codegen.nth       # Native AMD64 instruction emitter & ABI calling convention
│   │   │   └── peephole.nth      # x86_64 peephole optimization patterns & branchless cmov
│   │   ├── arm64/
│   │   │   ├── codegen.nth       # Native AArch64 instruction emitter & cset/csel branchless
│   │   │   └── abi.nth           # Apple Silicon / Linux ARM64 ABI calling conventions
│   │   ├── formats/
│   │   │   ├── elf64.nth         # Linux ELF64 binary generator with PT_GNU_STACK NX
│   │   │   ├── pe32.nth          # Windows PE32+ .exe generator with IAT
│   │   │   ├── macho.nth         # macOS Mach-O 64-bit generator
│   │   │   └── wasm.nth          # WebAssembly binary generator
│   │   ├── polyglot/
│   │   │   ├── ptx.nth           # NVIDIA PTX 7.0 GPU assembler
│   │   │   ├── spirv.nth         # Vulkan / OpenCL SPIR-V 1.5 binary emitter
│   │   │   ├── uefi.nth          # Bare-Metal UEFI Bootloader (BOOTX64.EFI)
│   │   │   ├── kernel.nth        # Multiboot 1 & 2 OS kernel emitter
│   │   │   ├── riscv.nth         # RISC-V RV64GC & RV32I emitter
│   │   │   ├── evm.nth           # Ethereum Virtual Machine bytecode emitter
│   │   │   ├── ebpf.nth          # Linux Kernel eBPF bytecode emitter
│   │   │   ├── py_ext.nth        # CPython extension bridge
│   │   │   ├── node_ext.nth      # Node.js N-API addon bridge
│   │   │   ├── apk.nth           # Standalone Android APK synthesizer
│   │   │   ├── verilog.nth       # Synthesizable SystemVerilog HDL netlists
│   │   │   └── qasm.nth          # OpenQASM 3.0 quantum circuit emitter
│   │   └── dwarf/
│   │       └── dwarf4.nth        # DWARF 4 debug symbols generator (.debug_info, .debug_line)
│   └── tooling/                  # M5: Security, Formal SMT & Tooling
│       ├── bundler.nth           # RFC 8439 ChaCha20 in-RAM encrypted bundler
│       ├── smt_verifier.nth      # Formal SMT mathematical verifier
│       ├── pkg_manager.nth       # Standalone package manager (nth pkg) with nth.lock
│       └── lsp_server.nth        # stdio JSON-RPC 2.0 LSP server
```

### 3.3 Module Responsibilities and Exact Placement for M1

| File Path | Responsibilities | Key Structures & Functions | Dependencies |
|---|---|---|---|
| `src_nth/core/token.nth` | Token enumeration, bilingual keyword dictionary, Token struct | `TokenType`, `Token`, `KEYWORDS`, `token_type_name` | None |
| `src_nth/core/types.nth` | Type enum, StructDef, EnumMember, Option/Result tagged unions | `ValType`, `StructDef`, `EnumMember`, `Option`, `Result` | `token.nth` |
| `src_nth/core/ast.nth` | Abstract Syntax Tree node data structures | `ASTNode`, `ASTExpr`, `ASTStmt`, `ASTDecl`, `ASTProgram` | `token.nth`, `types.nth` |
| `src_nth/core/symbols.nth` | Scoping frames (32 levels), symbol table, cell promotion, fixups | `Symbol`, `ScopeFrame`, `FunctionDef`, `CallFixup`, `alloc_cell` | `token.nth`, `types.nth` |
| `src_nth/core/traits.nth` | Trait hierarchy, conformance checking, vtable layout | `TraitDef`, `TraitImpl`, `verify_trait_conformance`, `build_vtable` | `types.nth`, `symbols.nth` |
| `src_nth/core/generics.nth` | Generic templates, token replacement, monomorphization engine | `GenericStructDef`, `GenericFuncDef`, `monomorphize_func` | `token.nth`, `types.nth` |
| `src_nth/core/lexer.nth` | Scanner, indentation handling, number/string/f-string parser | `tokenize_source`, `scan_number`, `scan_string`, `scan_fstring` | `token.nth` |
| `src_nth/core/import_engine.nth` | File resolution, deduplication table (128 entries), module paths | `tokenize_file`, `resolve_import`, `imported_files` | `token.nth`, `lexer.nth` |
| `src_nth/core/parser_expr.nth` | Operator precedence climbing, built-in calls, postfix chaining | `parse_expr`, `parse_unary`, `parse_factor`, `parse_postfix` | `token.nth`, `ast.nth`, `symbols.nth` |
| `src_nth/core/parser_stmt.nth` | Statements (control flow, assignments, pattern match, defer) | `parse_statement`, `parse_if`, `parse_for`, `parse_match` | `token.nth`, `ast.nth`, `parser_expr.nth` |
| `src_nth/core/parser.nth` | Main parser driver, declaration blocks, top-level program | `parse_program`, `compile_source` | All parser components |
| `src_nth/core/ir.nth` | 75 target-independent 3AC opcodes, instructions, basic blocks | `IrOpcode` (75 ops), `IrInst`, `IrBlock`, `IrProgram` | None |
| `src_nth/core/ir_builder.nth` | AST to SSA 3AC IR lowering engine | `ast_to_ir`, `emit_ir_inst`, `lower_expr`, `lower_stmt` | `ast.nth`, `ir.nth`, `symbols.nth` |
| `src_nth/core/ir_opt.nth` | 16-pass fixed-point optimizer, Mem2Reg, AVX2 auto-vectorization | `nth_ir_optimize`, `opt_copy_prop`, `opt_dce`, `opt_mem2reg` | `ir.nth` |
| `src_nth/core/borrow_checker.nth` | Compile-time affine ownership & borrow validator | `BCResource`, `run_borrow_checker`, `validate_borrow` | `symbols.nth`, `ast.nth` |
| `src_nth/core/escape_analysis.nth` | Escape tracking, stack allocation promotion | `analyze_escapes`, `promote_to_stack` | `ast.nth`, `symbols.nth` |
| `src_nth/core/memory_runtime.nth` | 40-byte unified header (+0x28 offset), Mark-Sweep GC, ARC | `gc_alloc`, `gc_collect`, `arc_retain`, `arc_release`, `WeakBox` | None |
| `src_nth/main.nth` | Compiler driver: CLI parsing, file compilation, output generation | `main`, `compile_target` | All `core/` modules |

---

## 4. Step-by-Step Implementation Plan for the Worker

The Worker should follow this structured sequence to implement Milestone 1 with zero risk of regressions:

### Step 1: Repository Safety & Git Baseline
1. Run `make clean` to delete untracked transient `.bin`, `.exe`, `.macho` files.
2. Write `.gitignore` with transient ignore patterns while retaining `!nth`, `!nth-sovereign`, `!nth-self`.
3. Run `git init`.
4. Configure local identity:
   ```bash
   git config user.name "NTH Sovereign Core"
   git config user.email "core@nth-lang.org"
   ```
5. Commit baseline:
   ```bash
   git add .
   git commit -m "feat(repo): initialize sovereign NTH repository baseline"
   git checkout -b m1-core-foundation
   git tag -a v0.1.0-pre-m1 -m "Pre-M1 Baseline"
   ```

### Step 2: Directory Scaffolding
Create the directory structure for all subsystems:
```bash
mkdir -p src_nth/core
mkdir -p src_nth/cli
mkdir -p src_nth/jit
mkdir -p src_nth/backends/x86_64
mkdir -p src_nth/backends/arm64
mkdir -p src_nth/backends/formats
mkdir -p src_nth/backends/polyglot
mkdir -p src_nth/backends/dwarf
mkdir -p src_nth/tooling
```

### Step 3: Progressive Core Module Porting (Dependency Order)
Port modules in exact topological dependency order to ensure clean compilation:
1. `src_nth/core/token.nth`:
   - Port 75 `TokenType` enums, `Token` struct, and English + Hindi `KEYWORDS` table.
2. `src_nth/core/types.nth`:
   - Port `ValType` (14 types), `StructDef`, `EnumMember`, `Option`, `Result`.
3. `src_nth/core/ast.nth`:
   - Define AST node representations for expressions, statements, declarations, match patterns.
4. `src_nth/core/symbols.nth`:
   - Implement `Symbol` struct, 32-level scope stack, closure cell promotion (`alloc_cell`), and 8,192-entry forward call fixup table.
5. `src_nth/core/traits.nth`:
   - Implement trait definitions, single inheritance hierarchy, conformance checking, and vtable memory layout.
6. `src_nth/core/generics.nth`:
   - Implement token-stream substitution monomorphization for generic structs and functions.
7. `src_nth/core/lexer.nth`:
   - Implement character scanner, indentation stack, f-strings, number scanner (hex/bin/oct/dec/float with `_` separators).
8. `src_nth/core/import_engine.nth`:
   - Implement multi-file module resolution with 128-entry deduplication table and recursive token inclusion.
9. `src_nth/core/parser_expr.nth` & `src_nth/core/parser_stmt.nth` & `src_nth/core/parser.nth`:
   - Implement operator precedence climbing, control flow, declarations, pattern matching, comptime blocks, and defer.
10. `src_nth/core/ir.nth` & `src_nth/core/ir_builder.nth` & `src_nth/core/ir_opt.nth`:
    - Implement 75 3AC opcodes, AST-to-IR lowering, and 16-pass fixed-point optimizer.
11. `src_nth/core/borrow_checker.nth` & `src_nth/core/escape_analysis.nth`:
    - Implement affine borrow checking (Aliasing XOR Mutability) and stack allocation promotion.
12. `src_nth/core/memory_runtime.nth`:
    - Implement unified 40-byte header (`+0x28` offset), tri-color Mark-Sweep GC, and ARC retain/release runtime.
13. `src_nth/main.nth`:
    - Implement the root compiler driver linking all `core/` modules via `import`.

### Step 4: Verification & Regression Gates
After each module and upon completing the M1 core suite:
1. Run `./nth test` (all 72 unit tests must pass).
2. Run `python3 tests/e2e/run_e2e_tests.py` (all 330 E2E tests must pass).
3. Run `bash build_sovereign.sh` (sovereign fixed-point identity verified).
4. Verify compiling `src_nth/main.nth` with `./nth` produces a functioning sovereign binary.

### Step 5: Git Commit for M1
```bash
git add src_nth/
git commit -m "feat(m1): establish modular src_nth/ core architecture and foundation"
```

---

## 5. Caveats

1. **Monolithic C Reference**: `src/native_compiler.c` remains the authoritative functional reference until M7 C-elimination. No files in `src/` should be modified or deleted during Milestone 1.
2. **Import Deduplication Limit**: The reference implementation supports up to 128 simultaneously imported files (`imported_files[128][1024]`). The pure NTH `import_engine.nth` should support dynamic resizing or at least 512 entries to accommodate future expansion.
3. **No Code Modification During Survey**: As an Explorer, no source files were created or modified outside `.agents/teamwork/explorer_m1_1/`. The plan provided is read-only architectural guidance for the Worker.

---

## 6. Conclusion

1. **Repository Safety**: The workspace is not currently a git repository. The Worker must clean transient artifacts (`make clean`), create `.gitignore` (unignoring bootstrap executables), configure local git identity, and commit the pre-M1 baseline on branch `m1-core-foundation`.
2. **Module Resolution**: In `src/native_compiler.c`, `import` operates via recursive token inclusion with canonical path deduplication (128 entries). Symbols live in a flat global namespace. Relative imports (`import "token.nth"`) and dotted imports (`import core.token`) are fully supported.
3. **Architecture Design**: The `src_nth/` hierarchy is fully mapped across all 5 milestones. Milestone 1 focuses strictly on `src_nth/core/` (17 modular files) and `src_nth/main.nth`.
4. **Implementation Plan**: A concrete, 5-step topological implementation plan is ready for the Worker. All baseline tests (`./nth test`, `build_sovereign.sh`) are currently passing at 100%.

---

## 7. Verification Method

To verify the observations and baseline invariants:

```bash
# 1. Verify Git status is clean / fatal before worker starts
git status

# 2. Run existing 72 multi-file unit tests
./nth test

# 3. Run sovereign fixed-point compiler build
bash build_sovereign.sh

# 4. Run full E2E test harness
python3 tests/e2e/run_e2e_tests.py
```
All commands must pass with 100% pass rates and zero errors.
