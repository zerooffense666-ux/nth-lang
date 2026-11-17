# Comprehensive Specification & Architectural Gap Report: Optimizer CSE, Tooling (LSP & DWARF), Silicon Physical Engine & Escape Analysis

**Date:** 2026-11-12  
**Target System:** NTH Native Compiler (`nth`)  
**Scope:** Requirements R4 (Optimizer CSE & Compiler Tooling: LSP & DWARF) and R7 (Silicon-Ceiling Physical Engine & Zero-Anxiety Escape Analysis)  
**Author:** spec_miner_survey_2  

---

## Executive Summary

This specification and architectural gap report provides a rigorous, code-level analysis of the NTH compiler codebase (`src/native_compiler.c`, `src/nth_ir.h`, and `tests/`) regarding:
1. **Target-Independent Intermediate Representation (NTH-IR) & Multi-Pass Optimizer**
2. **Common Subexpression Elimination (CSE)**
3. **Compiler CLI Driver & Language Server Protocol (LSP) Server (Stdio JSON-RPC 2.0)**
4. **ELF64/PE/Mach-O Binary Emission & DWARF Debug Information for GDB**
5. **Machine Code Lowering: Hardware Branchless Execution (`cmov` on x86_64, `cset`/`csel` on ARM64)**
6. **Struct Layout, 64-Byte Cache-Line Alignment (`align(64)`), and L1/L2 Hardware Prefetch Hints**
7. **`hardware.*` Direct Silicon Intrinsics Namespace**
8. **Compile-Time Escape Analysis (Stack Allocation vs Deterministic ARC Routing)**

Every section documents exact observed file paths, line numbers, data structures, current implementation status, architectural gaps, and detailed engineering specifications for zero-external-dependency implementation.

---

## 1. NTH Intermediate Representation (NTH-IR) & Optimizer Pipeline

### 1.1 Architecture & Data Structures (`src/nth_ir.h`)

NTH features a strongly-typed, target-independent 3-Address Code (3AC) intermediate language defined in `src/nth_ir.h`:

- **Opcode Enumeration (`NthIROp`, lines 17–131):**
  Includes special instructions (`IR_NOP`, `IR_LABEL`, `IR_COMMENT`), constants (`IR_CONST_INT`, `IR_CONST_FLOAT`, `IR_CONST_STR`), variable operations (`IR_MOV`, `IR_LOAD_VAR`, `IR_STORE_VAR`, `IR_ADDR_OF`), raw memory access (`IR_LOAD_MEM8/16/32/64`, `IR_STORE_MEM8/16/32/64`), 64-bit integer arithmetic (`IR_ADD`, `IR_SUB`, `IR_MUL`, `IR_DIV`, `IR_MOD`, `IR_NEG`), bitwise ops (`IR_AND`, `IR_OR`, `IR_XOR`, `IR_SHL`, `IR_SHR`, `IR_URSHIFT`, `IR_NOT`), comparisons (`IR_CMP_EQ/NE/LT/LE/GT/GE`), control flow (`IR_JUMP`, `IR_JUMP_IF`, `IR_JUMP_IF_NOT`, `IR_CALL`, `IR_CALL_PTR`, `IR_RET`, `IR_FUNC_BEGIN`, `IR_FUNC_END`), OS runtime primitives (`IR_SYSCALL`, `IR_OS_ALLOC`, `IR_OS_FREE`, `IR_PANIC`), and hardware/runtime accelerators (`IR_SIMD_*`, `IR_AES_BLOCK`, `IR_GUI_*`, `IR_NET_*`, `IR_EPOLL_*`, `IR_FILE_*`, `IR_RAW_*`, `IR_ARENA_*`).

- **3AC Instruction Record (`NthIRInst`, lines 136–148):**
  ```c
  typedef struct {
      NthIROp op;
      int dest;                               /* Virtual register ID (%v0, %v1...) or -1 */
      int src1;                               /* Source virtual register 1 or -1 */
      int src2;                               /* Source virtual register 2 or -1 */
      int args[NTH_IR_MAX_ARGS];              /* Argument vreg list for IR_CALL/IR_SYSCALL */
      int64_t imm;                            /* 64-bit integer constant / immediate */
      double float_imm;                       /* 64-bit float constant */
      char label[256];                        /* Target label or function/symbol name */
      char comment[256];                      /* Visual annotation */
      char param_names[NTH_IR_MAX_ARGS][64];  /* Param names for IR_FUNC_BEGIN */
      int line;                               /* Original source line number */
  } NthIRInst;
  ```

- **Program Container (`NthIRProgram`, lines 151–159):**
  Dynamic instruction array `NthIRInst *insts`, virtual register counter `next_vreg`, label counter `next_label_id`.

### 1.2 Current Optimizer Passes (`src/nth_ir.h:540–792`)

`nth_ir_optimize(NthIRProgram *p)` runs up to 16 iterations of a fixed-point optimization loop until `pass_opts == 0`:
1. **Definition & Use Tracking (`nth_ir_mark_uses`, lines 507–529):**
   Scans instruction array, counts register uses `use_cnt[v]`, records single definition site `def_idx[v]` and definition count `def_cnt[v]`.
