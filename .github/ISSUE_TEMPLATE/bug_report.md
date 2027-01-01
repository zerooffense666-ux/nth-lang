---
name: Bug report
about: Report a compiler crash, miscompilation, or standard library issue
title: "[Bug]: "
labels: bug
assignees: ""
---

## Summary
A clear and concise description of the bug.

## Minimal Reproduction
```nth
# Minimal .nth snippet or steps to reproduce
```

Compiler command used:
```bash
./nth repro.nth -o /tmp/repro.bin -run
```

## Expected Behavior
What you expected to happen.

## Actual Behavior
Compiler output, exit code, crash trace, or generated program output.

## Environment
- OS / Kernel (`uname -a`):
- GCC version (`gcc --version`):
- Commit / Version (`./nth --version` or release tag):
- Flags used (`-O0`, `-O2`, `--adaptive-jit`, `--time-travel`, etc.):
