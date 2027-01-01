# Security Policy

## Supported Versions

| Version | Supported | Notes |
| --- | --- | --- |
| `5.0.x` | Yes | Current reference compiler (`src/native_compiler.c`), sovereign bootstrap (`compiler.nth`), and modular compiler (`src_nth/`) |
| `< 5.0` | No | Unsupported legacy builds |

## Reporting a Vulnerability

If you discover a security vulnerability in the NTH compiler, runtime, FFI bindings, or standard library:

1. **Do not** open a public GitHub issue with exploit details or crash inputs that could put users at risk.
2. Report the finding privately via **GitHub Security Advisories** ("Report a vulnerability" under the repository's **Security** tab), or contact the maintainers through the repository's private security contact channel.
3. Include:
   - Affected component (`src/native_compiler.c`, `compiler.nth`, `src_nth/`, `lib/`, etc.)
   - Minimal reproduction `.nth` source or compiler invocation flags
   - Observed behavior (e.g., crash, out-of-bounds memory access, miscompilation, FFI handle misuse) and expected safe behavior
   - Host OS, architecture (`uname -a`), and `gcc --version`

## Security Hardening Notes

- Keep `gcc -O2 -Wall -Wextra -Werror` clean on `src/native_compiler.c`.
- Do not bypass FFI handle registration checks (`ffi.open`, `ffi.sym`, `ffi.close`) or parser recursion depth limits.
- Run the adversarial suites (`tests/adversarial/adversarial_challenge_m_core.py`, `tests/adversarial/adversarial_challenge_m3_ffi.py`, `tests/test_challenger_m1.py`) and fuzzer (`fuzzer.py`) when modifying parser, codegen, JIT, or FFI paths.