2. **Pass A — Copy Propagation (lines 571–612):**
   Follows single-definition `IR_MOV` chains (up to 8 hops) and rewrites `src1`, `src2`, and `args[k]` to the root register.
3. **Pass A — Unary Constant Folding (lines 614–625):**
   Folds `IR_NEG` and `IR_NOT` on constant inputs (`IR_CONST_INT`).
4. **Pass A — Binary Constant Folding & Algebraic Identities (lines 627–713):**
   - Constant folding for all arithmetic/bitwise/comparison operators when both inputs are known constants.
   - Self-identities (`src1 == src2`): `x - x -> 0`, `x ^ x -> 0`, `x == x -> 1`, `x & x -> x`, `x | x -> x`.
   - Identity & Zero Annihilators: `x + 0 -> x`, `x * 1 -> x`, `x * 0 -> 0`, `x & 0 -> 0`.
5. **Pass A — Strength Reduction (lines 715–740):**
   Rewrites multiplications by powers of 2 into `IR_SHL` or `IR_ADD` (`* 2 -> x + x`).
6. **Pass A — Constant Branch Folding (lines 742–757):**
   Rewrites `IR_JUMP_IF` / `IR_JUMP_IF_NOT` on constant predicate into unconditional `IR_JUMP` or `IR_NOP`.
7. **Pass B — Dead Code Elimination (lines 760–772):**
   Sets pure instructions (`nth_ir_is_pure_dce(it)`) whose result has `use_cnt[it->dest] == 0` to `IR_NOP`.
8. **Compaction (lines 779–786):**
   Slides non-NOP instructions into contiguous storage to eliminate dead slots.

### 1.3 Architectural Gap: Absence of Common Subexpression Elimination (CSE)

**Empirical Verification:**
Compiling the following code with `./nth test.nth --dump-ir`:
```nth
a = 10
b = 20
x = (a + b) * (a + b)
print(x)
```
Emits:
```
    %v0  = const_int    10
           store_var    %v0 @a
    %v1  = const_int    20
           store_var    %v1 @b
    %v2  = load_var     @a
    %v3  = load_var     @b
    %v4  = add          %v2, %v3
    %v5  = load_var     @a
    %v6  = load_var     @b
    %v7  = add          %v5, %v6
    %v8  = mul          %v4, %v7
           store_var    %v8 @x
```
**Defect:** Both loads of `@a` and `@b` (`%v5`, `%v6`) and the redundant addition (`%v7 = add %v5, %v6`) remain completely unoptimized.

---

## 2. Specification: Common Subexpression Elimination (CSE)

### 2.1 Pure Computations vs. Side-Effecting Operations

To guarantee safety, the CSE engine must categorize all IR operations into **Pure (CSE-eligible)** vs. **Impure (CSE-ineligible / barriers)**:

| Category | Opcodes | CSE Eligible? | Commutative? | Invalidation Triggers |
|---|---|---|---|---|
| **Pure Binary Arithmetic** | `IR_ADD`, `IR_SUB`, `IR_MUL`, `IR_DIV`, `IR_MOD` | YES (Division safe if divisor != 0 or operands identical) | ADD, MUL: YES; SUB, DIV, MOD: NO | None |
| **Pure Bitwise Operations** | `IR_AND`, `IR_OR`, `IR_XOR`, `IR_SHL`, `IR_SHR`, `IR_URSHIFT` | YES | AND, OR, XOR: YES; SHL, SHR, URSHIFT: NO | None |
| **Pure Relational Comparisons** | `IR_CMP_EQ`, `IR_CMP_NE`, `IR_CMP_LT`, `IR_CMP_LE`, `IR_CMP_GT`, `IR_CMP_GE` | YES | EQ, NE: YES; LT, LE, GT, GE: NO | None |
| **Pure Unary Operations** | `IR_NEG`, `IR_NOT` | YES | N/A (Unary) | None |
| **Pure Immediate / Address** | `IR_CONST_INT`, `IR_CONST_FLOAT`, `IR_CONST_STR`, `IR_ADDR_OF` | YES | N/A | None |
| **Variable Loads (`IR_LOAD_VAR`)** | `IR_LOAD_VAR @sym` | YES (within basic block) | N/A | Any `IR_STORE_VAR` to `@sym` invalidates `@sym`. Any `IR_CALL` or `IR_SYSCALL` invalidates global symbols. |
| **Memory Loads (`IR_LOAD_MEM*`)** | `IR_LOAD_MEM8..64 *(src1 + imm)` | CONDITIONAL (within basic block) | N/A | Any `IR_STORE_MEM*`, `IR_CALL`, `IR_SYSCALL`, or volatile raw access clobbers memory cache. |
| **Volatile / Hardware Reads** | `hardware.peek_raw`, `peeks32`, `IR_TIME_NOW` | **STRICTLY NO** | N/A | Must execute every time (MMIO / volatile semantics). |
| **Side-Effecting Operations** | `IR_CALL`, `IR_CALL_PTR`, `IR_SYSCALL`, `IR_STORE_VAR`, `IR_STORE_MEM*`, `IR_OS_ALLOC`, `IR_OS_FREE`, `IR_RAW_*`, `IR_ARENA_*`, `IR_FILE_*`, `IR_NET_*`, `IR_GUI_*`, `IR_EPOLL_*`, `IR_PANIC`, `IR_YIELD`, `IR_AWAIT` | **STRICTLY NO** (Acts as optimization barrier) | N/A | Mutates state or produces side effects. |

