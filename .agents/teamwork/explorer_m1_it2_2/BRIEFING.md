# BRIEFING — 2026-11-17T22:52:00Z

## Mission
Investigate and design exact fix strategies for:
1. Global scoping semantics (`global <var>` requirement in NTH) across `token.nth`, `types.nth`, `ast.nth`, `ir.nth`, `memory_runtime.nth`, and other modules.
2. Statement block parsing in `parser_stmt.nth` (multi-statement block loop for `parse_decl_func`, `parse_stmt_while`, `parse_stmt_for`, and `parse_stmt_if`).
Provide concrete diffs and step-by-step guidance for Worker M1 Iteration 2.

## 🔒 My Identity
- Archetype: explorer
- Roles: [investigator, synthesizer]
- Working directory: /home/zero/Documents/NTH/NTH-binary/.agents/teamwork/explorer_m1_it2_2
- Original parent: 4e73dba2-57bd-46f2-9bc6-733c6e32418c
- Milestone: Milestone 1 Iteration 2 (Remediation Analysis)

## 🔒 Key Constraints
- Read-only investigation — do NOT implement / modify source code files directly.
- Formulate exact global declarations or lookup functions needed across all modules.
- Design multi-statement block loop for `parser_stmt.nth`.
- Provide concrete code diffs and step-by-step guidance in handoff.md.
- Notify parent via send_message.

## Current Parent
- Conversation ID: 4e73dba2-57bd-46f2-9bc6-733c6e32418c
- Updated: 2026-11-17T22:52:00Z

## Investigation State
- **Explored paths**:
  - `src/native_compiler.c`: symbol lookup (`find_symbol`, `get_or_alloc_var_sym`), linear scan register allocation (`run_linear_scan_reg_alloc`), block parsing (`parse_block`).
  - `src_nth/core/token.nth`: all 107 `TOK_*` constants and keyword dictionaries.
  - `src_nth/core/types.nth`: all 14 `TYPE_*` constants.
  - `src_nth/core/ast.nth`: all 35 `AST_*` node kinds.
  - `src_nth/core/ir.nth`: all 75 `IR_*` opcodes.
  - `src_nth/core/memory_runtime.nth`: `g_mem_rt`, `NTH_GC_MAGIC`, `NTH_ARC_MAGIC`, `arc_break_cycles`.
  - `src_nth/core/lexer.nth`: `lexer_peek` ord() crash bug, `lexer_next_token`.
  - `src_nth/core/parser_stmt.nth`: block loops in `func`, `while`, `for`, `if`, `struct`, `enum`.
  - `src_nth/core/ir_opt.nth`: CSE pass implementation.
  - `compiler.nth`: lines 1605-1607 bypass removal.
- **Key findings**:
  - In `src/native_compiler.c`, `run_linear_scan_reg_alloc` scans function bodies before statements are parsed, creating local symbols for any identifier not declared in `fn_declared_globals`.
  - If a function references a global without `global <var>`, `find_symbol` resolves it to an uninitialized local stack/register slot.
  - At module level, declaring `global VAR = val` marks `explicit_global = 1`, and inside functions `global VAR` registers the symbol in `fn_declared_globals`, ensuring proper global pointer dereferencing.
  - In `parser_stmt.nth`, premature `ruk` statements cut off block parsing after 1 statement. Indentation-aware `parse_block_statements(c, parent_col)` accurately parses all multi-statement blocks and nested loops/conditionals.
  - `lexer_peek` had `ord(lex.src[idx])`; since `s[idx]` already yields ASCII integer bytes, `ord` dereferenced ASCII as memory pointer -> SIGSEGV. Fixed to `lex.src[idx]`.
  - Empirically validated CSE pass and cycle breaker on standalone test harness.
- **Unexplored areas**: None for M1. All defects fully investigated and remediated with working prototypes.

## Key Decisions Made
- Formulate exact module-by-module `global` declarations that keep all function global counts well within the compiler limit of 64.
- Provide a robust, reusable `parse_block_statements(c, parent_col)` for `parser_stmt.nth`.
- Provide complete unified `.patch` format and code diffs in `handoff.md`.

## Artifact Index
- DISPATCH.md — incoming dispatch log
- BRIEFING.md — situational awareness
- progress.md — liveness heartbeat
- handoff.md — final analysis and remediation plan with diffs
