# Scope: M2 (Optimizations)

## Architecture
- `src_nth/backends/`: Backend modularization target.
- `src_nth/core/ir_opt.nth`: IR-level optimizations for PGO integration.

## Feature Inventory
| # | Feature | Description | Status |
|---|---------|-------------|--------|
| 1 | PGO | Profile-Guided Optimization | PLANNED |
| 2 | Modular backend | Define backend interface | PLANNED |

## Milestones
| # | Name | Scope | Dependencies | Status |
|---|------|-------|-------------|--------|
| 1 | Backend Mod | Define interface, migrate backends | M1 (Done) | IN_PROGRESS |
| 2 | PGO | Instrument code, apply profiling | M2-1 | PLANNED |