### 2.2 Basic Block Boundaries & Flow Sensitivity

CSE must operate within **Extended Basic Blocks (EBB)** or strictly within **Local Basic Blocks**:
- **Block Starters:** `IR_LABEL`, `IR_FUNC_BEGIN`. Any label clears the active CSE expression table (prevents hoisting expressions across join points or loop backedges, as verified in `t2_f13_branch_boundary.nth` and `test_comb20_optimizer_cse_loop_mutation.nth`).
- **Block Terminators:** `IR_JUMP`, `IR_JUMP_IF`, `IR_JUMP_IF_NOT`, `IR_RET`, `IR_FUNC_END`, `IR_PANIC`.

### 2.3 CSE Implementation Mechanism in `nth_ir_optimize`

Within `nth_ir_optimize`, add **Pass C (Local Value Numbering / CSE)**:
1. Maintain an active expression table `NthCSEEntry table[256]` with:
   - `op`, `src1`, `src2`, `imm`, `char label[64]`, `int dest_vreg`.
2. Maintain an active variable cache `NthVarLoad var_cache[64]` with:
   - `char name[64]`, `int dest_vreg`.
3. When processing an instruction `it` at index `i`:
   - If `it->op == IR_LOAD_VAR`:
     - Check if `it->label` exists in `var_cache`. If found with vreg `existing_v`, replace `it->op = IR_MOV; it->src1 = existing_v; pass_opts++;`.
     - Else add `(it->label, it->dest)` to `var_cache`.
   - If `it->op == IR_STORE_VAR`:
     - Invalidate any entry in `var_cache` matching `it->label`.
   - If `it->op == IR_CALL || it->op == IR_SYSCALL`:
     - Clear all global variable entries from `var_cache` and clear memory expression entries.
   - If `nth_ir_is_binary_pure(it->op)`:
     - Canonicalize operands for commutative ops: `if (is_commutative && src1 > src2) { swap(src1, src2); }`.
     - Search `table` for matching `(op, src1, src2)`.
     - If match found with `match_vreg`:
       - Rewrite current instruction: `it->op = IR_MOV; it->src1 = match_vreg; it->src2 = -1; pass_opts++;`.
     - Else add `(op, src1, src2, it->dest)` to `table`.
4. Because `nth_ir_optimize` runs iteratively, turning redundant instructions into `IR_MOV` allows the existing **Copy Propagation Pass** to propagate the original register into all downstream uses, after which the **Dead Code Elimination Pass** removes the dead `IR_MOV` entirely!

---

## 3. Specification: Language Server Protocol (LSP) Server

### 3.1 Current Compiler CLI Driver (`src/native_compiler.c:27441–27761`)

Currently supported CLI options:
- `./nth`: Launches interactive terminal REPL.
- `./nth <file.nth> [-o out] [-run]`: Compiles and optionally runs binary.
- `./nth --dump-ir`: Dumps 3AC IR to stdout.
- `./nth check <file.nth>`: Syntax and semantic validation.
- `./nth fmt <file.nth>`: Formats source indentation.
- `./nth new <dir>`: Scaffolds new project.
- `./nth init`, `pkg add/remove/list/pack`, `test`, `clean`, `fuzz`.
- `-target <arch>`: Cross-compilation target.
- `--gc=arc|mark_sweep|none`: GC mode selection.

**Architectural Gap:** `--lsp` (or `./nth lsp`) is not recognized in `main()`, causing the driver to treat `--lsp` as a source filename and attempt to open it.

### 3.2 LSP Stdio Mode Architecture (`JSON-RPC 2.0`)

When `./nth --lsp` or `./nth lsp` is invoked:
1. Set `stdin` and `stdout` to binary unbuffered mode (`setvbuf(stdout, NULL, _IONBF, 0)`).
2. Enter the event-driven JSON-RPC message processing loop.
3. Message Framing: Read HTTP-style headers:
   `Content-Length: <N>\r\n\r\n<N bytes of JSON payload>`.

### 3.3 Protocol Method Specifications

```
                          Client (VS Code / IDE)               NTH LSP Server (stdio)
                                   |                                     |
                                   |--- initialize --------------------->|
                                   |<-- InitializeResult ----------------|
                                   |--- initialized notification ------->|
                                   |                                     |
                                   |--- textDocument/didOpen ----------->|
                                   |<-- textDocument/publishDiagnostics -|
                                   |                                     |
                                   |--- textDocument/completion -------->|
                                   |<-- CompletionList ------------------|
                                   |                                     |
                                   |--- textDocument/hover ------------->|
                                   |<-- Hover (markdown) ----------------|
                                   |                                     |
                                   |--- textDocument/definition -------->|
                                   |<-- Location {uri, range} -----------|
                                   |                                     |
                                   |--- shutdown ----------------------->|
                                   |<-- result: null --------------------|
                                   |--- exit --------------------------->|
```

