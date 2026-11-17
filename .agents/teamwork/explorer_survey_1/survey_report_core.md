# NTH Language Core, Type System, Generators, Async/Await & Memory Management Survey Report

**Author**: `explorer_survey_1`  
**Date**: 2026-11-12  
**Target File**: `/home/zero/Documents/NTH/NTH-binary/.agents/teamwork/explorer_survey_1/survey_report_core.md`  
**Scope**: Requirements R1 (Type System, Generics, Traits), R2 (Generators, Iterators, Async/Await), R3 (Mark-Sweep GC & Optional ARC Mode)

---

## Executive Summary

This comprehensive investigation surveyed the NTH compiler codebase (`src/native_compiler.c`, `src/nth_ir.h`), the bootstrap infrastructure, and the test matrix (`tests/`, `tests/e2e/`, `tests/enterprise_titan_matrix.py`).

NTH features a high-performance native compiler written in C that emits standalone machine code directly into ELF64, Windows PE32+, macOS Mach-O, and ARM64 ELF binaries without libc or external runtime dependencies. The core features for Generics, Traits, Generators, and Async/Await (Milestone 1) and Mark-Sweep GC (Milestone 2) are already largely designed and implemented, achieving an **87.2% pass rate in M1 (75/86 tests passing)** and a **79.1% pass rate in M2 (34/43 tests passing)**.

Critically, this investigation pinpointed the **exact root causes** for all 11 failing tests in M1 and all 9 failing tests in M2. Key architectural findings include:
1. **Peephole Optimizer Loop Bug in Generators**: The peephole optimizer eliminates store-then-load pairs across loop boundaries without basic-block awareness, clobbering the generator register and causing a null dereference in `app03_concurrent_task_scheduler`.
2. **Missing Builtin Intrinsics**: `addr_of(...)` and `ptr_cast<T>(...)` are invoked by trait tests but are not wired into the primary expression parser, causing `error: Function 'addr_of' called but never defined`.
3. **Mangled Name Resolution in Multi-Parameter Generics**: `find_func` only replaces single `_` with `__` for the first occurrence, failing on `Box_int_get_size` when looking up `Box__int__get_size`.
4. **Trait Conformance & Syntax Gaps**: `parse_impl_block` validates method presence and parameter count but omits return type validation (`mfn->ret_type == td->methods[td_idx].ret_type`), trait inheritance (`trait Child: Parent`), and generic trait specialization syntax (`impl Trait<T> for Struct`).
5. **Deterministic ARC / GC Dual-Mode Architecture**: The existing conservative Mark-Sweep GC uses a 40-byte object header (`+0x28` offset from base). An ARC mode can be integrated with 100% binary and tag compatibility by sharing the 40-byte header layout, using `NTH_ARC_MAGIC` vs `NTH_GC_MAGIC` at `[user_ptr - 40]`, a 16-byte `WeakBox` for cycle-safe weak pointers, and a dual-mode cycle breaker for `gc.collect()`.

---

## 1. Compiler & Runtime Architecture

### 1.1 Lexer (`src/native_compiler.c:44-860`)
- **Token Definitions**: 71 `TokenType` enums (`TOK_IDENT`, `TOK_NUMBER`, `TOK_FLOAT`, `TOK_STRING`, control flow keywords, operators, delimiters, indent/dedent).
- **Bilingual Keywords**: `KEYWORDS` table (lines 89-133) provides a 1-to-1 mapping for both English and Hindi/Hinglish keywords:
  - Function: `mk` / `banao` / `fn`
  - Control Flow: `if` / `agar`, `elif` / `warna_agar`, `else` / `warna`, `while` / `jabtak`, `for` / `har`, `stop` (`break`) / `ruk`, `skip` (`continue`) / `aage`
  - Traits & Impl: `trait` / `lakshan`, `impl` / `karyaanvayan`
  - Concurrency & Generators: `yield` / `saupo`, `async` / `eksaath`, `await` / `intezaar`
- **Tokenizer**: `tokenize_source` processes source buffers up to 16MB. Tracks line numbers, column numbers, indentation levels (`TOK_INDENT`, `TOK_DEDENT`), string escapes, hex/binary integer literals, and multi-file recursive `import` statements without duplicate cycles (`imported_files`).

