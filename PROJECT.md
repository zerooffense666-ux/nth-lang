# Project: NTH Sovereign Self-Hosted Language
# Scope: 4-Pillar Engineering Roadmap (Self-Hosted, Rust-Safe, Assembly-Fast, SPARK-Secured)

## Architecture
- **Host Seed Compiler:** `src/native_compiler.c` + `src/nth_ir.h` (`./nth`)
- **Stage-2 Subset Sovereign Compiler:** `compiler.nth` (`./nth-sovereign`)
- **Modular Pure-NTH Full Compiler:** `src_nth/main.nth` + 45 pure-NTH modules (`./nth-modular`)
- **Standard Library:** `lib/` (Native Linux syscall networking, epoll, TLS, SQLite3/libcurl FFI, tensor/SIMD, drivers)

## 4-Pillar Roadmap
| Milestone | Name | Scope & Target | Dependencies | Status |
|---|---|---|---|---|
| **A** | **100% Pure-NTH Self-Hosting (`src_nth/` Parity)** | Modular compiler (`src_nth/main.nth`, 38 modules) compiles itself to a 3-stage bit-for-bit identical Pure-NTH `-O2` fixed point (`Gen3 == Gen4 == Gen5`) with full language parity (`structs`, `arrays`, `strings`, `global`, `import`, `file.*`, `raw.*`, `syscall`, `cli`, `lsp`, etc.) | none | **DONE** |
| **B** | **Assembly-Class Speed (`RegAlloc + Inliner`)** | Linear-scan register allocator (`x86_64/codegen.nth`), hot-function inlining, loop strength reduction & SIMD auto-vectorization | A | **DONE** |
| **C** | **Rust-Style Memory & Concurrency Safety** | Explicit `unsafe:` blocks (`raw.*`, `peek`/`poke`, `syscall`, `asm`, `ffi.*`), CFG/IR-level affine ownership & scope-aware borrow checker | A | **DONE** |
| **D** | **SPARK-Inspired Formal & Runtime Security** | Checked integer overflow traps by default, strict `[net]`/`[fs]`/`[raw]`/`[sys]` capability sandboxing, sound SMT/`refine` contract verification (`pre`/`post`/`invariant`) | A, C | **DONE** |

## Milestone A Task Breakdown (100% Self-Hosting `src_nth/`)
| # | Task | Target Files | Status |
|---|---|---|---|
| A1 | Function-scoped borrow checker isolation (fix cross-function `buf` state leak) | `src_nth/core/borrow_checker.nth` | **DONE** |
| A2 | Full AST/IR/x86_64 & host seed parity for `src_nth/` self-compilation (peephole operand guard, per-fn stack frames, >6 SysV stack args, per-fn global/local & struct/array field inference, `NTHARRAY` tagging, 32MB array mmap, `ir_opt` DCE/compact fixes) | `src/native_compiler.c`, `src_nth/cli/repl.nth`, `src_nth/core/parser_stmt.nth`, `src_nth/core/ir_builder.nth`, `src_nth/core/ir_opt.nth`, `src_nth/backends/x86_64/codegen.nth` | **DONE** |
| A3 | 3-Generation Pure-NTH `-O2` Deterministic Bootstrap Ladder (`Gen3 == Gen4 == Gen5`) | `build_modular_sovereign.sh`, `Makefile` (`modular-sovereign`) | **DONE** |
| A4 | Full verification across seed (`-Werror`), sovereign subset, modular (15/15), Gen4 tests, E2E (331/331), and fuzzer (100 iters) | `tests/modular/run_modular_tests.py`, `tests/e2e/run_e2e_tests.py`, `fuzzer.py` | **DONE** |

## Milestone B Task Breakdown (Assembly-Class Speed: `RegAlloc + Inliner`)
| # | Task | Target Files | Status |
|---|---|---|---|
| B1 | Hot-function inlining (`opt_pass_inline` with pooled O(1) `OptVregMap`, `__inl_*` local prefixing, label/return lowering) | `src_nth/core/ir_opt.nth` | **DONE** |
| B2 | Copy propagation, constant folding, algebraic identities, power-of-2 strength reduction, 64-slot store-to-load CSE, `__inl_*` DSE/DCE, redundant move/jump elimination | `src_nth/core/ir_opt.nth` | **DONE** |
| B3 | Loop-Invariant Code Motion (`opt_pass_loop_strength_reduce`) & AVX2 array map/sum auto-vectorization (`opt_pass_auto_vectorize`, `simd.*` intrinsics, `vmovdqu`/`vpaddq`/`vpsubq`/`vpmulld` + `__nth_rt_vec_*` runtime) | `src_nth/core/ir_opt.nth`, `src_nth/core/ir_builder.nth`, `src_nth/backends/x86_64/codegen.nth` | **DONE** |
| B4 | Linear-scan register allocator (`X86RegState g_ra`, liveness + backedge extension, `crosses_call` barriers, `{rbx, r12..r15}` & `{r8..r10}` assignment, `r11` global scratch, basic-block `rax` forwarding, safe peephole & >32-field C-seed fix) | `src_nth/backends/x86_64/codegen.nth`, `src_nth/core/ir.nth`, `src/native_compiler.c`, `tests/modular/test_milestone_b_opt.nth`, `tests/modular/run_modular_tests.py` | **DONE** |

