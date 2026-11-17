# BRIEFING — 2026-11-17T17:38:26Z

## Mission
Probe and document specifications, architecture, and implementations for all emitters, targets, and dynamic execution engines in src/native_compiler.c and related backend sources.

## 🔒 My Identity
- Archetype: specification-miner
- Roles: Backends & JIT Spec Miner
- Working directory: /home/zero/Documents/NTH/NTH-binary/.agents/teamwork/explorer_survey_backends
- Original parent: bee27eee-9119-4010-b757-1db6a8e882d6
- Milestone: Phase 0 (Scope Survey & Feature Inventory)

## 🔒 Key Constraints
- Read ORIGINAL_REQUEST.md before starting work.
- Probe In-Memory JIT & Dynamic Code Engines (R3): --jit, --adaptive-jit, --hot-reload, native ABI calling conventions, function pointer invocation, trampoline mechanics.
- Probe Polyglot Target Emitters (R4): PTX, SPIR-V, UEFI, Multiboot2, RISC-V (rv32i, rv64gc), EVM, eBPF, Python C-Ext, Node.js Native Addon, Android APK.
- Probe Native Codegen Architecture: x86_64, ARM64/AArch64 machine code generation, Binary formats (ELF, Mach-O, PE32+, WASM).
- Modular decomposition proposal for src_nth/ (e.g. src_nth/jit/, src_nth/backends/...).
- Maintain progress in progress.md with timestamps.
- Report exact signatures, opcodes, data formats, and logic flow in handoff.md.
- Send completion message to parent via send_message.
- Do NOT implement anything — read-only spec miner.

## Current Parent
- Conversation ID: 4e73dba2-57bd-46f2-9bc6-733c6e32418c
- Updated: 2026-11-17T18:25:59Z

## Task Summary
- **What to build**: Specification inventory and architectural map of all emitters, targets, and JIT dynamic execution engines in NTH compiler.
- **Success criteria**: Comprehensive feature tables, edge cases, exact opcodes/signatures/data formats, and modular decomposition proposal for self-hosting in src_nth/.
- **Interface contracts**: /home/zero/Documents/NTH/NTH-binary/.agents/teamwork/ORIGINAL_REQUEST.md, PROJECT.md
- **Code layout**: /home/zero/Documents/NTH/NTH-binary/.agents/teamwork/PROJECT.md

## Key Decisions Made
- Investigated src/native_compiler.c (34,031 lines) and src/nth_ir.h (1,780 lines).
- Successfully identified all 18 targets in CompilationTarget enum (TARGET_LINUX_ELF64 through TARGET_SPIRV).
- Mapped all dynamic execution engines (In-Memory JIT, Adaptive JIT, RAM trampoline hot-reloader, and time-travel execution).
- Mapped all 14 polyglot and omni-target crafters (PTX, SPIR-V, UEFI, Kernel Multiboot1/2, RISC-V 32/64, EVM, eBPF, Python C-Ext, Node.js N-API, Android APK, Verilog, OpenQASM, ZK-SNARK R1CS, ChaCha20 RAM bundle).
- Mapped native codegen architecture (x86_64, ARM64, ELF64, PE32+, Mach-O, WASM) and DWARF 4 debug generation.
- Formulated clean modular decomposition for self-hosted sovereign port in src_nth/backends/ and src_nth/jit/.

## Artifact Index
- DISPATCH.md — Dispatch assignment and instructions
- progress.md — Liveness heartbeat and progress log
- handoff.md — Final comprehensive survey report