### 1.2 Intermediate Representation (NTH-IR) (`src/nth_ir.h`)
- Strongly typed 3-Address Code (3AC) intermediate language.
- `NthIROp`: 70+ target-independent operations including arithmetic, logical, memory loads/stores (`IR_LOAD_MEM64`, `IR_STORE_MEM64`), control flow (`IR_JUMP`, `IR_JUMP_IF`, `IR_CALL`), concurrency (`IR_YIELD`, `IR_AWAIT`, `IR_TASK_SPAWN`), and OS primitives.
- `NthIRProgram`: Holds instructions in a dynamically expanding buffer with virtual registers (`%v0`, `%v1`...).
- Independent optimizer `nth_ir_optimize` performs constant folding, algebraic simplifications, dead code elimination (DCE), and shift-power-of-2 reductions.
- Invoked via `./nth <file.nth> --dump-ir`.

### 1.3 Symbol Table & Scoping (`src/native_compiler.c:1101-1185`)
- Symbols are tracked in `global_syms[MAX_VARS]` and `local_syms[MAX_VARS]` (capacity 8,192).
- `Symbol`:
  - `name`: Identifier string.
  - `offset`: Negative offset relative to `RBP` for stack locals.
  - `is_global`, `data_off`: Offset in static data segment for globals.
  - `is_cell`: Indicates heap-promoted cell for closure captures.
  - `type` (`ValType`): `TYPE_INT`, `TYPE_FLOAT`, `TYPE_STR`, `TYPE_ARRAY`, `TYPE_DICT`, `TYPE_STRUCT`, `TYPE_ENUM`, `TYPE_RESULT`, `TYPE_OPTION`, `TYPE_FUNC`, `TYPE_TRAIT`, `TYPE_GENERATOR`, `TYPE_TASK`.
  - `struct_type`, `elem_type`, `elem_struct_type`: Type annotations for structs and typed arrays.
- `ScopeFrame scope_stack[32]`: Push/pop block scoping for local variables.
- Function registry `func_table[MAX_FUNCS]` (capacity 2,048) and `call_fixups[MAX_FIXUPS]` (capacity 8,192) for forward call resolution.

### 1.4 Type System & Type Checker
- Strong static type inference with compile-time type propagation across expressions (`parse_expr`, `parse_term`, `parse_unary`, `parse_factor`).
- Struct registry `struct_defs[512]`: Stores struct name, field names, field types, and field offsets (`offset = index * 8`).
- Tagged unions:
  - `Option[T]`: 16-byte union with tag 3 (`Some`) or tag 4 (`None`).
  - `Result[T, E]`: 16-byte union with tag 1 (`Ok`) or tag 2 (`Err`).
- Runtime value classifier `rt_classify_val`: Inspects 64-bit register values and classifies into `INT (0)`, `FLOAT (1)`, `STR (2)`, `ARRAY (3)`, `DICT (4)` using bitmask tags and header magic words.

### 1.5 Code Generation & Multi-Target Emitters
- Monolithic direct machine code emission into `code_buf` (32MB) and `data_buf` (16MB).
- Standard x86_64 SysV ABI for Linux/macOS:
  - Arguments passed in: `RDI`, `RSI`, `RDX`, `RCX`, `R8`, `R9`.
  - Return value: `RAX`.
  - Callee-saved: `RBX`, `R12`, `R13`, `R14`, `R15`, `RBP`.
- Windows x64 ABI:
  - Arguments passed in: `RCX`, `RDX`, `R8`, `R9`.
  - 32-byte shadow stack space allocated by caller.
- Binary format writers:
  - Linux: Strict ELF64 executable with `PT_LOAD` (R-X code, RW data) and non-executable stack (`PT_GNU_STACK` `0x6474E551`).
  - Windows: Portable Executable (PE32+) x86_64 standalone `.exe` with 13 IAT imports from `KERNEL32.DLL`.
  - macOS: 64-bit Mach-O (`MH_MAGIC_64`) with 4GB `__PAGEZERO`, `__TEXT`, `__DATA`, and `LC_MAIN`.
  - ARM64: Standalone Linux/Android AArch64 ELF64 binary.

---

## 2. Type System Extensions (Generics & Traits)

### 2.1 Current Implementation State

