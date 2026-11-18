# Analysis of NTH Compiler Features

## 1. Memory Safety (Borrow Checker)
- **Current status**: Implemented in `src_nth/core/borrow_checker.nth`. Handles basic moves, shared borrows, mutable borrows, use-after-free, and use-after-move.
- **Improvement plan**: 
    - Review current logic for edge cases.
    - Improve error reporting.
    - Verify robust handling of lifetimes.

## 2. Concurrency (Actors)
- **Current status**: Implemented in `src_nth/core/memory_runtime.nth`. Basic actor spawning and message queuing exists.
- **Improvement plan**:
    - Enhance actor management.
    - Consider adding true "green thread" (coroutine) support to complement actors.
    - Ensure stability of message passing.

## 3. Macros (Metaprogramming)
- **Current status**: Implemented in `src_nth/core/macro_expander.nth`. Only basic registration and simple replacement exists.
- **Improvement plan**:
    - Implement argument substitution in `macro_expand_node`.
    - Improve macro definition structure.
