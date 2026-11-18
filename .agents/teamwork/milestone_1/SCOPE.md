# Scope: M1 (Core Language)

## Architecture
- `src_nth/core/borrow_checker.nth`: Memory safety enforcement
- `src_nth/core/memory_runtime.nth`: Memory runtime
- New: Concurrency / Macros systems

## Feature Inventory
| # | Feature | Description | Status |
|---|---------|-------------|--------|
| 1 | Memory safety | Borrow checker improvement | IN_PROGRESS |
| 2 | Concurrency | Actor/Green thread implementation | PLANNED |
| 3 | Macros | Compile-time metaprogramming | PLANNED |

## Milestones
| # | Name | Scope | Dependencies | Status |
|---|------|-------|-------------|--------|
| 1 | Memory Safety | Implement lifetime/scope tracking | none | IN_PROGRESS |
| 2 | Concurrency | Implement concurrency | M1 | PLANNED |
| 3 | Macros | Implement macro system | M2 | PLANNED |