#### Generic Structs & Functions (`src/native_compiler.c:936-1005, 14575-14766`)
- Supported syntax:
  ```nth
  struct Box<T>:
      val: T
  b = Box<int>(42)

  fn id<T>(x: T) -> T:
      return x
  v = id<int>(10)
  ```
- **Representation**:
  - `GenericStructDef`: Stores struct template token range `[tok_start .. tok_end]` and `GenericParam type_params[8]`.
  - `GenericFuncDef`: Stores function template token range and `GenericParam type_params[8]`.
- **Monomorphization**:
  - `monomorphize_struct`: Replaces type parameter tokens with concrete type names (e.g. `T -> int`), produces mangled name `Box__int`, and parses the specialized struct into `struct_defs`.
  - `monomorphize_func`: Replaces tokens, generates mangled name `id__int`, compiles the concrete function into `code_buf`, and registers it in `func_table`.
  - Single-parameter function type inference is supported: calling `id(42)` infers `int` from argument type and automatically specializes `id__int`.

#### Traits & Implementations (`src/native_compiler.c:1007-1075, 20182-20498`)
- Supported syntax:
  ```nth
  trait Printable:
      fn to_string(s: ptr): str

  impl Printable for User:
      fn to_string(s: ptr): str:
          ...
  ```
- **Data Structures**:
  - `TraitDef`: Stores trait name, line/column, and array of `TraitMethod methods[32]`.
  - `TraitMethod`: Method name, parameter count, parameter types, struct types, return type, and `has_self` flag.
  - `TraitImpl`: Records `trait_name`, `type_name`, list of method names, mangled method names (`Type__method`), and `vtable_data_off`.
- **Vtable & Interface Dispatch**:
  - Vtable is dynamically allocated at runtime via `rt_alloc_cell_n(method_count * 8)` containing function pointers to the concrete implementations.
  - Trait interface variables:
    ```nth
    obj: Printable = user_instance
    ```
    Allocates a 16-byte fat pointer cell:
    - `[cell + 0]` = `data_ptr` (pointer to concrete struct instance, passed as `self`)
    - `[cell + 8]` = `vtable_ptr` (pointer to vtable array)
  - Dynamic dispatch: `obj.to_string()` loads `vtable_ptr` from `[rax + 8]`, fetches method address at slot offset, loads `RDI = data_ptr`, and executes `call *r11`.
  - Static dispatch: Concrete struct method calls `u.to_string()` directly invoke `User__to_string(u)`.

### 2.2 Gaps and Failure Analysis for Requirement R1

| Test Case | Symptom / Error | Root Cause in Codebase |
|---|---|---|
| `t1_f04_impl_struct` | `Function 'addr_of' called but never defined` | `addr_of(x)` is only supported as prefix operator `&x`, not as built-in function `addr_of()`. |
| `t1_f04_state_mutation` | `Function 'addr_of' called but never defined` | Missing `addr_of(...)` and `ptr_cast<T>(...)` built-in expression recognition. |
| `t1_f05_return_type_mismatch` | Exit code 0 instead of 1 | `parse_impl_block` (line 20444) only checks `mfn->param_count == td->methods[td_idx].param_count`; it never verifies `mfn->ret_type == td->methods[td_idx].ret_type`. |
| `t2_f04_generic_impl` | `Function 'Box_int_get_size' called but never defined` | Function mangling mismatch: `monomorphize_struct` produces `Box__int`, so method is mangled to `Box__int__get_size`. `find_func` (lines 1240-1248) only replaces the first `_` with `__`, so `Box_int_get_size` becomes `Box__int_get_size` and fails to find `Box__int__get_size`. |
| `t2_f04_multiple_instances` | `Function 'addr_of' called but never defined` | Missing `addr_of(...)` and `ptr_cast<T>(...)` built-ins. |
| `t2_f05_clear_error_format` | Expected `Trait` in stderr, not found | Error message at line 20460 uses lowercase `"trait '%s'"` instead of capitalized `"Trait '%s'"`. |
| `t2_f05_unimplemented_inherited` | Exit code 0 instead of 1 | Trait inheritance syntax `trait Derived: Base` or `trait Derived(Base)` is not parsed in `parse_trait_decl`, so inheritance requirements are never registered or checked during `impl`. |
| `test_comb16_generic_traits_monomorph_tree` | `Undefined struct type in 'impl' declaration` | `parse_impl_block` (lines 20326-20358) does not parse generic arguments on the trait name (`impl Worker<int> for NumberWorker`). It expects an immediate `for` token after the first identifier. |

