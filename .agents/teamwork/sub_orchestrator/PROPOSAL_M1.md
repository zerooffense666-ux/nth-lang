# Design Proposals for M1 Core Language

## 1. Memory Safety: Borrow Checker Enhancements
- **Goal**: Transition from simple state-tracking to lifetime-aware borrow checking.
- **Proposal**:
    - Introduce `Lifetime` structures in AST nodes.
    - Implement a `ScopeTree` in `src_nth/core/` to track variable lifetime boundaries.
    - Enhance `bc_borrow_shared` and `bc_borrow_mut` to validate lifetimes against `ScopeTree`.

## 2. Concurrency: Actor Model Integration
- **Goal**: Native support for lightweight concurrent tasks.
- **Proposal**:
    - Introduce `Actor` struct in runtime.
    - Add `spawn_actor` keyword to `lexer.nth` and `parser.nth`.
    - Implement a message queue system in `src_nth/core/memory_runtime.nth`.

## 3. Compile-time Macros
- **Goal**: Metaprogramming capability.
- **Proposal**:
    - Introduce `macro` keyword in parser.
    - Create `src_nth/core/macro_expander.nth` to process macros before semantic analysis.
    - Macros operate on AST nodes, replacing them with expanded AST trees.
