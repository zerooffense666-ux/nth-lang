## Summary
Describe the changes in this pull request and link any related issue(s).

## Category
- [ ] Compiler core (`src/native_compiler.c`, `compiler.nth`, `src_nth/`)
- [ ] Standard library (`lib/`)
- [ ] Tests (`tests/`)
- [ ] Documentation / Release tooling

## Verification Checklist
Please confirm the checks you ran locally before submitting:
- [ ] `make seed CFLAGS="-O2 -Wall -Wextra -Werror"` (zero compiler warnings)
- [ ] `make sovereign` (self-hosting deterministic fixed point verified)
- [ ] `make modular && python3 tests/modular/run_modular_tests.py` (`18/18` passed)
- [ ] `make e2e` (`331/331` passed)
- [ ] `python3 fuzzer.py --compiler ./nth --iterations 100 --seed 42` (`0` crashes)
- [ ] Added or updated tests covering any new syntax, pass, or stdlib API