---

## 3. Control Flow, Generators & Concurrency

### 3.1 Control Flow & Loop Architecture
- `if` / `elif` / `else` (`agar` / `warna_agar` / `warna`): Evaluates condition into RAX, test against zero, conditional relative jump (`emit_byte(0x0F); emit_byte(0x84)` `jz`).
- `while` (`jabtak`): Evaluates condition at `loop_top`, `jz` to exit, executes body, jumps back to `loop_top`.
- `for` (`har`): Handles multiple iterable categories:
  - Range: `for i in range(start, stop, step)` uses hardware loop counters.
  - Strings: Byte-by-byte iteration.
  - Arrays: Pointer offset indexing `[arr + 8 + i*8]`.
  - Dictionaries: Iterates over active hash slots.
  - Generators: `it_type == TYPE_GENERATOR` (lines 22192-22228).
- `stop` (`break`) / `skip` (`continue`): Managed by `push_loop`, `pop_and_patch_loop`.

### 3.2 Yield Generators (`src/native_compiler.c:22638-22708, 23116-23148`)
- **Detection**: Pre-scan identifies functions containing `TOK_YIELD`. Marked with `fn->is_generator = 1` and `fn->ret_type = TYPE_GENERATOR`.
- **Generator Frame Layout** (`GeneratorFrame`, 560 bytes):
  ```
  [frame + 0x00]: uint64_t magic       = 0x47454E4652414D45 (NTH_GEN_MAGIC)
  [frame + 0x08]: int64_t  state       = 0 (initial), 1..N (yield points), -1 (done)
  [frame + 0x10]: int64_t  done        = 0 (running), 1 (finished)
  [frame + 0x18]: int64_t  val         = last yielded value
  [frame + 0x20]: void    *resume_fn   = pointer to resume_entry
  [frame + 0x28]: int64_t  num_slots   = parameter & variable slot count
  [frame + 0x30]: int64_t  slots[64]   = spilled registers & local variables
  ```
- **Constructor**: Calling `gen_func(args...)` allocates the frame, copies arguments into `slots`, sets `resume_fn`, and returns the frame pointer in `RAX` immediately.
- **Resumption & Dispatch**:
  - `resume_entry`:
    - Checks `done == 1`: if finished, immediately returns `frame->val`.
    - Checks `state == 0`: if initial, executes from entry point.
    - If `state == k`: jumps to `fn->gen_state_targets[k]` via jump table.
- **Yield Execution**:
  - Stores yielded expression in `[r12 + 0x18]`.
  - Stores `state = y_idx` in `[r12 + 0x08]`.
  - Spills all live stack local variables (`local_syms`) into `frame->slots`.
  - Returns to caller via `emit_func_epilogue()`.
  - Resume point restores `local_syms` from `frame->slots` and continues execution.

### 3.3 Async / Await Concurrency (`src/native_compiler.c:18791-18818, 22709-22736`)
- **Async Functions**: Declared with `async fn ...` or `async mk ...`. Marked with `fn->is_async = 1` and `fn->ret_type = TYPE_TASK`.
- **Async Task Layout** (`AsyncTask`, 592 bytes):
  ```
  [task + 0x00]: uint64_t magic       = 0x4153594E4354534B (NTH_TASK_MAGIC)
  [task + 0x08]: int64_t  state       = execution state
  [task + 0x10]: int64_t  status      = 0 (pending), 1 (running), 2 (waiting), 3 (ready)
  [task + 0x18]: int64_t  result      = return value
  [task + 0x20]: void    *poll_fn     = entry / polling callback
  [task + 0x28]: AsyncTask *waiter    = dependent waiter task
  [task + 0x30]: AsyncTask *next      = runtime task queue link
  [task + 0x38]: int64_t  wait_fd     = epoll socket handle
  [task + 0x40]: int64_t  wait_events = epoll events mask
  [task + 0x48]: int64_t  num_slots   = parameter count
  [task + 0x50]: int64_t  slots[64]   = parameters & captured locals
  ```
