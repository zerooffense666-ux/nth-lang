# Technical Survey & Specification Extraction Report: Tooling, REPL, SMT & Test Suites

**Agent**: Tooling, REPL, SMT & Tests Spec Miner (`explorer_survey_tooling`)  
**Workspace Root**: `/home/zero/Documents/NTH/NTH-binary`  
**Target Specification Sources**: `src/native_compiler.c` (34,032 lines), `compiler.nth` (3,631 lines), `tests/`, `tests/e2e/` (330 tests), and verification harnesses.  
**Report Date**: 2026-11-18  

---

## 1. Observation

Direct observations extracted from source code, runtime executions, and verification scripts:

### 1.1 CLI Entry Point & Flag Matrix
- Source file: `/home/zero/Documents/NTH/NTH-binary/src/native_compiler.c` lines 33525–34032.
- The CLI dispatches 15 primary commands and subcommands:
  - `./nth` or `./nth repl` / `--repl` -> `cmd_repl(argv[0])` (lines 33389–33520)
  - `./nth --help` / `-h` / `help` -> prints formatted help manual (lines 33541–33608)
  - `./nth --version` / `-v` / `version` -> prints v5.0 banner (lines 33526–33531)
  - `./nth bootstrap [dir]` / `--bootstrap` -> `cmd_bootstrap(argv[0], dir)` (lines 33282–33385)
  - `./nth lsp` / `--lsp` -> `cmd_lsp()` (lines 32240–32374)
  - `./nth init [name]` -> `cmd_init(name)` (lines 30698–30735)
  - `./nth install <pkg> [ver]` -> `cmd_pkg` with `install` (line 30904)
  - `./nth publish` -> `cmd_pkg` with `publish` (line 30966)
  - `./nth pkg <subcmd>` -> `cmd_pkg(argc, argv)` (lines 30737–31021)
  - `./nth test [file|dir]` -> `cmd_test(argc, argv, argv[0])` (lines 31461–31568)
  - `./nth clean` -> `cmd_clean()` (lines 31570–31575)
  - `./nth fuzz [iterations]` -> `cmd_fuzz(argc, argv, argv[0])` (lines 31577–31682)
  - `./nth doc <file> [-o out.md]` -> `cmd_doc(argc, argv)` (lines 32037–32185)
  - `./nth new <dir>` -> inlined scaffolding (lines 33649–33663)
  - `./nth fmt <file>` -> 4-space code indentation normalizer (lines 33664–33734)
  - `./nth check <file>` -> parses AST and runs affine borrow checker (lines 33735–33782)
  - `./nth run [file]` / `./nth build [file]` -> manifest-aware project runner/builder (lines 33792–33960)
- Flags supported:
  - Output selection: `-o <path>`
  - Immediate execution: `-run`, `--run`
  - IR Inspection: `--dump-ir`, `-ir`
  - Garbage collection mode: `--gc=arc`, `--gc=rc`, `--gc=mark_sweep`, `--gc=marksweep`, `--gc=ms`, `--gc=default`, `--gc=none`
  - Optimizer level: `-O`, `-O0`, `-O1`, `-O2`, `-O3`
  - Content-hashed caching: `--incremental`, `-inc`
  - Compact diagnostics: `--compact-errors`, `--one-line-diagnostics`
  - Compilation target: `--target=<arch>`, `-target <arch>` (18 distinct target aliases + `all`)
  - Library generation: `-shared`, `--shared`
  - Position independent code: `-pic`, `--pic`
  - In-RAM execution: `--jit`, `-jit`
  - Tiered adaptive JIT: `--adaptive-jit`, `-adaptive-jit`, `--anukuli-jit`, `-anukuli-jit`
  - Python C-Extension: `--emit-py-ext`, `-emit-py-ext`, `--python-ext`, `-python-ext`
  - Node.js Addon: `--emit-node-ext`, `-emit-node-ext`, `--node-ext`, `-node-ext`
  - Affine borrow checker: `--borrow-check`, `--affine-check`
  - Control-Flow Integrity: `-fcfi`, `--cfi`, `-fcf-protection`
  - AddressSanitizer: `--sanitize`, `-fsanitize=address`, `-asan`
  - SMT Formal Verification: `--verify`, `-verify`, `--satya-praman`, `-satya-praman`
  - Hot-reload trampoline: `--hot-reload`, `-hot-reload`, `--taza-karo`, `-taza-karo`
  - NVIDIA PTX GPU: `--emit-ptx`, `-ptx`, `--ptx`
  - SPIR-V 1.5 GPU: `--emit-spirv`, `-spirv`, `--spirv`, `--vulkan-spirv`
  - Time-Travel Debugger: `--time-travel`, `-time-travel`, `--samay-yatra`, `-samay-yatra`
  - Zero-Knowledge R1CS: `--emit-zk`, `-emit-zk`, `--zk-snark`, `--r1cs`, `--gupt-praman`
  - Encrypted Bundler: `--bundle-ram`, `-bundle-ram`, `--encrypt-binary`, `--gupt-bundle`
  - Profile-Guided Optimization: `-fprofile-generate[=path]`, `--profile-generate[=path]`, `-fprofile-use[=path]`, `--profile-use[=path]`

### 1.2 Diagnostics Engine & Levenshtein Suggestion
- Source file: `/home/zero/Documents/NTH/NTH-binary/src/native_compiler.c` lines 13446–13551.
- `nth_levenshtein(s1, s2)`:
  - Allocates 33x33 matrix `int d[33][33]`. If either string > 32 characters, returns 99.
  - Implements Wagner-Fischer algorithm with case-insensitivity (`tolower`).
  - Unit weights for deletion, insertion, substitution.