1. **`initialize` (id: number/string):**
   Response:
   ```json
   {
     "jsonrpc": "2.0",
     "id": 1,
     "result": {
       "capabilities": {
         "textDocumentSync": 1,
         "completionProvider": { "triggerCharacters": [".", ":"] },
         "hoverProvider": true,
         "definitionProvider": true
       },
       "serverInfo": { "name": "nth-lsp", "version": "5.0.0" }
     }
   }
   ```
2. **`initialized`:** Notification, no response required.
3. **`textDocument/didOpen` and `textDocument/didChange`:**
   Updates in-memory file buffer. Runs `tokenize_buffer` and `parse_check_buffer`.
   Publishes `textDocument/publishDiagnostics`:
   ```json
   {
     "jsonrpc": "2.0",
     "method": "textDocument/publishDiagnostics",
     "params": {
       "uri": "file:///path/to/file.nth",
       "diagnostics": [
         {
           "range": { "start": { "line": 4, "character": 8 }, "end": { "line": 4, "character": 12 } },
           "severity": 1,
           "message": "Undefined variable 'foo'"
         }
       ]
     }
   }
   ```
4. **`textDocument/completion`:**
   Returns keywords (`mk`, `banao`, `give`, `if`, `agar`, `while`, `struct`, `yield`, `async`, `await`, etc.), built-in namespaces (`net`, `gui`, `crypto`, `math`, `hardware`, `mmap`, `simd`), and when following `hardware.` returns `rdtsc`, `cpuid`, `fence`, `pause`, `stream_write`, `peek_raw`, `poke_raw`.
5. **`textDocument/hover`:**
   Returns type information, function parameter signatures, and documentation markdown.
6. **`textDocument/definition`:**
   Scans `FunctionDef` table and `struct_defs` table for identifier at cursor; returns `Location { "uri": "...", "range": { ... } }`.
7. **`shutdown` & `exit`:**
   Responds with `result: null` and exits cleanly with code 0.
8. **Error Handling:**
   Unknown methods return standard JSON-RPC error `-32601` (`Method not found`). Malformed headers or payloads return `-32700` (`Parse error`).

---

## 4. Specification: Binary Emission & DWARF Debug Information for GDB

### 4.1 Current Binary Emission Status (`src/native_compiler.c:23317–23480`)

Currently in `craft_elf64`:
- Program Headers: PT_LOAD (.text), PT_LOAD (.data), PT_GNU_STACK (NX-stack).
- **Section Headers (`e_shoff`, `e_shnum`, `e_shstrndx`):** Explicitly set to **ZERO**.
- Verification with `readelf -S`: `There are no sections in this file.`
- Verification with `objdump -t`: `SYMBOL TABLE: no symbols`.

### 4.2 Standard DWARF & ELF Layout Architecture

To allow GDB to resolve symbols, break by source line, list source code, print variables, and inspect stack backtraces, debug-enabled compilation (`-g` flag) must emit an **ELF Section Header Table** and **DWARF 4 Debug Sections**:

```
+-------------------------------------------------------------+
| ELF64 Header (e_phoff = 64, e_shoff = <sh_offset>, e_shnum) |
+-------------------------------------------------------------+
| Program Headers: PT_LOAD (.text), PT_LOAD (.data), PT_STACK |
+-------------------------------------------------------------+
| .text (Executable Machine Code)                             |
+-------------------------------------------------------------+
| .data (Global Data, Constants, String Pool)                 |
+-------------------------------------------------------------+
| .debug_line (DWARF 4 Line Number State Machine)             |
+-------------------------------------------------------------+
| .debug_info (DWARF 4 DIE Tree: CompileUnit, Subprogram...)  |
+-------------------------------------------------------------+
| .debug_abbrev (DWARF 4 Abbreviation Declarations)           |
+-------------------------------------------------------------+
| .debug_str (Null-terminated DWARF String Table)             |
+-------------------------------------------------------------+
| .symtab (Elf64_Sym Table: STT_FUNC, STT_OBJECT, STT_FILE)   |
+-------------------------------------------------------------+
| .strtab (Symbol Name Strings)                               |
+-------------------------------------------------------------+
| .shstrtab (Section Name Strings: ".text", ".data", etc.)    |
+-------------------------------------------------------------+
| ELF64 Section Header Table (Elf64_Shdr[num_sections])       |
+-------------------------------------------------------------+
```

### 4.3 DWARF Section Specifications

1. **`.debug_line` (Line Number Table):**
   - Encodes entries from the existing `line_map` array (`src/native_compiler.c:1406`).
   - Line program header specifies: `min_inst_length = 1`, `default_is_stmt = 1`, `opcode_base = 13`, directory table, file table.
   - Opcodes:
     - `DW_LNE_set_address`: sets initial PC to function/main entry address (`0x400000 + code_pos`).
     - `DW_LNS_advance_pc`: advances PC delta.
     - `DW_LNS_advance_line`: advances line delta.
     - `DW_LNS_copy`: appends row to line matrix.
     - `DW_LNE_end_sequence`: terminates line sequence.