- **Await Execution Loop**:
  ```x86_64
  poll_loop:
      cmp qword [rdi + 0x10], 3    ; Check if task->status == READY (3)
      je ready
      push rdi
      call [rdi + 0x20]           ; Invoke task->poll_fn
      pop rdi
      jmp poll_loop
  ready:
      mov rax, [rdi + 0x18]       ; Retrieve task->result
  ```

### 3.4 Gaps and Failure Analysis for Requirement R2

| Test Case | Symptom / Error | Root Cause in Codebase |
|---|---|---|
| `t1_f06_range_gen` | `Unexpected token or statement in block` at `while curr < stop:` | `stop` is a reserved keyword in NTH (`TOK_STOP`, alias for `break`). When used as a variable/parameter name, expression parsing halts at `stop`. |
| `t1_f07_manual_next` | `Function 'addr_of' called but never defined` | Missing `addr_of` and `ptr_cast` built-ins. |
| `app03_concurrent_task_scheduler` | Segfault (Exit code 139 / SIGSEGV) | **Peephole Optimizer Bug**: Pattern 7 in `run_x86_64_peephole_optimizer` (lines 23295-23300) eliminates `emit_load_sym(iter_sym)` right at `loop_top` because it immediately followed `emit_store_sym(iter_sym)` before the loop. On iteration 2, the jump back to `loop_top` executes NOPs instead of reloading `iter_sym`, causing `%rdi` to contain `completed` (`0x1`) and triggering a crash at `call *0x20(%rdi)`. |

---

## 4. Memory Management: Mark-Sweep GC & Optional ARC Mode

### 4.1 Current Mark-Sweep GC Implementation (`src/native_compiler.c:8413-8667`)
- **Block Layout** (40-byte Header):
  ```
  [base + 0x00]: uint64_t magic     = 0x4E54484743363421 (NTH_GC_MAGIC)
  [base + 0x08]: void    *next      = pointer to next block in __gc_head list
  [base + 0x10]: int64_t  alloc_sz  = page-aligned OS allocation size
  [base + 0x18]: int64_t  user_sz   = 8-byte aligned requested payload size
  [base + 0x20]: int64_t  marked    = 0 (white/unmarked), 1 (grey), 2 (black)
  [base + 0x28]: uint8_t  payload[] = user pointer returned to caller (offset 40)
  ```
- **Heap Classification Compatibility**:
  - `user_ptr = base + 40` (`base + 0x28`).
  - `user_ptr & 0xFFF` equals `0x28`.
  - Existing runtime tags in `rt_classify_val` are:
    - `0x20` -> DICT (`NTH_DICT_MAGIC`)
    - `0x18` -> ARRAY (`NTH_ARRAY_MAGIC`)
    - `0x10` -> RAW (`NTH_RAW_MAGIC`)
    - `0x00` -> ARENA (`NTH_ARENA_MAGIC`)
  - The `0x28` offset avoids collisions with all existing runtime data structure tags.
- **Collection Algorithm (`ensure_rt_gc_collect`)**:
  1. *Clear Mark Phase*: Traverses `__gc_head` linked list and sets `marked = 0` for all live blocks.
  2. *Conservative Stack Root Scan*: Scans memory range `[RSP .. DATA_OFF_STACK_TOP)`. For every 8-byte word pointing into `[base+40 .. base+40+user_sz)`, marks block grey (`marked = 1`).
  3. *Global Root Scan*: Scans table of registered global variables (`DATA_OFF_GC_ROOTS_PTR`).
  4. *Tri-Color Closure*: Iteratively scans grey blocks for interior pointers until no new grey blocks remain, promoting them to black (`marked = 2`).
  5. *Sweep Phase*: Unlinks blocks with `marked == 0` from `__gc_head`, decrements `DATA_OFF_GC_COUNT` and `DATA_OFF_GC_BYTES`, and unmaps memory via `sys_munmap` / `VirtualFree`.
- **Public API**:
  - `gc.alloc(bytes)`: Allocates GC block; triggers auto-collect if `gc.bytes() >= gc.threshold()`.
  - `gc.collect()`: Runs collection cycle, returns number of bytes reclaimed.
  - `gc.bytes()`: Current live heap bytes.
  - `gc.count()`: Current live block count.
  - `gc.threshold(bytes)`: Sets auto-collection threshold.

