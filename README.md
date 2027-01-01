# NTH Programming Language v5.0.0-beta (Public Preview)
### *Sovereign Native Compiler — Zero-Libc Systems, Ring-0 Bare-Metal & Backend Language*

[![E2E Verification](https://img.shields.io/badge/E2E%20Tests-331%2F331%20PASS-brightgreen)](tests/e2e/)
[![Self-Hosting](https://img.shields.io/badge/Self--Hosting-Level--3%20Deterministic-blue)](compiler.nth)
[![Zero-Libc](https://img.shields.io/badge/Default%20Binaries-Zero%20Libc-orange)](lib/)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![ABI](https://img.shields.io/badge/ABI-v5.0.0--beta%20Frozen-informational)](docs/ABI_STABILITY.md)

---

## What is NTH?

**NTH** is a compiled systems, kernel, and backend programming language featuring direct x86_64 native code generation, zero-libc Linux ELF64 binaries by default, SSA `IR_PHI` + interference graph-coloring register allocation, pre-compile interval/bounds verification (`nth check --verify`), `#[packed]` hardware overlays, volatile `mmio.*`, extended inline ASM constraints, and clean Python-inspired English syntax.

NTH compiles directly to hardened native machine code (`W^X` + `NX-Stack`) without requiring LLVM or GCC at runtime, and achieves **3-stage bit-for-bit self-hosting determinism** ([`compiler.nth`](compiler.nth) -> `./nth-sovereign`) alongside a modular pure-NTH compiler ([`src_nth/main.nth`](src_nth/main.nth) -> `./nth-modular`).

---

## Supported Targets & Status

| Target | Flag | Status | Verification |
| :--- | :--- | :--- | :--- |
| **Linux x86_64 ELF64** | `-target linux` (default) | **Production / Primary** | Zero-libc syscalls, W^X & NX-Stack, C `.so` ABI, 331/331 E2E |
| **Bare-Metal x86_64 Kernel** | `-target kernel` | **Public Preview** | `0` syscalls, Multiboot2 + QEMU ELF32 & BIOS MBR (`tools/qemu_boot.py`), CI live QEMU boot |
| **WebAssembly 1.0** | `-target wasm` | **Public Preview** | Live Node.js instantiation & execution (`tests/verify_wasm_live.js`) |
| **Linux ARM64** | `-target arm64` | **Public Preview** | AArch64 ELF64 static check + `qemu-aarch64` CI execution |
| **Windows PE32+ (x86_64)** | `-target windows` | **Public Preview** | PE32+ / `KERNEL32.dll` IAT + `objdump` + `windows-latest` CI execution |
| **macOS Mach-O (x64 / ARM64)** | `-target macos`, `-target macos-arm64` | **Public Preview** | Mach-O 64 static validation + `macos-latest` CI execution |

> [!NOTE]
> `./nth-modular` (`src_nth/`) has full Linux x86_64 runtime and compiler parity with Stage-0 `./nth`: dynamic `ffi.*` + `extern` PT_INTERP ELF64 (`lib/sqlite.nth`, `lib/http_client.nth`), closures, `Result`/`Option` (`Ok`/`Err`/`Some`/`None`/`.unwrap`), `str.*`, `arena.*`, `spawn`/`mutex.*`/`atomic.*`, `raw.alloc_exec`/`copy`/`cmp`, **331/331 E2E**, all 8 compiler-parity suites, 18/18 modular tests, 12/12 C/D CLI suites, M3 FFI **15/15**, M5 Concurrency/TLS **7/7**, `test_master_stress_and_vulnerabilities.nth`, and deterministic 5-generation self-hosting (`Gen2 == Gen3 == Gen4 == Gen5`). Experimental `--adaptive-jit` and `--time-travel` CLI modes currently reside in the Stage-0 `./nth` binary (`52/52` M_CORE).

---

## Standard Library Highlights (`lib/`)

| Library | Description |
| :--- | :--- |
| [`lib/http_server.nth`](lib/http_server.nth) | Zero-dependency Linux syscall HTTP/1.1 server with request/query parsing and JSON/HTML/text response builders. |
| [`lib/http_client.nth`](lib/http_client.nth) | Production HTTPS/HTTP client via `libcurl.so.4` FFI (TLS 1.3/1.2, CA verification, custom headers, timeouts). |
| [`lib/sqlite.nth`](lib/sqlite.nth) | Real ACID persistent SQLite3 database driver via `libsqlite3.so.0` FFI (prepared statements, transactions). |
| [`lib/epoll.nth`](lib/epoll.nth) | Direct Linux kernel `epoll` event poller (`sys_epoll_create1`, `sys_epoll_ctl`, `sys_epoll_wait`). |
| [`lib/tls.nth`](lib/tls.nth) | Pure-NTH ChaCha20-Poly1305, SHA-256, HKDF, and TLS 1.3 record-layer implementation. |
| [`lib/tensor.nth`](lib/tensor.nth) | Multi-dimensional Tensor data structure with GEMM matrix multiplication, transpose, and ReLU. |
| [`lib/threadpool.nth`](lib/threadpool.nth) | Multi-worker concurrent task distribution queue with OS thread (`sys_clone`) support. |
| [`lib/bigint.nth`](lib/bigint.nth) | Arbitrary-precision multi-limb integer arithmetic engine. |
| [`lib/channel.nth`](lib/channel.nth) | Typed FIFO bounded communication channels, barriers, and WaitGroups. |
| [`lib/option.nth`](lib/option.nth) | Monadic `Option[T]` and `Result[T, E]` error handling. |
| [`lib/collections.nth`](lib/collections.nth) | Generic `Vector`, FIFO `Queue`, LIFO `Stack`, and `HashMap`. |
| [`lib/dns.nth`](lib/dns.nth) | RFC 1035 UDP DNS query serializer and IPv4 resolver via raw kernel sockets. |
| [`lib/html.nth`](lib/html.nth) | HTML5 DOM tree builder and serializer. |
| [`lib/websocket.nth`](lib/websocket.nth) | RFC 6455 WebSocket handshake and frame encoder/decoder. |
| [`lib/env.nth`](lib/env.nth) | Linux process environment variable parser via `/proc/self/environ`. |

---

## Quick Start

### 1. Build NTH Compiler
```bash
# Build host seed compiler (zero warnings)
make seed

# Verify 100% C-Free Self-Hosting Sovereign Bootstrap
make sovereign

# Build modular pure-NTH compiler (./nth-modular)
make modular
```

### 2. Run Verification Suites
```bash
make verify-all                                   # Stage-0 Seed + Verifier, SSA, Packed/MMIO/ASM, Ring-0, QEMU, ABI/Soak, Cross-OS, + 331 E2E
make verify-singularity                           # Pure-NTH ./nth-modular: all 8 parity suites, 18 modular, C/D CLI, 331 E2E, Gen2==Gen5, fuzz
python3 fuzzer.py --compiler ./nth-modular --iterations 250 --seed 42
./scripts/qemu_boot.sh examples/kernel/ring0_demo.nth --run --no-display
```

### 3. Install Globally or Package Release
```bash
sudo make install                 # Installs to /usr/local/bin by default (supports PREFIX= and DESTDIR=)
make dist                         # Builds dist/nth-5.0.0-beta-linux-x86_64.tar.gz + .sha256
```

---

## Code Examples

### 1. Production REST API + SQLite3 in NTH
```nth
import "lib/http_server.nth"
import "lib/sqlite.nth"

db = sqlite_open("/tmp/app.db")
sqlite_exec(db, "CREATE TABLE IF NOT EXISTS hits (id INTEGER PRIMARY KEY, n INTEGER);")
sqlite_exec(db, "INSERT INTO hits (n) VALUES (1);")
total = sqlite_query_int(db, "SELECT COUNT(*) FROM hits;")
print("Total persisted hits: ", total)
sqlite_close(db)
```

### 2. Clean Systems Syntax
```nth
import "lib/option.nth"

fn add_non_neg(a: int, b: int): int:
    if a < 0:
        return 0
    else:
        return a + b

res = add_non_neg(15, 25)
print("Result: ", res) // 40
```

---

## Documentation & Community

- **Language Specification**: [SPEC.md](SPEC.md)
- **ABI & Kernel Contract**: [docs/ABI_STABILITY.md](docs/ABI_STABILITY.md)
- **Quickstart Tutorial**: [TUTORIAL.md](TUTORIAL.md)
- **Course Textbook**: [COURSE_BOOK.md](COURSE_BOOK.md) (build PDF locally with `python3 tools/build_textbook.py`)
- **Release History**: [CHANGELOG.md](CHANGELOG.md)
- **Contributing**: [CONTRIBUTING.md](CONTRIBUTING.md)
- **Code of Conduct**: [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)
- **Security Policy**: [SECURITY.md](SECURITY.md)

## License

Licensed under the [Apache License, Version 2.0](LICENSE). See [CONTRIBUTING.md](CONTRIBUTING.md) to get involved.