2. **`.debug_abbrev` (Abbreviation Declarations):**
   - Abbrev 1: `DW_TAG_compile_unit` (children: `DW_CHILDREN_yes`)
     - `DW_AT_producer` (`DW_FORM_strp` or `DW_FORM_string`)
     - `DW_AT_language` (`DW_FORM_data2`, `DW_LANG_C99 = 0x000c`)
     - `DW_AT_name` (`DW_FORM_string`)
     - `DW_AT_low_pc` (`DW_FORM_addr`)
     - `DW_AT_high_pc` (`DW_FORM_addr`)
     - `DW_AT_stmt_list` (`DW_FORM_sec_offset` or `DW_FORM_data4`)
   - Abbrev 2: `DW_TAG_subprogram` (children: `DW_CHILDREN_no` or `yes`)
     - `DW_AT_name` (`DW_FORM_string`)
     - `DW_AT_low_pc` (`DW_FORM_addr`)
     - `DW_AT_high_pc` (`DW_FORM_addr`)
     - `DW_AT_frame_base` (`DW_FORM_exprloc`: `DW_OP_reg6` / RBP register 6)
3. **`.debug_info` (Compilation Unit DIEs):**
   - Compilation unit header (length, version 4, abbrev offset 0, addr size 8).
   - Unit DIE referencing source filename, low PC (`0x400000 + 232`), high PC (`0x400000 + 232 + code_pos`).
   - Child DIE for each function in `func_table`: name, entry address, frame base (`DW_OP_reg6`).
4. **`.symtab` & `.strtab`:**
   - Emits `Elf64_Sym` records for `main` and all functions in `func_table` with `st_info = ELF64_ST_INFO(STB_GLOBAL, STT_FUNC)`, `st_shndx = 1` (.text), `st_value = vaddr`, `st_size = length`.

### 4.4 GDB Compatibility Verification Criteria
When compiled with `-g`:
- `gdb -batch -ex "file bin" -ex "info functions"` lists all functions.
- `gdb -batch -ex "file bin" -ex "break main" -ex "run" -ex "bt"` halts at breakpoint, prints source filename and line number, and displays stack backtrace without frame corruption.

---

## 5. Specification: Silicon-Ceiling Physical Engine — Branchless Lowering

### 5.1 Elimination of Branch Mispredictions

Branch mispredictions stall deep out-of-order execution pipelines (15–20 cycle penalty on modern x86/ARM cores). Branchless lowering transforms conditional selection into conditional move/select instructions:

### 5.2 x86_64 Lowering (`cmovcc`)

- **Instruction Encoding:** `0x48 0x0F 0x40+cc ModRM`
  - `cmove / cmovz` (0x44): `ZF == 1`
  - `cmovne / cmovnz` (0x45): `ZF == 0`
  - `cmovl` (0x4C): `SF != OF`
  - `cmovge` (0x4D): `SF == OF`
  - `cmovle` (0x4E): `ZF == 1 || SF != OF`
  - `cmovg` (0x4F): `ZF == 0 && SF == OF`
  - `cmovb` (0x42): `CF == 1`
  - `cmovae` (0x43): `CF == 0`
- **Application:**
  - **Ternary Expressions:** `res = a if cond else b` where `a` and `b` are side-effect-free:
    Evaluate `cond` into flags (`test rax, rax` or `cmp`).
    Load `a` into RAX, load `b` into RBX.
    Emit `cmovz rax, rbx` (if condition false, replace RAX with RBX).
  - **Built-in `min(a, b)` / `max(a, b)`:**
    Currently already uses `cmovl` / `cmovg` in `src/native_compiler.c:15845, 17234`.

### 5.3 ARM64 Lowering (`cset`, `csel`)

- **Instruction Encoding:**
  - `CSET Rd, cond`: `0x9A9F07E0 | ((cond ^ 1) << 12) | Rd`
  - `CSEL Rd, Rn, Rm, cond`: `0x9A800000 | (Rm << 16) | (cond << 12) | (Rn << 5) | Rd`
    If condition `cond` is true, `Rd = Rn`, else `Rd = Rm`.
- **Condition Codes:**
  `EQ (0)`, `NE (1)`, `CS/HS (2)`, `CC/LO (3)`, `MI (4)`, `PL (5)`, `VS (6)`, `VC (7)`, `HI (8)`, `LS (9)`, `GE (10)`, `LT (11)`, `GT (12)`, `LE (13)`.
- **Application in `emit_arm64_program`:**
  - Lower relational comparisons to `cmp x9, x10` followed by `cset x11, cond`.
  - Lower ternary selections and `min`/`max` to `cmp` followed by `csel x11, x9, x10, cond`.

---

## 6. Specification: Struct Layout, 64-Byte Cache Alignment & Prefetch Hints

### 6.1 `align(64)` Struct Alignment

- **Syntax:**
  ```nth
  struct CacheLineBuffer align(64):
      counter: int
      timestamp: int
  ```
- **Semantic Rules:**
  1. `StructDef` (`src/native_compiler.c:883`) adds `int alignment;` (default 8, set to 64 when `align(64)` is specified).
  2. The total allocation size of the struct is rounded up to a multiple of its alignment:
     `total_sz = ((raw_sz + alignment - 1) / alignment) * alignment`.
  3. When allocated on the stack (via escape analysis), the stack offset is aligned to a 64-byte boundary:
     `current_stack_offset = ((current_stack_offset + 63) / 64) * 64`.
  4. Prevents cache line bouncing and false sharing across multi-threaded cores accessing adjacent struct instances.