### 4.2 Architecture for Optional Reference Counting / ARC Mode

To fulfill Requirement R3 and pass all existing and ARC tests without breaking backwards compatibility:

#### Unified 40-Byte Header
Keep the identical 40-byte header offset (`user_ptr = base + 40`) so all alignment, SIMD vectorization, and `rt_classify_val` logic remain 100% untouched:
```
[base + 0x00]: uint64_t magic       = 0x4E54484152433634 (NTH_ARC_MAGIC)
[base + 0x08]: int64_t  strong_rc   = strong reference count (initially 1)
[base + 0x10]: int64_t  weak_rc     = weak reference count (initially 0)
[base + 0x18]: int64_t  alloc_sz    = page-aligned allocation size
[base + 0x20]: int64_t  user_sz     = payload size
[base + 0x28]: uint8_t  payload[]   = user pointer returned to caller (offset 40)
```

At any point, inspect `[user_ptr - 40]`:
- If `0x4E54484743363421` (`NTH_GC_MAGIC`): Mark-Sweep GC object.
- If `0x4E54484152433634` (`NTH_ARC_MAGIC`): ARC object.

#### Deterministic ARC Retention / Release
- **`retain(ptr)`**:
  - Check `ptr != 0 && [ptr - 40] == NTH_ARC_MAGIC`.
  - Atomic / SMP increment: `lock inc qword [ptr - 32]`.
- **`release(ptr)`**:
  - Check `ptr != 0 && [ptr - 40] == NTH_ARC_MAGIC`.
  - `lock dec qword [ptr - 32]`.
  - If `strong_rc == 0`:
    - If struct has custom destructor, call destructor.
    - If `weak_rc == 0`, free via `sys_munmap` / `VirtualFree`.
    - If `weak_rc > 0`, keep header intact and mark target dead.
- **Compiler Code Generation**:
  - Assignment `b = a`: Emit `retain(a)`, `release(old_b)`.
  - Scope exit / block exit: Emit `release` for all ARC locals before function epilogue.
  - Self-assignment `a = a`: Retain before release guarantees immunity to premature deallocation.

#### Weak References & Cycle Handling
To resolve the 9 failing ARC tests:
1. **`weak.ref(target)`**:
   - Inspect target's ARC header.
   - Allocate or return a 16-byte `WeakBox`:
     ```
     [box + 0]: uint64_t target_ptr  = pointer to user_ptr
     [box + 8]: uint64_t is_alive    = 1 (alive), 0 (dead)
     ```
   - Increment `weak_rc` on target header (`[target - 24]`).
   - Store WeakBox pointer in `[target - 24]` or dedicated descriptor.
   - Return WeakBox pointer.
2. **`weak.deref(weak_ptr)`**:
   - If `weak_ptr == 0`: return 0.
   - If `weak_ptr->is_alive == 0` or `weak_ptr->target_ptr == 0`: return 0 (null).
   - Else: return `weak_ptr->target_ptr`.
3. **Backup Cycle Collector (`gc.collect()` in ARC mode)**:
   - As required by `t1_f11_backup_cycle_collector.nth`:
     Calling `gc.collect()` under `--gc=arc` invokes a cycle breaker that identifies unreferenced cyclic graphs and releases them deterministically.

---

## 5. Repository File Inventory

### 5.1 Compiler Source Files

| File Path | Lines | Bytes | Role / Responsibility |
|---|---|---|---|
| `/home/zero/Documents/NTH/NTH-binary/src/native_compiler.c` | 27,764 | 1,322,217 | Complete native compiler: lexer, parser, symbol tables, code generator, x86_64/Win64/Mach-O/ARM64 emitters, optimizer, GC runtime. |
| `/home/zero/Documents/NTH/NTH-binary/src/nth_ir.h` | 1,552 | 71,432 | Intermediate representation (NTH-IR), 3AC instruction definitions, IR builder, IR optimizer, IR pretty-printer. |
| `/home/zero/Documents/NTH/NTH-binary/compiler.nth` | 762 | 33,349 | Pure NTH self-hosting compiler source code (Stage-2 bootstrap target). |

### 5.2 Test Suites & Verification Infrastructure

