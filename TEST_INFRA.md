# E2E Test Infra: Sovereign Self-Hosted NTH Compiler

## Test Philosophy
- Opaque-box, requirement-driven verification derived directly from `ORIGINAL_REQUEST.md` and `PROJECT.md`.
- Absolute zero reliance on internal C structures or legacy compiler artifacts.
- Methodology: Category-Partition + Boundary Value Analysis + Pairwise Combinatorial Testing + Real-World Workload Testing across 4 rigorous tiers.

## Feature Inventory & Test Coverage Mapping
| # | Feature | Source (Requirement) | Tier 1 | Tier 2 | Tier 3 | Tier 4 |
|---|---------|---------------------|:------:|:------:|:------:|:------:|
| 1 | Lexer & Tokenizer | ORIGINAL_REQUEST §R1 | 5 | 5 | ✓ | ✓ |
| 2 | AST & Grammar Parsing | ORIGINAL_REQUEST §R1 | 5 | 5 | ✓ | ✓ |
| 3 | Types & Trait Conformance | ORIGINAL_REQUEST §R1 | 5 | 5 | ✓ | ✓ |
| 4 | Generics Monomorphization | ORIGINAL_REQUEST §R1 | 5 | 5 | ✓ | ✓ |
| 5 | Coroutines & Concurrency | ORIGINAL_REQUEST §R2 | 5 | 5 | ✓ | ✓ |
| 6 | Memory Runtime (GC vs ARC) | ORIGINAL_REQUEST §R3 | 5 | 5 | ✓ | ✓ |
| 7 | NTH-IR & CSE Optimizer | ORIGINAL_REQUEST §R4 | 5 | 5 | ✓ | ✓ |
| 8 | CLI Matrix & Diagnostics | ORIGINAL_REQUEST §R2 | 5 | 5 | ✓ | ✓ |
| 9 | In-Memory REPL Shell | ORIGINAL_REQUEST §R2 | 5 | 5 | ✓ | ✓ |
| 10 | Dynamic JIT & Adaptive JIT | ORIGINAL_REQUEST §R3 | 5 | 5 | ✓ | ✓ |
| 11 | RAM Trampoline Hot-Reload | ORIGINAL_REQUEST §R3 | 5 | 5 | ✓ | ✓ |
| 12 | Polyglot Emitters (PTX, SPIR-V, APK, etc.) | ORIGINAL_REQUEST §R4 | 10 | 10 | ✓ | ✓ |
| 13 | Bare-Metal UEFI & OS Kernel | ORIGINAL_REQUEST §R4 | 5 | 5 | ✓ | ✓ |
| 14 | Security & ChaCha20 Bundler | ORIGINAL_REQUEST §R5 | 5 | 5 | ✓ | ✓ |
| 15 | Formal SMT Verifier | ORIGINAL_REQUEST §R5 | 5 | 5 | ✓ | ✓ |
| 16 | Package Manager (`nth pkg`) | ORIGINAL_REQUEST §R5 | 5 | 5 | ✓ | ✓ |
| 17 | LSP stdio Language Server | ORIGINAL_REQUEST §R4 | 5 | 5 | ✓ | ✓ |

## Test Architecture
- **Primary Unit Test Runner**: `./nth test` (runs all 72 automated test suites in `tests/`, pass/fail exit code 0).
- **Comprehensive E2E Runner**: `python3 tests/e2e/run_e2e_tests.py` (executes 330 end-to-end test cases across 4 tiers with output assertions).
- **Enterprise Titan Matrix**: `python3 tests/enterprise_titan_matrix.py` (7-phase stress, ABI, crypto, fuzzing, and deterministic self-hosting bootstrap ladder).
- **Cross-Platform Static Verifiers**:
  - `python3 tests/verify_pe.py` (PE32+ headers, imports, subsystem compliance).
  - `python3 tests/verify_macho_and_arm64.py` (Mach-O 64-bit headers, LC_MAIN, pagezero).
  - `python3 tests/test_borrow_checker_violations.py` (Negative compile-time borrow checking verification).
- **Fixed-Point Self-Hosting Determinism**: `./build_sovereign.sh` (pure sovereign NTH binary compiles `src_nth/` into a bit-for-bit identical next-generation executable: `cmp -s nth-sovereign nth_new_gen.bin`).

## Real-World Application Scenarios (Tier 4)
| # | Scenario | Features Exercised | Complexity |
|---|----------|--------------------|------------|
| 1 | Full Self-Hosting Bootstrap Ladder | Lexer, Parser, AST, Symbols, Types, Generics, IR, Codegen | High |
| 2 | In-Memory JIT Web Server & Routing | JIT, Networking, Sockets, Coroutines, Memory Runtime | High |
| 3 | GPU Compute Shader & SPIR-V Pipeline | PTX Emitter, SPIR-V 1.5, SIMD AVX2, Multi-Threading | High |
| 4 | Enterprise Package Packaging & SMT Formal Proof | Package Manager, Lockfiles, SHA-256, SMT Verifier, Intervals | High |
| 5 | Live Trampoline Hot-Reloading Game Loop | RAM Trampoline, mprotect, State Preservation, REPL Engine | High |

## Coverage Thresholds
- Tier 1: 17 × 5 = 85 tests (Feature Coverage - happy path isolated checks)
- Tier 2: 17 × 5 = 85 tests (Boundary & Corner Cases - limits, overflow, invalid inputs)
- Tier 3: ≥ 60 tests (Cross-Feature Pairwise Combinations)
- Tier 4: ≥ 100 tests (Real-World Enterprise & Bootstrap Scenarios)
- **Total E2E Tests**: 330 tests across all 4 tiers (100% passing threshold required).