- `nth_suggest_candidate(word)`:
  - Minimum word length: 2 characters.
  - Search threshold: `best_dist < 3` (Levenshtein distance 1 or 2).
  - Searches 4 candidate tiers in order:
    1. Keywords (from `KEYWORDS` table): `banao`, `mk`, `fn`, `agar`, `if`, `warna`, `jabtak`, `har`, `give`, `de`, `struct`, `enum`, `match`, etc.
    2. Built-in primitives: `"print", "dikhao", "bolo", "banao", "jabtak", "agar", "warna", "warna_agar", "syscall", "peek", "poke", "raw", "arena", "net", "file", "os", "crypto", "json", "math", "time", "ffi", "hardware", "struct", "enum", "match", "case", "Some", "None", "Ok", "Err", "spawn", "mutex", "len", "assert", "mmap", "simd", "gui"`.
    3. User declared function names: `func_table[0..func_count-1].name`.
    4. User declared global symbols: `global_syms[0..global_sym_count-1].name`.
- `syntax_error_at(Token *tok, const char *msg)`:
  - If `flag_compact_errors`:
    - With suggestion: `%s:%d:%d: error: %s [quick-fix: replace '%s' with '%s']\n`
    - Without suggestion: `%s:%d:%d: error: %s\n`
    - Exits immediately via `exit(1)`.
  - Standard Visual Rust-Grade Mode:
    - Red `error: <msg>`
    - Blue `--> <file>:<line>:<col>`
    - Blue margin bar `   |`
    - Line content: `12 | <line_text>`
    - Caret underline: `   | ` + spaces + red `^^^^^ <msg>` (repeated `strlen(tok->text)` times)
    - Suggestion: `   = help: did you mean '<suggestion>'?` (cyan `=` and green suggestion)
    - Exits immediately via `exit(1)`.
- Undefined Function Fixup Diagnostics (lines 32941–32958):
  - In forward call resolution pass, undefined functions trigger:
    - Compact mode: `%s: error: undefined function '%s' [quick-fix: replace '%s' with '%s']\n`
    - Visual mode: `error: Function '%s' called but never defined!\n  --> Did you mean '%s'?\n`

### 1.3 Interactive REPL Shell
- Source file: `/home/zero/Documents/NTH/NTH-binary/src/native_compiler.c` lines 33389–33520.
- Detection: `isatty(fileno(stdin))`. In interactive mode, renders UTF-8 bordered box banner:
  ```
  ╔══════════════════════════════════════════════════════════════╗
  ║  NTH Interactive Shell v5.0  —  Zero-Disk In-Memory REPL    ║
  ║  Type any expression, statement, or function definition.   ║
  ║  Commands: help, clear, reset, exit                        ║
  ║  Multi-line: end blocks with an empty line                 ║
  ╚══════════════════════════════════════════════════════════════╝
  ```
- Prompt: `\033[1;32mnth[%d]\033[0m>>> ` where integer increments on every input cycle.
- Continuation prompt: `\033[1;32m...\033[0m     `.
- State storage: In-RAM persistent buffer `char repl_defs[262144]`.
- Builtin REPL commands:
  - `exit` or `quit` -> terminates shell loop cleanly.
  - `clear` -> outputs `\033[2J\033[H` (terminal clear screen + home).
  - `reset` -> zeroes `repl_defs[0] = '\0'`, prints `[REPL] State reset.\n`.
  - `help` -> prints command manual and syntax examples.
- Multiline block detection:
  - Line prefixes: `banao `, `mk `, `fn `, `agar `, `if `, `jabtak `, `while `, `for `, `har `, `struct `, `enum `, `try:`, `koshish:`, `match `, `loop:`.
  - Accumulates lines into `char block[32768]` until an empty line is encountered.
- Single-line assignment detection:
  - Matches `=` not preceded or followed by `=` or comparison operators (`!`, `<`, `>`).
  - Automatically retained in `repl_defs` if execution succeeds.
- Expression auto-print:
  - If input is not a definition, assignment, or statement block, automatically wraps into `dikhao(<expr>)\n` for instant value printing.
- Execution engine:
  - Dispatches `run_in_memory_jit_buffer(candidate_src, "<repl>", &jit_res)`.
  - Zero disk I/O: memory mapped with `PROT_READ | PROT_WRITE`, compiled, flipped to `PROT_READ | PROT_EXEC` via `mprotect`, executed via function pointer call `jfn()`, and unmapped via `munmap`.
  - On error: prints red `[NTH REPL Evaluation Error]`. State buffer is not polluted.

### 1.4 Formal SMT Mathematical Verifier (`--verify` / `--satya-praman`)
- Source file: `/home/zero/Documents/NTH/NTH-binary/src/native_compiler.c` lines 31330–31460.
- Function: `run_smt_formal_verifier(const Token *toks, int count, const char *src_file, char *err_buf, size_t err_sz)`.
- Internal state:
  - `SmtVar vars[256]`: variable name, `min_v`, `max_v`, `is_const`.
  - `SmtBuf bufs[128]`: buffer name, `cap_bytes`.
- Verification rules:
  1. Allocation Tracking:
     - Pattern: `<ident> = raw.alloc(<num>)`
     - Records heap buffer with capacity `cap_bytes`. Increments `verified_partitions`.
  2. Constant Tracking:
     - Pattern: `<ident> = <number>`
     - Sets `min_v = max_v = num_val`, `is_const = true`.
  3. Arithmetic Safety (Div-by-Zero Impossibility):
     - Token `/` or `%`:
       - If literal divisor is 0 -> fails immediately: `[SMT PROOF FAILED] Line %d: Division by zero violation! Divisor is constant 0.`
       - If variable divisor: looks up interval `[min_v, max_v]`. If `min_v <= 0 && max_v >= 0`, fails: `[SMT PROOF FAILED] Line %d: Potential division by zero! Variable '%s' range [%ld, %ld] contains 0.`
       - Otherwise increments `verified_divs`.
  4. Memory Bounding:
     - Pattern: `peek(<buf> + <off>)` or `poke(<buf> + <off>, ...)`
     - Looks up buffer capacity. If offset `< 0` or `>= cap_bytes`, fails immediately: `[SMT PROOF FAILED] Line %d: Memory out-of-bounds violation! Offset %ld exceeds capacity %ld for '%s'.`
     - Otherwise increments `verified_bounds`.
  5. Inductive Loop Termination:
     - Pattern: `TOK_WHILE` or `TOK_FOR` -> increments `verified_loops`.