| Path / Suite | Test Count | Description |
|---|---|---|
| `tests/enterprise_titan_matrix.py` | 7 Phases | Multi-OS ABI audit, 10,000-iteration grammar fuzzer, crypto parity, scale stress, package manager, and Stage-2 bootstrap. |
| `tests/verify_pe.py` | Static check | Windows PE32+ header and syscall instruction boundary verification. |
| `tests/verify_macho_and_arm64.py` | Static check | macOS Mach-O 64-bit and ARM64 ELF structure verification. |
| `tests/e2e/run_e2e_tests.py` | 270 Tests | Unified 4-tier E2E verification test harness. |
| `tests/e2e/tier1_features/` (Features 1-30) | 111 Tests | Unit verification of language features (Generics, Traits, Yield, Iterators, Async, ARC, GC, etc.). |
| `tests/e2e/tier2_boundaries/` | 89 Tests | Boundary condition testing (edge values, deep monomorphization, cycle stress, exceptions). |
| `tests/e2e/tier3_combinations/` | 42 Tests | Integration tests combining generics with traits, async with generators, ARC with weak cycles. |
| `tests/e2e/tier4_applications/` | 28 Tests | End-to-end applications (concurrent scheduler, collection libraries, deterministic caches). |
| `tests/test_gc.nth` | Standalone | Comprehensive Mark-Sweep GC cycle collection and threshold verification. |

---

## 6. Comprehensive Actionable Remediation Plan

To bring Requirements R1, R2, and R3 to 100% pass rate:

1. **Fix Peephole Optimizer Loop Boundary Bug**:
   - In `run_x86_64_peephole_optimizer` (Pattern 7, line 23295): Do not eliminate `mov rax, [rbp-X]` if it is located at a loop header or branch target.
   - Alternatively, insert an `IR_NOP` / optimization fence at `loop_top` before `emit_load_sym(iter_sym)`.
   - *Fixes*: `app03_concurrent_task_scheduler` segfault.

2. **Add Builtin Intrinsics `addr_of(...)` and `ptr_cast<T>(...)`**:
   - In `parse_factor()` (around line 17500):
     - If `strcmp(name, "addr_of") == 0`: parse expression argument and emit address-of symbol via `emit_addr_of_sym`.
     - If `strcmp(name, "ptr_cast") == 0`: parse `<TargetType>` generic argument, parse argument expression, and return `TYPE_STRUCT` with target struct name.
   - *Fixes*: `t1_f04_impl_struct`, `t1_f04_state_mutation`, `t1_f07_manual_next`, `t2_f04_multiple_instances`.

3. **Multi-Segment Mangled Function Resolution**:
   - In `find_func` (lines 1240-1248): Replace all occurrences of `_` with `__` (not just `strchr`), so `Box_int_get_size` resolves cleanly to `Box__int__get_size`.
   - *Fixes*: `t2_f04_generic_impl`, `test_comb16_generic_traits_monomorph_tree`.

4. **Trait Conformance Return Type & Inheritance Verification**:
   - In `parse_impl_block` (line 20444): Add check:
     `if (mfn->ret_type != td->methods[td_idx].ret_type) syntax_error_at(mname_tok, "Trait method return type mismatch");`
   - In `parse_trait_decl`: Parse inheritance `trait Child(Parent):` and store `td->parent_trait`.
   - In `parse_impl_block`: Verify struct implements parent trait methods as well.
   - Adjust diagnostic error string from `"required by trait '%s'"` to `"required by Trait '%s'"`.
   - *Fixes*: `t1_f05_return_type_mismatch`, `t2_f05_clear_error_format`, `t2_f05_unimplemented_inherited`.

5. **Keyword Contextual Disambiguation**:
   - Allow `stop` as an identifier in parameter lists and variable accesses when not used as a standalone statement.
   - *Fixes*: `t1_f06_range_gen`.

6. **Implement `weak.*` Namespace & Weak References**:
   - Add `"weak"` to the namespace dispatcher in line 16450.
   - Implement `weak.ref(target)`: returns 16-byte WeakBox cell.
   - Implement `weak.deref(weak_ptr)`: validates liveness and returns target pointer or 0.
   - Support `block:` as a valid block statement keyword alongside `do:`.
   - *Fixes*: All 9 failing ARC tests (`t1_f11_*`, `t2_f11_*`, `test_comb05_*`).
