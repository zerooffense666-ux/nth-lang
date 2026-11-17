# Project Orchestration Plan: NTH Compiler Parity & Feature Completion

## Objectives
Bring NTH compiler (`nth`) to full language, optimizer, standard library, debugging/IDE tooling, and cross-OS graphical parity with zero external runtime dependencies and zero regressions across existing targets and test suites.

## Requirements Breakdown
- **R1: Type System Extensions** (Generics for functions/structs, Traits/Interfaces, conformance checks, polymorphism/dispatch)
- **R2: Generators, Iterators & Async/Await** (`yield` iterators/generators with stateful resumption, native `async`/`await` non-blocking runtime integration)
- **R3: ARC / Reference Counting GC Mode** (retain Mark-Sweep default, add deterministic ARC mode with cycle handling)
- **R4: Optimizer CSE, LSP Server & DWARF** (IR CSE pass, stdio JSON-RPC LSP with diagnostics/completion/hover/definition, DWARF debug info for gdb backtrace/breakpoints)
- **R5: Modular Stdlib, HTTP Client/Server & Regex** (`stdlib.nth` modules, zero-dep HTTP server/client, zero-dep regex engine with matching/captures/replace)
- **R6: Cross-OS Windowing, PNG Loader & TTF Renderer** (X11 & Windows Win32 event loops + headless fallback, pure PNG decoder to RGBA, TTF/OTF font rasterizer)
- **R7: Silicon-Ceiling & Escape Analysis** (cmov/cset lowering, align(64) + prefetch, `hardware.*` intrinsics, stack allocation escape analysis)

## Phases
1. **Phase 0: Survey & Discovery**
   - Dispatch 3 parallel Explorers / Spec Miners to examine codebase layout, existing compiler architecture, parser/IR/codegen pipelines, and existing test suites.
   - Map exact feature delta and dependencies.
2. **Phase 1: Project Blueprint & Dual Track Setup**
   - Merge findings into `/home/zero/Documents/NTH/NTH-binary/PROJECT.md`.
   - Setup E2E Testing Track Orchestrator (requirements-driven, opaque-box, Tiers 1-4).
   - Decompose implementation into 3-7 modular milestones with strict interface contracts.
3. **Phase 2: Milestone Implementation & Verification**
   - Delegate each milestone to sub-orchestrators running the full cycle (Explorer -> Worker -> Reviewers -> Challengers -> Forensic Auditor).
   - Enforce zero external runtime dependencies and binary veto on audit integrity violations.
4. **Phase 3: Final Acceptance & Adversarial Hardening**
   - Wait for `TEST_READY.md` from E2E Testing Track.
   - Run 100% E2E test verification across all tiers (Tiers 1-4).
   - Phase 2 hardening (Tier 5 adversarial coverage with Challenger-led cycle).
5. **Phase 4: Synthesis & Reporting**
   - Confirm all acceptance criteria met with zero regressions.
   - Hand off to Sentinel.