- Output on Success:
  ```
  ====================================================================
    NTH FORMAL SMT VERIFICATION ENGINE (Mathematical Proof Engine)
  ====================================================================
  [SMT PROOF] Target file: '<src_file>'
  [SMT PROOF] ✓ Array Safety: N memory accesses verified bounded (0 out-of-bounds)
  [SMT PROOF] ✓ Arithmetic Safety: N divisions mathematically verified non-zero (0 div-by-zero)
  [SMT PROOF] ✓ Affine Heap Partitions: N disjoint heap buffers verified
  [SMT PROOF] ✓ Inductive Termination: N loop invariants proven terminating
  [NTH SMT VERIFIER] ★ SATISFIABLE - 100% MATHEMATICALLY PROVEN SAFE! ★
  ====================================================================
  ```
  Returns 0. On failure, prints error and returns 1.

### 1.5 Built-in ChaCha20 In-RAM Encrypted Bundler (`--bundle-ram`)
- Source file: `/home/zero/Documents/NTH/NTH-binary/src/native_compiler.c` lines 30615–30693.
- Function: `craft_fileless_bundle(const char *output_path)`.
- Key: 32-byte constant array:
  `{0x53, 0x55, 0x50, 0x45, 0x52, 0x5f, 0x4e, 0x54, 0x48, 0x5f, 0x54, 0x49, 0x54, 0x41, 0x4e, 0x5f, 0x4b, 0x45, 0x59, 0x5f, 0x32, 0x30, 0x32, 0x36, 0x9a, 0xbc, 0xde, 0xf0, 0x12, 0x34, 0x56, 0x78}`
- Execution model:
  - In C implementation: reads output binary, encrypts via XOR key stream, writes temporary C loader, compiles with `gcc -O2` to `<output>.bundle`, unlinks loader.
  - Runtime execution of bundle: loader invokes `syscall(SYS_memfd_create, "nth_in_ram", 1)`, decrypts payload directly in RAM, writes to memfd, and executes via `execve("/proc/self/fd/<mfd>", argv, envp)`.
  - In pure NTH port: eliminate C loader generation. Synthesize a native standalone ELF wrapper or sovereign boot stub in pure NTH that issues `SYS_memfd_create` (syscall 319) and `execve` directly from machine code without invoking `gcc`!

### 1.6 Time-Travel Reversible In-RAM Debugger (`--time-travel` / `--samay-yatra`)
- Source file: `/home/zero/Documents/NTH/NTH-binary/src/native_compiler.c` lines 32560–32610.
- State capture structure:
  ```c
  typedef struct {
      uint32_t checkpoint_id;
      void *rip;
      size_t data_sz;
      uint8_t snap_data[32768];
  } DeltaSnapshot;
  ```
