# Contributing to NTH

Thank you for your interest in contributing to NTH!

## Prerequisites
- Linux x86_64 host with `gcc`, `python3`, `node` (for WASM checks), `libsqlite3.so.0`, and `libcurl.so.4`.

## Local Development & Verification
```bash
# 1. Build host seed compiler (0 warnings required)
make seed

# 2. Verify pure-NTH self-hosting fixed-point bootstrap
make sovereign

# 3. Build and test modular pure-NTH compiler
make modular
python3 tests/modular/run_modular_tests.py

# 4. Run full E2E suite & fuzzer
make e2e
python3 fuzzer.py --compiler ./nth --iterations 100 --seed 42
```

## Guidelines
- Do not commit built compiler binaries (`nth`, `nth-sovereign`, `nth-modular`, `*.bin`, `*.elf`, `*.o`, `*.so`), generated PDFs (`*.pdf`), release packages (`dist/`), or temporary caches (`.nth_cache/`, `fuzz_crashes/`).
- Keep `gcc -O2 -Wall -Wextra -Werror` warning-free on [src/native_compiler.c](src/native_compiler.c).
- Add tests under [tests/](tests/) for any new compiler pass or standard library module.
