# Changes Document

## Phase 3: PGO Application Pass
- Implemented `opt_pass_pgo` in `src_nth/core/ir_opt.nth`.
- Added logic to read `profile.dat` and map `IR_PGO_PROBE` counts to basic blocks.
- Added PGO pass to the optimization loop in `nth_ir_optimize`.
- Used `syscall` to read `profile.dat`.
- Documentation updated.