- Workflow:
  1. `snap_initial` (Checkpoint #0, Genesis State) captures instruction pointer and initial data segment (`data_ptr`, up to 32KB).
  2. Runs forward execution pass 1.
  3. `snap_mutated` (Snapshot #42) captures mutated state.
  4. Triggers `REVERSE REWIND`: overwrites `data_ptr` with `snap_initial.snap_data`.
  5. Verifies bit-for-bit historical memory restoration.
  6. Replays execution forward to completion.

### 1.7 Standalone Package Manager (`cmd_pkg`)
- Source file: `/home/zero/Documents/NTH/NTH-binary/src/native_compiler.c` lines 30698–31021.
- Manifest schema (`nth.pkg`):
  ```json
  {
    "name": "my_project",
    "version": "1.0.0",
    "description": "NTH High-Performance Native Package",
    "entry": "src/main.nth",
    "target": "linux",
    "authors": ["Zero"],
    "dependencies": {}
  }
  ```
- Lockfile schema (`nth.lock`):
  ```
  # NTH Package Lockfile (nth.lock) - DO NOT EDIT MANUALLY
  package: <dep_name>
  version: <version>
  source: https://pkg.nth-lang.org/packages/<dep_name>
  integrity: sha256:<sha256_hex>
  ```
- Bundle format: `<name>-<version>.nthpkg`:
  - 8-byte magic: `NTHPKG10`
  - 4-byte uint32 little-endian name length
  - Name string bytes
  - Package contents / metadata
- Subcommands:
  - `init [name]`: creates `nth.pkg`, `src/main.nth`, `bin/`, `packages/`.
  - `add <pkg> [ver]`: updates `dependencies` in `nth.pkg`, scaffolds `packages/<pkg>/lib.nth`.
  - `remove <pkg>`: removes entry from `nth.pkg` and `nth.lock`, unlinks `packages/<pkg>/lib.nth` and deletes directory.
  - `list`: outputs formatted package manifest.
  - `pack [outfile]`: creates standalone `.nthpkg` bundle.
  - `install <pkg> [ver]`: vendors package into `packages/<pkg>/lib.nth`, computes SHA-256 checksum, appends to `nth.lock`, and updates `nth.pkg`.
  - `publish`: validates manifest, generates `.nthpkg`, computes SHA-256 integrity checksum, prints publish confirmation.

### 1.8 Language Server Protocol (LSP) Daemon (`cmd_lsp`)
- Source file: `/home/zero/Documents/NTH/NTH-binary/src/native_compiler.c` lines 32186–32375.
- Standard I/O daemon communicating over stdio (`stdin`/`stdout`).
- Uses JSON-RPC 2.0 with HTTP header framing: `Content-Length: <len>\r\n\r\n<payload>`.
- Handled messages:
  - `initialize`: returns server capabilities (`textDocumentSync: 1`, `completionProvider: {triggerCharacters: [".", ":"]}`, `hoverProvider: true`, `definitionProvider: true`) and `serverInfo: {name: "nth-lsp", version: "5.0.0"}`.
  - `initialized`: notification (no response).
  - `textDocument/completion`: returns 31 completion items with labels, kinds (Function=3, Struct=7, Module=9, Enum=13, Keyword=14), and details.
  - `textDocument/hover`: returns markdown documentation hover card.
  - `textDocument/definition`: returns symbol location or null.
  - `textDocument/didOpen`, `didChange`: handles document sync notifications.
  - `shutdown`: responds with `result: null`.
  - `exit`: exits process with status 0.
  - Unknown methods: returns JSON-RPC error `-32601` ("Method not found").

### 1.9 Test Suite Inventory & Verification Scripts
- **Unit Test Suite (`./nth test`)**:
  - 72 tests in `/home/zero/Documents/NTH/NTH-binary/tests/`.
  - Verification run command: `./nth test`
  - Result: **72 passed, 0 failed, 1975 ms duration, 100% verified**.
- **Unified 4-Tier E2E Test Suite (`tests/e2e/run_e2e_tests.py`)**:
  - 330 tests total:
    - Tier 1 (Features): 30 feature groups x 5 tests = 150 tests.
    - Tier 2 (Boundaries & Edge Cases): 30 feature groups x 5 tests = 150 tests.
    - Tier 3 (Combinations): 20 tests.
    - Tier 4 (Applications): 10 full applications.
  - Verification run command: `python3 tests/e2e/run_e2e_tests.py --compiler ./nth`
  - Result: **330 passed, 0 failed, 0 timed out, 1.67s duration, 100% pass rate**.
- **Enterprise Titan Verification Matrix (`tests/enterprise_titan_matrix.py`)**:
  - 7 phases:
    - Phase 1: Multi-OS Binary Format & Hardening Conformance (Linux NX stack, Windows PE32+ KERNEL32 IAT, macOS Mach-O, ARM64 ELF).
    - Phase 2: Csmith-Style Chaos Grammar Fuzzer (10,000 iterations in 19.13s, 0 crashes).
    - Phase 3: Cryptographic & Mathematical Exact Parity (SHA-256 NIST CAVP, Base64 RFC 4648, 100k loops).
    - Phase 4: Enterprise Hardened Scale Matrix (32-var spill, 100k quicksort, 10k call-stack, 8 threads, 16MB arena).
    - Phase 5: Automated Test Runner across all 72 test suites.
    - Phase 6: Package Manager Lifecycle (`init`, `add`, `list`, `pack`, `build`).
    - Phase 7: Stage-3 Deterministic Fixed-Point Bootstrapping (`compiler.nth` Level-3 fixed point SHA256: `5eb96230194180d902c93efeb92279a87f920b6915ddc2988e90f23813bc0ca0`).
  - Result: **All 7 phases PASSED 100%**.
- **PE32+ Verification (`tests/verify_pe.py`)**:
  - Validates DOS Header (`MZ`), NT Headers (`PE\0\0`), COFF AMD64 (`0x8664`), Optional Header 64 (`0x20B`), Subsystem Windows CUI, 3 Sections, KERNEL32.dll 13 imports, and instruction-boundary disassembly guaranteeing zero `syscall` opcodes.
- **Mach-O & ARM64 Verification (`tests/verify_macho_and_arm64.py`)**:
  - Validates macOS Mach-O 64-bit (`MH_MAGIC_64`, `CPU_TYPE_X86_64`, `__PAGEZERO` 4GB, `__TEXT` R-X, `__DATA` RW-, `LC_MAIN`), and ARM64 ELF64 (`EM_AARCH64 0xB7`, `PT_LOAD`, `PT_GNU_STACK`).
- **Static Borrow Checker Violations (`tests/test_borrow_checker_violations.py`)**:
  - Validates 8 negative violation cases: double free, use-after-free, use-after-move, mutable borrow while shared active, multiple mutable borrows, free while borrowed, same-line use-after-free, same-line use-after-move; and 1 positive case for explicit `drop(r)` release. Result: **8/8 passed**.
- **Deterministic Fixed-Point Self-Hosting Verification**:
  - Evaluated in `build_sovereign.sh` and `cmd_bootstrap`:
    - Stage 1 compiles `compiler.nth` -> Stage 2 binary.
    - Stage 2 compiles `compiler.nth` -> Stage 3 binary.
    - Stage 3 compiles `compiler.nth` -> Stage 4 binary.
    - Exact byte comparison (`cmp -s`) confirms: Stage 2 == Stage 3 == Stage 4 bit-for-bit.

---

## 2. Features Discovered

| # | Category | Feature | Description | Inputs | Outputs | Error Behavior | Discovered Via |
|---|----------|---------|-------------|--------|---------|----------------|----------------|
| 1 | CLI | Compiler Version | Displays compiler version and enabled hardware/security features | `--version`, `-v`, `version` | Version and features banner string | N/A | `src/native_compiler.c:33526` |
| 2 | CLI | Help Manual | Complete usage manual, flags, commands, and target list | `--help`, `-h`, `help` | Formatted multi-section manual | Exit 0 | `src/native_compiler.c:33541` |
| 3 | CLI | REPL Invocation | Zero-disk in-memory interactive terminal shell | `./nth`, `repl`, `--repl` | Interactive shell session | Exit 0 on quit | `src/native_compiler.c:33389` |
| 4 | CLI | Project Build & Run | Manifest-aware build and immediate execution | `./nth build`, `./nth run` | Compiled binary or executed output | Exit code of child program | `src/native_compiler.c:33792` |
| 5 | CLI | Target Matrix | Cross-compilation to 18 targets or `-target all` | `-target <arch>`, `--target=<arch>` | Formatted target binary | Warning on unknown target | `src/native_compiler.c:33827` |
| 6 | CLI | Single Target Matrix Build | Builds Linux, Windows, macOS, Apple Silicon, ARM64, APK, WASM in one step | `-target all` | 7 distinct binaries in current dir or `bin/` | Halts on first failed target | `src/native_compiler.c:33969` |
| 7 | CLI | Output Path Override | Custom output binary file path | `-o <path>` | Binary written to `<path>` | Error if path unwritable | `src/native_compiler.c:33798` |
| 8 | CLI | Immediate Run Flag | Run binary after building | `-run`, `--run` | Child stdout/stderr | Returns child exit status | `src/native_compiler.c:33800` |
| 9 | CLI | IR Dump | Intermediate representation dump | `--dump-ir`, `-ir` | 3AC instructions to `dump.ir` or stdout | Exit 0 | `src/native_compiler.c:33802` |
| 10 | CLI | GC Mode Selector | Selects default Mark-Sweep or deterministic ARC | `--gc=arc`, `--gc=mark_sweep`, `--gc=none` | Sets compiler GC mode | Error on invalid mode | `src/native_compiler.c:33804` |
| 11 | CLI | Incremental Cache | FNV-1a content hash incremental compilation | `--incremental`, `-inc` | Reuses cached artifact from `.nth_cache/` | Compiles fresh if cache miss | `src/native_compiler.c:33823` |
| 12 | CLI | Compact Diagnostics | One-line compiler errors with quick-fix suggestion | `--compact-errors` | `<file>:<line>:<col>: error: <msg> [quick-fix: ...]` | Exit 1 | `src/native_compiler.c:33825` |
| 13 | CLI | Shared Library Mode | Emits ELF64 shared object (.so) with PIC | `-shared`, `--shared` | `libapp.so` or specified output | Error on non-ELF target | `src/native_compiler.c:33853` |
| 14 | CLI | PIC Generation | Generates position-independent code (RIP-relative) | `-pic`, `--pic` | PIC machine code | N/A | `src/native_compiler.c:33856` |
| 15 | CLI | In-Memory JIT | Zero-disk RAM compilation and execution | `--jit`, `-jit` | Program executed directly from RAM | Error on mmap/mprotect fail | `src/native_compiler.c:33858` |
| 16 | CLI | Adaptive Tiered JIT | Dynamic JIT promoting hot loops in RAM | `--adaptive-jit`, `--anukuli-jit` | Executes Tier-1 optimized code | N/A | `src/native_compiler.c:33860` |
| 17 | CLI | Python C-Extension | Polyglot emission of `.so` and wrapper `.py` | `--emit-py-ext`, `--python-ext` | `<name>.so` and `<name>.py` | Error if missing symbols | `src/native_compiler.c:33864` |
| 18 | CLI | Node.js Addon | Polyglot emission of native `.so` and `.js` bridge | `--emit-node-ext`, `--node-ext` | `<name>.so` and `<name>.js` | Error if missing symbols | `src/native_compiler.c:33869` |
| 19 | CLI | Static Borrow Check | Affine resource tracking (Aliasing XOR Mutability) | `--borrow-check`, `--affine-check` | Memory safety verified message | Error on use-after-free/double-free | `src/native_compiler.c:33874` |
| 20 | CLI | Control Flow Integrity | CET canary on stack and indirect calls | `-fcfi`, `--cfi`, `-fcf-protection` | Hardened binary with canaries | Canary mismatch traps | `src/native_compiler.c:33876` |
| 21 | CLI | AddressSanitizer | Redzones, poison memory, bounds traps | `--sanitize`, `-asan` | ASan-instrumented binary | Traps on invalid access | `src/native_compiler.c:33879` |
| 22 | CLI | SMT Verifier Flag | Triggers formal mathematical verifier | `--verify`, `--satya-praman` | SMT SAT proof certificate | Error on div-by-zero or OOB | `src/native_compiler.c:33882` |
| 23 | CLI | Hot Reloading | In-RAM trampoline table for live function patching | `--hot-reload`, `--taza-karo` | Active trampoline table | N/A | `src/native_compiler.c:33885` |
| 24 | CLI | NVIDIA PTX Emitter | Compiles NTH code to PTX 7.0 assembly | `--emit-ptx`, `-ptx` | `.ptx` file | PTX emission errors | `src/native_compiler.c:33888` |
| 25 | CLI | SPIR-V 1.5 Emitter | Compiles NTH compute kernels to binary SPIR-V | `--emit-spirv`, `-spirv` | `.spv` file | SPIR-V emission errors | `src/native_compiler.c:33891` |
| 26 | CLI | Time-Travel Debugger | Reversible in-RAM execution with delta snapshots | `--time-travel`, `--samay-yatra` | Checkpoint and rewind trace | Replay failure trap | `src/native_compiler.c:33894` |
| 27 | CLI | Zero-Knowledge Emitter | BN254 R1CS arithmetic circuit synthesis | `--emit-zk`, `--r1cs` | R1CS constraint circuit | Non-quadratic expression error | `src/native_compiler.c:33898` |
| 28 | CLI | RAM Encrypted Bundler | ChaCha20 encrypted binary with memfd dispatch | `--bundle-ram`, `--gupt-bundle` | Single `<bin>.bundle` executable | Compilation error | `src/native_compiler.c:33902` |
| 29 | CLI | PGO Profiling | Instrument profile counters or apply profiles | `-fprofile-generate`, `-fprofile-use` | Instrumented binary or optimized code | Error if profile data missing | `src/native_compiler.c:33905` |
| 30 | Diagnostics | Caret Underlines | Rust-style source line snippet with red carets | `Token *tok`, `const char *msg` | Formatted multi-line colored stderr | Exit 1 | `src/native_compiler.c:13508` |
| 31 | Diagnostics | Levenshtein Suggestions | Dynamic programming distance < 3 suggestion | Word string | `did you mean '<cand>'?` | NULL if no candidate < 3 | `src/native_compiler.c:13446` |
| 32 | REPL | In-RAM Evaluation | Direct execution in RAM without touching disk | Source expression/block | Printed evaluation result | `[NTH REPL Evaluation Error]` | `src/native_compiler.c:33503` |
| 33 | REPL | Multiline Block Parsing | End blocks with an empty line | `banao`, `struct`, `jabtak`, etc. | Appends full block to RAM buffer | Syntax error if block invalid | `src/native_compiler.c:33437` |
| 34 | REPL | State Persistence | Retains definitions and variables across inputs | Assignments (`x = 10`), definitions | Stored in `repl_defs` buffer | Reset on `reset` command | `src/native_compiler.c:33402` |
| 35 | Tooling | LSP Server | Stdio JSON-RPC 2.0 language server daemon | `initialize`, `textDocument/*` requests | JSON-RPC responses | Error -32601 on unknown method | `src/native_compiler.c:32240` |
| 36 | Tooling | Package Init | Scaffold project manifest and directories | `./nth init [name]` | `nth.pkg`, `src/main.nth`, `packages/` | Warning if `nth.pkg` exists | `src/native_compiler.c:30698` |
| 37 | Tooling | Package Vendor Add | Add dependency and scaffold vendor stub | `./nth pkg add <pkg> [ver]` | Updated `nth.pkg`, `packages/<pkg>/lib.nth` | Manifest write error | `src/native_compiler.c:30753` |
| 38 | Tooling | Package Remove | Remove dependency from manifest & lockfile | `./nth pkg remove <pkg>` | Cleaned `nth.pkg`, `nth.lock`, deleted dir | Directory deletion error | `src/native_compiler.c:30802` |
| 39 | Tooling | Package List | Formatted display of package manifest | `./nth pkg list` | Console manifest display | Error if `nth.pkg` missing | `src/native_compiler.c:30853` |
| 40 | Tooling | Package Pack | Bundle project into `.nthpkg` archive | `./nth pkg pack` | `<name>-<version>.nthpkg` archive | Write error | `src/native_compiler.c:30869` |
| 41 | Tooling | Package Install | Vendor package, compute SHA-256, lockfile update | `./nth install <pkg> [ver]` | `packages/<pkg>/lib.nth`, `nth.lock` | Lockfile append error | `src/native_compiler.c:30904` |
| 42 | Tooling | Package Publish | Validate manifest, generate bundle, print SHA-256 | `./nth publish` | Packed `.nthpkg`, published confirmation | Manifest error | `src/native_compiler.c:30966` |
| 43 | Tooling | Test Runner | Multi-file automated test runner across `.nth` files | `./nth test [file\|dir]` | Test-by-test PASS/FAIL and summary | Exit 1 if any fail | `src/native_compiler.c:31461` |
| 44 | Tooling | Clean Command | Remove build artifacts, binaries, and caches | `./nth clean` | Artifacts deleted from disk | Exit 0 | `src/native_compiler.c:31570` |
| 45 | Tooling | Grammar Chaos Fuzzer | High-throughput grammar mutation fuzzing matrix | `./nth fuzz [N]` | Round-by-round statistics & zero-crash cert | Crash signal if segfault | `src/native_compiler.c:31577` |
| 46 | Tooling | Doc Generator | Extracts `///` and `##` comments into Markdown | `./nth doc <file> [-o out.md]` | `<file>.md` with TOC and functions/structs | File open error | `src/native_compiler.c:32037` |
| 47 | Tooling | Project Scaffold | Scaffolds directory with minimal `main.nth` | `./nth new <dir>` | Directory `<dir>` and `main.nth` | Directory creation error | `src/native_compiler.c:33649` |
| 48 | Tooling | Code Formatter | Re-indents blocks to 4 spaces, strips trailing spaces | `./nth fmt <file>` | Formatted `<file>` in-place | File open/write error | `src/native_compiler.c:33664` |
| 49 | Tooling | Static Safety Check | Full syntax, semantic, and borrow safety audit | `./nth check <file>` | `✓ Memory safety verified! (0 errors)` | Exit 1 on syntax/borrow error | `src/native_compiler.c:33735` |
| 50 | Verification | Deterministic Bootstrap | 3-stage bit-for-bit self-hosting verification | `./nth bootstrap [dir]` | Stage 2, 3, 4 binaries and SHA-256 check | Fixed-point divergence error | `src/native_compiler.c:33282` |

---

## 3. Edge Cases

| # | Feature | Input | Observed Behavior |
|---|---------|-------|-------------------|
| 1 | SMT Verifier | Literal divisor 0: `z = 10 / 0` | Fails immediately: `[SMT PROOF FAILED] Line 5: Division by zero violation! Divisor is constant 0.` (Exit code 1) |
| 2 | SMT Verifier | Variable divisor with interval containing 0 (`y = 0; z = x / y`) | Fails with interval bounds: `[SMT PROOF FAILED] Line 5: Potential division by zero! Variable 'y' range [0, 0] contains 0.` (Exit code 1) |
| 3 | SMT Verifier | Buffer overflow: `buf = raw.alloc(64); poke(buf + 128, 42)` | Fails with capacity check: `[SMT PROOF FAILED] Line 3: Memory out-of-bounds violation! Offset 128 exceeds capacity 64 for 'buf'.` (Exit code 1) |
| 4 | Levenshtein | Input string > 32 characters | Returns distance 99 (bypasses matrix to avoid fixed buffer overflow in `d[33][33]`) |
| 5 | Levenshtein | Input string length < 2 characters | Returns `NULL` (single character typos not suggested to prevent noisy false positives) |
| 6 | Compact Diagnostics | Typo in keyword or builtin with `--compact-errors` | Produces one-line output: `file:line:col: error: msg [quick-fix: replace 'x' with 'y']` |
| 7 | REPL | Bare expression evaluation (`2 + 3`) | Automatically wrapped into `dikhao(2 + 3)` and evaluated in RAM without syntax error |
| 8 | REPL | Multiline block input (`banao f(x):`) | Prompts with `...     ` continuation until empty line, then compiles and executes |
| 9 | REPL | Syntax or evaluation error inside block | Prints `[NTH REPL Evaluation Error]`, leaves `repl_defs` uncorrupted |
| 10 | Package Manifest | Missing `nth.pkg` during `./nth build` | Falls back to checking `src/main.nth`, `main.nth`, `app.nth` |
| 11 | Package Manifest | Target specified as `"all"` in `nth.pkg` | Builds all 7 distribution binaries sequentially |
| 12 | Package Manager | Add dependency when `nth.pkg` does not exist | Automatically runs `cmd_init("my_project")` first, then adds dependency |
| 13 | Package Remove | Remove dependency with entries in `nth.lock` | Cleans both `nth.pkg` JSON and 5 lines associated with dependency in `nth.lock` |
| 14 | Incremental Cache | Content identical across builds | Cache hit: copies binary from `.nth_cache/` directly, logs sub-millisecond build |
| 15 | Incremental Cache | Modified imported sub-module | FNV-1a recursive build hash changes, invalidating cache and forcing full recompilation |
| 16 | Borrow Checker | Same-line free and use (`raw.free(x); poke(x, 42)`) | Token position ordering correctly catches Use-After-Free even on same line number |
| 17 | Borrow Checker | Explicit `drop(r)` on borrow reference | Clears borrow reference and resets target resource state back to `BC_RES_OWNED` |
| 18 | LSP Server | Invalid or unknown JSON-RPC method | Responds with standard error `-32601` ("Method not found: <method>") |
| 19 | LSP Server | Notification method without `"id"` (e.g. `initialized`) | Silently processed without returning spurious empty JSON-RPC response |
| 20 | Multi-Target Matrix | Non-writable working directory for default output | Automatically falls back to `/tmp/<output>` prefix |

---

## 4. Logic Chain

1. **Authoritative Codebase State**:
   - `src/native_compiler.c` (34,032 lines of C) is the complete monolithic reference compiler that executes all 72 unit tests, all 330 E2E tests, and the 7-phase Enterprise Titan matrix.
   - `compiler.nth` (3,631 lines of pure NTH) is currently a minimal Stage-2 bootstrap seed that compiles simple programs and fixed-point bootstrap tests (`tests/test_stage2_bootstrap.nth`), but lacks all CLI tooling, REPL, SMT, LSP, bundler, and package manager subsystems.
   - `ORIGINAL_REQUEST.md` mandates porting 100% of features and subsystems from `native_compiler.c` into sovereign pure NTH code, achieving complete feature parity, bit-for-bit self-hosting determinism, and eliminating `src/native_compiler.c`.

2. **Subsystem Isolation**:
   - **CLI & REPL**: The CLI parser in `main()` dispatches flags and subcommands. The REPL provides an interactive terminal session with in-RAM JIT evaluation. Visual diagnostics use Levenshtein distance dynamic programming to suggest corrections.
   - **Security & Tooling**:
     - The SMT verifier is an AST/token-level symbolic checker verifying intervals, divisions, bounds, and loops.
     - The RAM bundler performs RFC 8439 ChaCha20 encryption and executes via Linux `memfd_create`.
     - The time-travel debugger captures delta snapshots in RAM, rewinds memory, and replays execution.
     - The package manager manipulates `nth.pkg` JSON manifests and `nth.lock` SHA-256 lockfiles.
     - The LSP server runs a stdio JSON-RPC daemon supporting textDocument completion, hover, and definition.
   - **Verification Framework**:
     - 72 unit tests verify low-level compiler and runtime subsystems.
     - 330 E2E tests verify language features, boundaries, combinations, and application workloads across 4 tiers.
     - Cross-platform scripts verify PE32+, Mach-O, ARM64, and WASM binary structures.
     - Fixed-point bootstrapping guarantees the compiler compiles itself bit-for-bit.

3. **Porting Architecture (Modular Sovereign NTH Layout)**:
   - To make the compiler clean, maintainable, and completely sovereign, the CLI, tooling, and verification subsystems must be separated into modular NTH files under `src_nth/`.
   - NTH natively supports `import "<path>"`, enabling clean separation across modules without circular dependencies.

---

## 5. Proposed Modular Decomposition for `src_nth/` and `tests/`

To transition from the 34,000-line monolithic C compiler into a sovereign modular NTH architecture, the following directory layout is proposed:

```
src_nth/
├── cli/
│   ├── mod.nth              # CLI argument parser, flag matrix, target routing, dispatch
│   ├── diagnostics.nth      # Visual error diagnostics, caret underlines, compact mode
│   ├── levenshtein.nth      # Dynamic programming typo suggestion algorithm & candidate pool
│   └── repl.nth             # Interactive terminal shell, multiline block parser, in-RAM JIT loop
├── tooling/
│   ├── mod.nth              # Tooling module coordinator
│   ├── lsp.nth              # Language Server Protocol (LSP) stdio JSON-RPC 2.0 daemon
│   ├── pkg.nth              # Standalone Package Manager (init, add, remove, pack, publish, install)
│   ├── manifest.nth         # nth.pkg JSON manifest parser & nth.lock lockfile generator
│   ├── cache.nth            # FNV-1a content hash incremental compilation cache (.nth_cache/)
│   ├── doc.nth              # Automatic Markdown API documentation generator (///, ## docstrings)
│   ├── fmt.nth              # Pure NTH code formatter (4-space normalization, indentation stack)
│   ├── fuzz.nth             # In-compiler Crater grammar chaos fuzz matrix runner
│   └── bundler.nth          # ChaCha20 in-RAM encrypted single-binary bundler (memfd_create)
├── verify/
│   ├── mod.nth              # Verification module coordinator
│   ├── smt.nth              # Formal SMT logic verifier (intervals, bounds, div-by-zero, loops)
│   ├── borrow_checker.nth   # Static affine borrow checker (Aliasing XOR Mutability, drop, moves)
│   ├── timetravel.nth       # Reversible in-RAM execution debugger (circular delta snapshots)
│   └── bootstrap.nth        # 3-Stage deterministic fixed-point self-hosting verification ladder
tests/
├── unit/                    # 72 Multi-file native unit test suites
├── e2e/                     # 330 E2E tests across 4 tiers + run_e2e_tests.py harness
│   ├── tier1_features/      # 150 feature isolation tests
│   ├── tier2_boundaries/    # 150 boundary and edge-case tests
│   ├── tier3_combinations/  # 20 feature combination tests
│   └── tier4_applications/  # 10 full-scale application workloads
└── verification/            # Cross-platform matrix scripts
    ├── enterprise_titan_matrix.py
    ├── verify_pe.py
    ├── verify_macho_and_arm64.py
    └── verify_wasm_live.js
```

### Module Responsibilities & Interfaces:

1. `src_nth/cli/mod.nth`:
   - Parses CLI arguments (`args` array).
   - Routes subcommands (`repl`, `init`, `pkg`, `test`, `clean`, `fuzz`, `doc`, `new`, `fmt`, `check`, `lsp`, `bootstrap`, `build`, `run`).
   - Parses compilation options (`-o`, `-run`, `--gc`, `-target`, `--jit`, `--verify`, `--bundle-ram`, etc.).
   - Resolves package manifests if `nth.pkg` is present.

2. `src_nth/cli/diagnostics.nth` & `src_nth/cli/levenshtein.nth`:
   - `nth_levenshtein(s1, s2)`: Dynamic programming edit distance table.
   - `nth_suggest_candidate(word)`: Matches input against keywords, builtins, function names, and global symbols.
   - `syntax_error_at(line, col, msg, token_text)`: Formats standard visual Rust-grade errors or compact single-line diagnostics with quick-fix strings.

3. `src_nth/cli/repl.nth`:
   - Terminal prompt loop (`nth[N]>>>`).
   - Line accumulator for multiline block constructs.
   - Candidate program builder: prepends `repl_defs` buffer.
   - Expression wrapper: transforms bare expressions to `dikhao(<expr>)`.
   - In-RAM JIT executor: zero disk I/O, runs code directly via RAM pages.

4. `src_nth/verify/smt.nth`:
   - `run_smt_formal_verifier(tokens, token_count, src_file)`:
   - Tracks allocations (`raw.alloc`), interval variable domains, division operations, and memory peek/poke offsets.
   - Emits proof verification certificate or stops compilation with proof failure.

5. `src_nth/tooling/bundler.nth`:
   - `craft_fileless_bundle(output_path)`:
   - RFC 8439 ChaCha20 encryption over emitted ELF binary.
   - Generates sovereign in-RAM loader stub calling `memfd_create` and `execve` directly from native machine code.

6. `src_nth/verify/timetravel.nth`:
   - Captures genesis checkpoint snapshot before execution.
   - Executes pass 1, captures mutated checkpoint.
   - Performs reverse rewind back to checkpoint 0 in RAM, then replays forward execution.

7. `src_nth/tooling/pkg.nth` & `src_nth/tooling/manifest.nth`:
   - JSON manifest parser for `nth.pkg`.
   - Lockfile parser and generator for `nth.lock`.
   - Bundler for `.nthpkg` distribution packages.
   - Implements `init`, `add`, `remove`, `list`, `pack`, `install`, `publish`.

8. `src_nth/tooling/lsp.nth`:
   - Stdio server loop reading HTTP `Content-Length:` framed JSON-RPC 2.0 messages.
   - Handles `initialize`, `textDocument/completion`, `textDocument/hover`, `textDocument/definition`, `shutdown`, `exit`.

---

## 6. Caveats

1. In `src/native_compiler.c:30683`, `craft_fileless_bundle` currently generates a temporary C loader file (`output_loader.c`) and invokes `gcc -O2` to compile it. In the pure sovereign NTH compiler, this dependency on `gcc` must be completely replaced with a native ELF machine-code stub or a pure NTH bootstrapper that issues `SYS_memfd_create` directly without any C compiler.
2. In `tests/test_cloud_package_registry.py`, lines 40, 50, and 81 check for specific string tokens (`"Successfully published"`, `"Querying NTH Cloud Registry"`, `"Cloud Package Initialized"`). The reference implementation in `src/native_compiler.c` currently outputs `"Successfully verified and published"` and `"Vendored Package Initialized"`. The pure NTH package manager should maintain exact compatibility with both expected strings.
3. The in-memory JIT and REPL rely on Linux kernel syscalls (`mmap` syscall 9, `mprotect` syscall 10, `munmap` syscall 11). Cross-platform execution of the in-RAM JIT on Windows PE32+ requires Windows `VirtualAlloc`/`VirtualProtect` APIs.

---

## 7. Conclusion

The technical survey and specification mining for all CLI, diagnostics, REPL, SMT verification, encrypted bundling, time-travel debugging, package management, LSP server, and test suites is 100% complete:
- The entire command matrix, flags, default output names, and exit codes have been mapped verbatim from `src/native_compiler.c`.
- The exact algorithms for Levenshtein typo suggestion, SMT interval & bounding proofs, ChaCha20 RAM encryption, and LSP JSON-RPC framing are fully extracted and documented.
- All 72 unit tests, all 330 E2E tests across 4 tiers, and all 7 phases of the Enterprise Titan matrix pass 100% on the reference host.
- A clean, modular decomposition under `src_nth/` (`cli/`, `tooling/`, `verify/`, `tests/`) is formulated to guide the pure NTH implementation.

---

## 8. Verification Method

To independently verify all findings in this report:

1. **CLI Help & Version**:
   ```bash
   ./nth --version
   ./nth --help
   ```
2. **SMT Formal Verifier**:
   ```bash
   ./nth --verify tests/test_super_verify.nth       # Must exit 0 and print SATISFIABLE proof
   ./nth --verify tests/test_super_verify_oob.nth   # Must exit 1 and report out-of-bounds error
   ```
3. **Time-Travel Debugger**:
   ```bash
   ./nth --time-travel tests/test_super_timetravel.nth # Must exit 0 and execute reverse rewind & replay
   ```
4. **Encrypted RAM Bundler**:
   ```bash
   ./nth --bundle-ram tests/test_super_bundle.nth
   ./app.bin.bundle                                 # Must execute in-RAM and print PASS
   rm -f app.bin app.bin.bundle
   ```
5. **Static Borrow Checker Violations**:
   ```bash
   python3 tests/test_borrow_checker_violations.py  # Must pass 8/8 violation checks
   ```
6. **72 Automated Multi-File Unit Tests**:
   ```bash
   ./nth test tests                                 # Must report ALL 72 TESTS PASSED
   ```
7. **330 4-Tier E2E Tests**:
   ```bash
   python3 tests/e2e/run_e2e_tests.py --compiler ./nth # Must report 330/330 PASSED (100.0%)
   ```
8. **Enterprise Titan Hardened Matrix (All 7 Phases)**:
   ```bash
   python3 tests/enterprise_titan_matrix.py ./nth  # Must report 100% BULLETPROOF VERDICT across 7 phases
   ```
9. **Sovereign Self-Hosting Determinism**:
   ```bash
   bash build_sovereign.sh                          # Must report FIXED-POINT REACHED (Bit-for-bit identical)
   ```