## Milestone C Task Breakdown (Rust-Style Memory & Concurrency Safety)
| # | Task | Target Files | Status |
|---|---|---|---|
| C1 | Explicit `unsafe:` / `unsafe fn` blocks & `&mut` syntax + IR markers (`TOK_UNSAFE`, `AST_STMT_UNSAFE`, `IR_UNSAFE_BEGIN`..`IR_MOVE`) | `src_nth/core/token.nth`, `src_nth/core/ast.nth`, `src_nth/core/parser_expr.nth`, `src_nth/core/parser_stmt.nth`, `src_nth/core/ir.nth`, `src_nth/core/ir_builder.nth` | **DONE** |
| C2 | Scope-aware & branch/loop-merging borrow checker (`BCScopeFrame`, dangling ref check, NLL dead-borrow release, `spawn` safety, `--strict-unsafe` boundary check) | `src_nth/core/borrow_checker.nth` | **DONE** |
| C3 | CFG/IR-level affine ownership & concurrency `spawn` verifier (`cfg_verify_program`, `cfg_strip_safety_markers`) + `IR_ADDR_OF` x86-64 codegen & IR op >= 108 handling | `src_nth/core/cfg_ownership.nth`, `src_nth/backends/x86_64/codegen.nth`, `src_nth/core/ir_opt.nth` | **DONE** |
| C4 | CLI safety flags (`check`, `--borrow-check` / `--affine-check`, `--strict-unsafe` / `--safe`) & Milestone C safety/CLI/ownership/concurrency verification | `src_nth/cli/args.nth`, `src_nth/main.nth`, `tests/modular/test_milestone_c_safety.nth`, `tests/modular/test_milestone_c_cli.py`, `tests/modular/run_modular_tests.py` | **DONE** |

## Milestone D Task Breakdown (SPARK-Inspired Formal & Runtime Security)
| # | Task | Target Files | Status |
|---|---|---|---|
| D1 | Checked signed 64-bit integer overflow & div-by-zero traps by default (`__nth_rt_overflow_trap`, `__nth_rt_panic_msg`, `IR_PANIC`, `--wrapping` / `--no-overflow-checks` opt-out, overflow-safe constant folding) | `src_nth/backends/x86_64/codegen.nth`, `src_nth/core/ir_opt.nth`, `src_nth/cli/args.nth`, `src_nth/main.nth` | **DONE** |
| D2 | Strict `[net]` / `[fs]` / `[raw]` / `[sys]` / `[pure]` capability sandboxing with fixed-point transitive callgraph propagation & `--sandbox` / `--strict-caps` mode | `src_nth/core/parser_stmt.nth`, `src_nth/core/security_verifier.nth` | **DONE** |
| D3 | Sound interval abstract interpretation & contract verification (`refine`, `pre`, `post` on `result`, loop `invariant`, parameter refinements `int{!= 0}` / `int{0..N}` / `int{self > 0}`) with static discharge & runtime traps | `src_nth/core/parser_stmt.nth`, `src_nth/core/ir_builder.nth`, `src_nth/core/security_verifier.nth`, `src_nth/tooling/smt_verifier.nth` | **DONE** |
| D4 | Milestone D in-tree & CLI security verification suites (`test_milestone_d_security.nth`, `test_milestone_d_cli.py`) & full bootstrap fixed-point verification | `tests/modular/test_milestone_d_security.nth`, `tests/modular/test_milestone_d_cli.py`, `tests/modular/run_modular_tests.py` | **DONE** |

## Interface Contracts
### Modular Compiler Pipeline (`src_nth/main.nth`)
- `import_engine_load_file` -> `parse_program` -> `macro_expand` -> `populate_registry` -> `run_compile_time_borrow_checker` -> `sec_verify_program` -> `ast_to_ir` -> `cfg_verify_program` -> `nth_ir_optimize_level` -> `escape_analyze_program` -> `x86_codegen_program` -> `craft_elf64_binary`
### Deterministic Self-Hosting & Benchmark Verification (Latest Recorded Run)
- `make seed CFLAGS="-O2 -Wall -Wextra -Werror"`: PASS (0 warnings, 0 errors)
- `make modular`: `149922 tokens across 40 files`, `21405 intermediate 3AC optimizations`, `1754 AST constant-folding & strength-reduction optimizations`, `508 zero-latency machine code optimizations`, `1946014 code bytes, 1516152 data bytes`
- `make modular-sovereign` (`src_nth/main.nth`):
  - `Gen2 == Gen3 == Gen4 == Gen5` (Pure-NTH `-O2` self-hosted fixed point): SHA-256 `16f8bc6d2fee2ca5e8df54de46a4d3426866df60e327d2ea9841b7eacb6a8f48`
  - `Gen4` verified compiling & executing `test_fn(42)`, `test_fib(55)`, `test_args`, `test_slice`
- `python3 tests/modular/run_modular_tests.py`: 18/18 PASS (0 failed; includes `milestone_b_opt`, `milestone_c_safety`, and `milestone_d_security`)
- `python3 tests/modular/test_milestone_d_cli.py`: 12/12 PASS (0 failed)
- `python3 tests/modular/test_milestone_c_cli.py`: 12/12 PASS (0 failed)
- `python3 tests/concurrency/test_concurrency.py`: 4/4 PASS (100.0%)
- `make e2e`: 331/331 PASS (100.0%, `19.48s`)
- **Benchmarks (`./nth-modular`, 5 runs):**
  - `hot_add` 20M loop: pre-Milestone-B baseline `72.89ms` -> `-O0` `65.71ms` (min `64.40ms`) -> `-O2` `44.52ms` (min `43.24ms`, ~1.64x faster vs baseline)
  - `vec` 1M int64 array map (`c[i] = a[i] + b[i]`) + sum reduction x 20 iters: `-O0` `152.72ms` (min `150.54ms`) -> `-O2` AVX2 `32.92ms` (min `30.51ms`, ~4.64x faster)