### 6.2 L1/L2 Hardware Prefetch Hints

Direct hardware prefetch instructions pull memory lines into cache hierarchy ahead of execution:

| Target | L1 Prefetch (Keep in L1) | L2 Prefetch (Keep in L2) | Non-Temporal Prefetch |
|---|---|---|---|
| **x86_64** | `prefetcht0 [reg]` (`0x0F 0x18 /1`) | `prefetcht1 [reg]` (`0x0F 0x18 /2`) | `prefetchnta [reg]` (`0x0F 0x18 /0`) |
| **ARM64** | `prfm pldl1keep, [Xn]` (`0xF9800000 \| (0 << 0) \| (Xn << 5)`) | `prfm pldl2keep, [Xn]` (`0xF9800000 \| (2 << 0) \| (Xn << 5)`) | `prfm pldl1strm, [Xn]` (`0xF9800000 \| (1 << 0) \| (Xn << 5)`) |

Exposed via language intrinsics:
- `hardware.prefetch(ptr)` (default L1 prefetch)
- `hardware.prefetch_l1(ptr)`
- `hardware.prefetch_l2(ptr)`

---

## 7. Specification: `hardware.*` Direct Silicon Intrinsics Namespace

### 7.1 Intrinsics Inventory & Status Audit

`src/native_compiler.c:17374–17486` implements hardware intrinsics in the x86 backend. An audit against Requirement R7 reveals:

| Intrinsic | Signature | Current Status | Required Action / Machine Code |
|---|---|---|---|
| `hardware.rdtsc()` | `() -> int` | Present (x86_64: `0x0F 0x31`, lines 17408-17413) | Add ARM64 lowering (`mrs x0, cntvct_el0`). |
| `hardware.cpuid()` | `(leaf: int) -> int` | Present (x86_64: `0x0F 0xA2`, lines 17414-17419) | Add ARM64 lowering (`mrs x0, midr_el1`). |
| `hardware.fence()` | `() -> void` | **MISSING** (only `mfence`, `lfence`, `sfence` exist) | Add `hardware.fence()` mapping to full barrier: x86 `mfence` (`0x0F 0xAE 0xF0`), ARM64 `dmb ish` (`0xD5033BFF`). |
| `hardware.pause()` | `() -> void` | Present on x86 (`0xF3 0x90`, line 17426) | Add ARM64 lowering (`yield`, `0xD503203F`). |
| `hardware.stream_write(addr, val)` | `(int, int) -> void` | **MISSING** (falls into stub `xor rax, rax`) | Implement non-temporal streaming store: x86 `movnti [rdi], rax` (`0x48 0x0F 0xC3 0x07`), ARM64 `stnp` / direct store. |
| `hardware.peek_raw(addr)` | `(int) -> int` | **MISSING** under `hardware.` namespace | Implement unchecked direct 64-bit read: x86 `mov rax, [rdi]`, ARM64 `ldr x0, [x0]`. |
| `hardware.poke_raw(addr, val)` | `(int, int) -> void` | **MISSING** under `hardware.` namespace | Implement unchecked direct 64-bit write: x86 `mov [rdi], rax`, ARM64 `str x1, [x0]`. |

### 7.2 Safety & Purity Classification
- **Purity:** ALL `hardware.*` intrinsics are classified as **IMPURE** (memory barrier, volatile timing, or raw hardware mutation).
- **Optimizer Constraint:** The CSE pass must NEVER elide or reorder any `hardware.*` calls.

---

## 8. Specification: Zero-Anxiety Compile-Time Escape Analysis

### 8.1 Current Memory Allocation Mechanism (`src/native_compiler.c:17666–17720`)

Currently, all struct constructions (`Point(x, y)`), `Result` instances (`Ok(v)`, `Err(e)`), and `Option` instances (`Some(v)`) unconditionally invoke:
```c
emit_mov_reg_imm32(RSI, alloc_sz);
emit_os_alloc_reg(RSI);
```
This forces dynamic kernel/runtime allocation (`sys_mmap` or OS allocator) and Mark-Sweep GC tracking even for purely local, temporary data structures.

### 8.2 Escape Analysis Rules & Algorithm

Compile-time escape analysis statically tracks the escape status of newly allocated objects:

1. **Escape States:**
   - `NO_ESCAPE`: The object reference never leaves the allocating function's activation record.
   - `ESCAPES`: The object reference escapes to callers, globals, or heap objects.
2. **Escape Invalidation Triggers:**
   An object `obj` escapes if:
   - It is returned: `return obj` or `give obj`.
   - It is assigned to a global variable: `global_var = obj`.
   - It is stored into a field of an escaping or heap struct/array/dict: `parent.field = obj` or `arr[i] = obj`.
   - It is passed as an argument to a function whose parameter is not verified non-escaping.
   - It is passed to a background thread: `spawn(fn, obj)`.
