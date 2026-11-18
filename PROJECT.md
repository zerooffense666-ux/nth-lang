# Project: NTH Compiler Enhancement

## Architecture
The NTH compiler is a self-hosted project with a modular architecture:
- `src_nth/core/`: Compiler infrastructure (Lexer, Parser, AST, IR, Semantic Analysis, Memory Management).
- `src_nth/backends/`: Backend targets.
- `src_nth/cli/`: CLI entry point.
- `src_nth/jit/`: JIT support.
- `src_nth/tooling/`: Existing tooling support (LSP, Docs).

## Feature Inventory
| # | Feature | Description | Milestone | Source |
|---|---------|-------------|-----------|--------|
| 1 | Memory safety | Improve borrow checking | M1 | Request |
| 2 | Concurrency | Native support (Actors/Green threads) | M1 | Request |
| 3 | Macros | Compile-time metaprogramming | M1 | Request |
| 4 | PGO | Profile-Guided Optimization | M2 | Request |
| 5 | Modular backend | Backend interface/modularization | M2 | Request |
| 6 | LSP | Language Server Protocol | M3 | Request |
| 7 | Docs Gen | Automated doc generator | M3 | Request |

## Milestones
| # | Name | Scope | Dependencies | Status |
|---|------|-------|-------------|--------|
| 1 | Core Language | Memory safety, Concurrency, Macros | none | IN_PROGRESS |
| 2 | Optimizations | PGO (Instrumentation, Profiling, Feedback), Modular Backend (Registry Pattern) | M1 | IN_PROGRESS |
| 3 | Dev Experience | LSP, Documentation Gen | M2 | PLANNED |
| 4 | E2E | Final Integration & Test Pass | M1, M2, M3 | PLANNED |

## Interface Contracts
### Backend System
- `Backend` trait: `initialize(config)`, `emit_object(ir)`, `finalize()`
- Registry: `register_backend(name, backend_instance)`, `get_backend(name)`

### PGO System
- `InstrumentationPass`: `insert_probes(ir)`
- `ProfileFeedbackPass`: `read_profile(file)`, `apply_optimization(ir, profile)`

## Code Layout
(Standard NTH project structure)
