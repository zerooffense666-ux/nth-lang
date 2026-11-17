# BRIEFING — 2026-11-12T12:55:00Z

## Mission
Probe the NTH codebase and produce comprehensive specifications and architectural gap analysis for Requirements R4 (Optimizer CSE & Compiler Tooling: LSP & DWARF) and R7 (Silicon-Ceiling Physical Engine & Escape Analysis).

## 🔒 My Identity
- Archetype: spec_miner
- Roles: Specification Miner
- Working directory: /home/zero/Documents/NTH/NTH-binary/.agents/teamwork/spec_miner_survey_2
- Original parent: 2fe31213-7a18-4d60-b971-4c986cd45822
- Milestone: survey

## 🔒 Key Constraints
- Zero External Runtime Dependencies in compiled binaries.
- Backward compatibility: keep Mark-Sweep GC as default, preserve existing CLI commands/targets/semantics.
- No regressions across targets (linux, windows, macos, macos-arm64, arm64, apk, wasm, all).
- Read-only during discovery: do NOT implement anything — discover and document specifications.
- Write detailed survey report to survey_report_opt_tooling.md and handoff.md.

## Current Parent
- Conversation ID: 2fe31213-7a18-4d60-b971-4c986cd45822
- Updated: 2026-11-12T12:55:00Z

## Task Summary
- **What to build**: Extract exact specifications and architectural gap analysis for Optimizer CSE, Compiler Tooling (LSP Server & DWARF Debug Info), and Silicon-Ceiling Physical Engine & Escape Analysis (R4 & R7).
- **Success criteria**: Comprehensive survey covering IR structure, optimizer passes, CSE mechanics, LSP JSON-RPC protocol, DWARF debug emission for gdb, branchless cmov/csel lowering, align(64) & prefetch, hardware.* intrinsics, and escape analysis.
- **Interface contracts**: ORIGINAL_REQUEST.md Requirements R4 & R7
- **Code layout**: src/native_compiler.c, src/nth_ir.h, bootstrap/*.py

## Key Decisions Made
- Completed systematic empirical and code-level probing of `src/nth_ir.h` and `src/native_compiler.c`.
- Verified missing CSE via `--dump-ir` inspection showing duplicate loads and subexpressions.
- Verified missing ELF Section Header Table and DWARF sections via `readelf -S` and `objdump -t`.
- Detailed the JSON-RPC 2.0 stdio server architecture for `--lsp`.
- Defined branchless lowering, 64-byte struct cache alignment, prefetch hints, and the `hardware.*` intrinsics namespace.
- Specified intra-procedural escape analysis for stack-allocating non-escaping structs and variant types.

## Artifact Index
- survey_report_opt_tooling.md — Detailed specification & gap report for R4 & R7
- handoff.md — Handoff report for parent orchestrator
- progress.md — Liveness & task execution tracker
- DISPATCH.md — Stored dispatch instructions