3. **Optimization on `NO_ESCAPE` (Zero-Cycle Reclamation):**
   - Reserve space directly on the current stack frame: `offset = current_stack_offset; current_stack_offset += alloc_sz;`.
   - Instead of calling `emit_os_alloc_reg(RSI)`, compute the stack pointer: `lea rax, [rbp - offset]`.
   - Initialize fields directly into `[rax + f*8]`.
   - **Cost:** 0 kernel syscalls, 0 heap allocator calls, 0 GC sweeps, instant 0-cycle deallocation upon function return (`mov rsp, rbp; pop rbp; ret`).
4. **Routing of `ESCAPES` Objects:**
   - In default mode (`--gc=default` / Mark-Sweep): allocate via `os_alloc` and register roots.
   - In ARC mode (`--gc=arc`): prefix allocation with a 16-byte reference-counted header (`ref_count = 1`), emit deterministic `arc_retain` on assignment and `arc_release` upon scope exit.

---

## 9. Comprehensive Feature & Edge-Case Discovery Tables

### 9.1 Features Discovered

| # | Category | Feature | Description | Inputs | Outputs | Error Behavior | Discovered Via |
|---|---|---|---|---|---|---|---|
| 1 | Optimizer | IR 3AC Core | Intermediate representation instruction set and buffer | Source tokens | 3AC instructions in `NthIRProgram` | Static verifier fail on invalid vreg | `src/nth_ir.h:17-159` |
| 2 | Optimizer | Constant Folding | Unary & binary constant folding across all arithmetic/bitwise ops | Constant vregs | Folded constant vreg | Disables folding on division by zero | `src/nth_ir.h:614-671` |
| 3 | Optimizer | Algebraic Identities | Self-identities (`x-x`, `x^x`) and zero/one annihilators (`x+0`, `x*1`, `x*0`) | Redundant op | Folded constant or `IR_MOV` | None | `src/nth_ir.h:673-713` |
| 4 | Optimizer | Strength Reduction | Multiplication by power-of-2 replaced by shift or addition | `x * (2^k)` | `x << k` or `x + x` | None | `src/nth_ir.h:715-739` |
| 5 | Optimizer | Branch Folding | Constant conditional jumps folded into unconditional or dead code | Constant predicate | `IR_JUMP` or `IR_NOP` | None | `src/nth_ir.h:742-757` |
| 6 | Optimizer | Dead Code Elimination | Eliminates unused pure instructions | Instruction array | Dead instructions set to `IR_NOP` | Preserves side-effecting ops | `src/nth_ir.h:760-772` |
| 7 | Optimizer | Common Subexpression Elimination (CSE) | Eliminates duplicate pure arithmetic & variable loads within basic blocks | Repeated pure subexpressions | Replaced by `IR_MOV` to earlier result | Invalidation on store/call | `tests/e2e/tier1_features/f13_*` |
| 8 | Tooling | LSP Stdio Mode | Interactive JSON-RPC 2.0 language server over stdio | JSON-RPC requests via stdin | JSON-RPC responses via stdout | MethodNotFound (-32601) | `tests/e2e/tier1_features/f16_*` |
| 9 | Tooling | LSP Diagnostics | Instant syntax & semantic error reporting on didOpen / didChange | Source text edits | `textDocument/publishDiagnostics` | Non-fatal diagnostic reporting | `tests/e2e/tier1_features/f17_*` |
| 10 | Tooling | LSP Completion | Keyword, stdlib module, intrinsic, and symbol completions | Position `{line, char}` | CompletionList array | Empty list on invalid range | `tests/e2e/tier1_features/f17_*` |
| 11 | Tooling | LSP Hover & Definition | Markdown documentation and jump-to-definition location | Position `{line, char}` | Hover markdown / Location | Null on unresolved symbol | `tests/e2e/tier1_features/f17_*` |
| 12 | Tooling | ELF Section Header Table | Generates `.text`, `.data`, `.symtab`, `.strtab`, `.shstrtab` | Compiler flag `-g` | Valid ELF section headers | Fatal error on corrupt table | `src/native_compiler.c:23317` |
| 13 | Tooling | DWARF 4 Line Number Table | `.debug_line` state machine mapping code offsets to source lines | `line_map` array | GDB source-line stepping & breakpoints | Silent fallback if non-debug | `tests/e2e/tier1_features/f14_*` |
| 14 | Tooling | DWARF 4 Symbol & DIE Table | `.debug_info` & `.debug_abbrev` function and variable DIEs | `func_table`, `symbols` | GDB symbol resolution & backtrace (`bt`) | None | `tests/e2e/tier1_features/f15_*` |
| 15 | Physical | x86 Branchless Lowering | Lowers ternary & comparisons to `cmovcc` instructions | Conditional expression | Branchless `cmov` sequence | Preserves branch on side effects | `src/native_compiler.c:15845` |
| 16 | Physical | ARM64 Branchless Lowering | Lowers comparisons and selections to `cset` and `csel` | Conditional expression | Branchless `cset`/`csel` sequence | None | `src/native_compiler.c:24810` |
| 17 | Physical | Struct Cache Alignment | `align(64)` cache-line alignment on struct layouts and stack frames | `struct Name align(64):` | 64-byte padded struct & stack alignment | Error if align not power of 2 | Requirement R7 |
| 18 | Physical | Hardware Prefetch Hints | L1/L2 prefetch instructions (`prefetcht0/t1` on x86, `prfm` on ARM64) | Memory pointer | Cache prefetch hint emitted | Non-faulting on invalid ptr | Requirement R7 |
| 19 | Physical | Direct Silicon Intrinsics | `hardware.rdtsc()`, `cpuid()`, `fence()`, `pause()` | Silicon intrinsic call | Assembly instruction (`rdtsc`, `pause`, etc.) | Architecture-appropriate fallback | `src/native_compiler.c:17408` |
| 20 | Physical | Silicon Streaming & Raw MMIO | `hardware.stream_write()`, `peek_raw()`, `poke_raw()` | Physical/virtual memory address & value | Direct non-temporal/raw load/store | Hardware fault if unmapped | Requirement R7 |
| 21 | Memory | Escape Analysis Pass | Determines if allocated objects escape local stack scope | AST / IR allocation sites | Stack allocation vs heap/ARC routing | Conservative heap fallback | Requirement R7 |

