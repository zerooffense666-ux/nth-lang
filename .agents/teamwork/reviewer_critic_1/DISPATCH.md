## 2026-11-18T04:16:34Z
Debug the Macro parsing issue in the NTH compiler for Milestone 1.
Issues identified:
1. Syntax error in `tests/test_macro.nth` macro definition.
2. Verify macro infrastructure.

Task:
1. Re-enable macro definition in `tests/test_macro.nth`.
2. Debug why it fails.
3. Fix syntax or implementation.
4. Verify with `./nth bootstrap .` and `./nth tests/test_macro.nth -run`.

Reference: /home/zero/Documents/NTH/NTH-binary/.agents/teamwork/implementer_1/handoff.md
Project: /home/zero/Documents/NTH/NTH-binary/PROJECT.md
