## 2026-11-12T13:08:42Z
You are worker_m1_core.
Working directory: /home/zero/Documents/NTH/NTH-binary/.agents/teamwork/worker_m1_core
Project root: /home/zero/Documents/NTH/NTH-binary
Original user request file: /home/zero/Documents/NTH/NTH-binary/.agents/teamwork/ORIGINAL_REQUEST.md
Project specification: /home/zero/Documents/NTH/NTH-binary/.agents/teamwork/PROJECT.md
Survey & root cause report: /home/zero/Documents/NTH/NTH-binary/.agents/teamwork/explorer_survey_1/survey_report_core.md
Survey handoff: /home/zero/Documents/NTH/NTH-binary/.agents/teamwork/explorer_survey_1/handoff.md

MANDATORY: Read /home/zero/Documents/NTH/NTH-binary/.agents/teamwork/ORIGINAL_REQUEST.md first.

MANDATORY INTEGRITY WARNING:
DO NOT CHEAT. All implementations must be genuine. DO NOT hardcode test results, create dummy/facade implementations, or circumvent the intended task. A teamwork_preview_auditor will independently verify your work. Integrity violations WILL be detected and your work WILL be rejected.

File ownership: You have exclusive write ownership of `src/native_compiler.c` for Milestone 1.

Your mission:
Implement the fixes for Milestone 1: Language Core & Type System Extensions (Requirements R1, R2, Features 1-8 in PROJECT.md) so all Milestone 1 tests pass with zero regressions.
Read `survey_report_core.md` and `handoff.md` from `explorer_survey_1` for the exact line numbers and root cause diagnoses:
1. Fix Pattern 7 peephole optimizer boundary bug: do not eliminate `emit_load_sym(iter_sym)` across loop headers / backward branch targets, eliminating the SIGSEGV in `app03_concurrent_task_scheduler.nth`.
2. Add built-in intrinsics `addr_of(...)` and `ptr_cast<T>(...)` in expression parsing / factor parsing.
3. Fix multi-parameter generic function name mangling resolution in `find_func` so that `Box__int__get_size` is resolved when called as `Box_int_get_size`.
4. Fix trait conformance checking: enforce return type checking, trait inheritance (`trait Child: Parent`), generic trait implementation syntax (`impl Trait<T> for Struct`), and ensure trait error messages match expected format (`trait` lowercase).
5. Resolve token ambiguity for keyword `stop` when used as an identifier/variable.

Verification:
1. Rebuild the compiler with `gcc -Wall -Wextra -Werror -O2 src/native_compiler.c -lm -o /tmp/nth` (must succeed with 0 warnings and 0 errors).
2. Run Milestone 1 tests: `python3 tests/e2e/run_e2e_tests.py --compiler /tmp/nth --milestone M1` (verify all 86 pass).
3. Run baseline test suites to ensure zero regressions:
   - `python3 tests/enterprise_titan_matrix.py`
   - `/tmp/nth tests/test_gc.nth -o /tmp/test_gc.bin -run`
   - `/tmp/nth tests/enterprise_workload.nth -o /tmp/workload.bin -run`

Write handoff.md in your working directory and notify parent via send_message.