### 9.2 Edge Cases & Observed Behaviors

| # | Feature | Input / Condition | Observed Behavior | Specification Requirement |
|---|---|---|---|---|
| 1 | CSE | Mutation between identical expressions (`a=5; v1=a+b; a=20; v2=a+b`) | Currently neither is eliminated (both recomputed) | Store to `a` must invalidate expression `a+b` so `v2` recomputes correctly (`t2_f13_store_barrier.nth`). |
| 2 | CSE | Intervening impure function call (`c1 = inc(); c2 = inc()`) | Function calls are treated as impure | Function calls must act as memory barriers and must not be eliminated (`t2_f13_function_call_barrier.nth`). |
| 3 | CSE | Volatile raw memory loads (`pokes32(b, 100); v1=peeks32(b); pokes32(b, 200); v2=peeks32(b)`) | Peeks read raw memory | Volatile raw reads must never be cached or elided by CSE (`t2_f13_volatile_raw_loads.nth`). |
| 4 | CSE | Basic block branch boundary (`if cond: res = a+b else: res = a+b+100`) | Blocks separated by labels | CSE expressions must not cross label boundaries without dominator tree verification (`t2_f13_branch_boundary.nth`). |
| 5 | CSE | Division by variable (`(a / b) + (a / b)`) | Division by non-zero variable | Redundant division is eliminated safely without introducing traps (`t2_f13_division_safety.nth`). |
| 6 | LSP | Unknown RPC method request (`{ "method": "foobar" }`) | Currently `--lsp` flag not handled | Must return JSON-RPC error code `-32601` (`MethodNotFound`, `t2_f16_unknown_method.py`). |
| 7 | LSP | Malformed JSON-RPC header (missing Content-Length) | Parser receives incomplete frame | Must return ParseError (-32700) or drop malformed packet cleanly (`t1_f16_malformed_header.py`). |
| 8 | LSP | Definition query on built-in stdlib function | Cursor on `math.sqrt` | Resolves to built-in virtual declaration location (`t2_f17_definition_builtin.py`). |
| 9 | DWARF | Debug flag `-g` on minimal/empty source | Binary compiled with `-g` | Section headers and DWARF line table generated with clean 0-line bounds (`t2_f14_empty_file_debug.py`). |
| 10 | DWARF | Binary stripped of debug info | Compilation without `-g` | Section headers omitted or debug sections stripped; binary remains compact (`t2_f14_non_debug_strip.py`). |
| 11 | GDB | Deep recursion callstack | Recursive function at depth 500 | GDB backtrace (`bt`) walks RBP chain without frame truncation (`t2_f15_deep_callstack.py`). |
| 12 | Physical | `hardware.fence()` execution | Program calls `hardware.fence()` | Currently emits `xor rax, rax` (stub); must emit `mfence` on x86, `dmb ish` on ARM64. |
| 13 | Physical | Non-escaping struct passed to local helper | Struct used locally in caller | Stack allocated; pointer passed via register to callee without triggering heap escape. |

---

## 10. Conclusion & Architectural Readiness Assessment

- **Optimizer CSE:** The existing 3AC IR and multi-pass fixed-point architecture in `src/nth_ir.h` provides an ideal foundation. Adding Local Value Numbering with store/call invalidation into `nth_ir_optimize` cleanly solves CSE by transforming redundant operations into `IR_MOV`, which the existing copy propagation and DCE passes seamlessly fold into optimal code.
- **LSP Server:** The compiler has all necessary lexer, parser, diagnostic reporting, and symbol table structures. Adding a dedicated stdio JSON-RPC 2.0 loop in `src/native_compiler.c` requires zero external dependencies and completes the modern IDE tooling layer.
- **DWARF & GDB:** Line mapping metadata is already recorded in `line_map`. Adding ELF Section Header Table generation and standard DWARF 4 `.debug_line`, `.debug_info`, `.debug_abbrev`, and `.symtab` sections unlocks native `gdb` source line breakpoints and stack backtraces.
- **Silicon-Ceiling Physical Engine & Escape Analysis:** Branchless lowering (`cmov`/`csel`), `align(64)` cache-line alignment, hardware prefetching, and completing the `hardware.*` intrinsics namespace can be added directly to x86_64 and ARM64 machine code emitters. Compile-time escape analysis provides immediate zero-cycle memory reclamation by replacing `os_alloc` with stack offsets for local objects.
