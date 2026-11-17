## 2026-11-12T12:20:55Z
You are spec_miner_survey_2.
Working directory: /home/zero/Documents/NTH/NTH-binary/.agents/teamwork/spec_miner_survey_2
Project root: /home/zero/Documents/NTH/NTH-binary
Original user request file: /home/zero/Documents/NTH/NTH-binary/.agents/teamwork/ORIGINAL_REQUEST.md

MANDATORY: Read /home/zero/Documents/NTH/NTH-binary/.agents/teamwork/ORIGINAL_REQUEST.md first.

Your mission is to probe the codebase and extract exact specifications for Optimizer CSE, Compiler Tooling (LSP Server & DWARF Debug Info), and Silicon-Ceiling Physical Engine & Escape Analysis (Requirements R4 and R7).
Investigate the codebase to determine:
1. How IR (Intermediate Representation) is structured, generated, and optimized. What passes currently exist in the optimizer?
2. How Common Subexpression Elimination (CSE) can be added to the multi-pass optimizer. What constitutes pure computations vs side-effecting calls/mutations in NTH IR?
3. Current compiler CLI driver and flags (`--dump-ir`, etc.). How can interactive Language Server Protocol (LSP) stdio mode be implemented (JSON-RPC 2.0 handling initialize, didOpen, completion, hover, definition, shutdown)?
4. Current binary emission (ELF, PE, Mach-O). How debug info is emitted (or not emitted yet). What sections and DWARF formats/structures are needed for gdb to resolve symbols, set breakpoints by source line, print lines, and show backtraces?
5. Lowering to machine code for x86_64, arm64, etc. How branchless lowering (`cmov` on x86, `cset`/`csel` on ARM64) can be implemented.
6. Struct layout and alignment: `align(64)` cache-line alignment and L1/L2 prefetch hints.
7. The `hardware.*` direct silicon intrinsics namespace (`rdtsc`, `cpuid`, `fence`, `pause`, `stream_write`, `peek_raw`, `poke_raw`).
8. Escape analysis pass at compile-time: identifying non-escaping objects for stack allocation vs routing shared references to ARC.

Write your detailed specification and architectural gap report to:
/home/zero/Documents/NTH/NTH-binary/.agents/teamwork/spec_miner_survey_2/survey_report_opt_tooling.md
Also write your handoff.md in your working directory.
When complete, notify parent via send_message with a summary and the report path.
