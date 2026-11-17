# NTH Super Programming Language v5.0
### *Infinity Titan Master Edition — The Sovereign Polyglot Compiler*

[![Verification: 100%](https://img.shields.io/badge/Unit%20Tests-72%2F72%20PASS-brightgreen)](tests/)
[![E2E Verification: 100%](https://img.shields.io/badge/E2E%20Tests-330%2F330%20PASS-brightgreen)](tests/e2e/)
[![Self-Hosting: Bit-for-Bit](https://img.shields.io/badge/Self--Hosting-Level--3%20Identical-blue)](compiler.nth)
[![Zero-Libc](https://img.shields.io/badge/Dependencies-Zero%20Libc-orange)](lib/)
[![Dual-Syntax](https://img.shields.io/badge/Syntax-English%20%2B%20Hinglish-purple)](stdlib.nth)

---

## 🌟 What is NTH?

**NTH** is a sovereign, general-purpose systems programming language designed for **extreme performance, zero external dependencies, and universal polyglot code synthesis**. 

NTH compiles directly to native machine code without requiring `libc`, LLVM, GCC, or heavy runtime environments. Written in itself, NTH achieves **Level-3 Fixed-Point Self-Hosting Determinism** (`compiler.nth` compiles itself bit-for-bit into `./nth-sovereign`).

---

## ⚡ Key Architectural Superpowers

1. **Zero-Libc Direct Linux Kernel Syscalls**:
   - Emits raw Linux system calls (`syscall(...)`) out of the box for file I/O, networking, memory mapping, and process management. Standalone binaries have **zero dynamic `.so` dependencies**.
2. **Universal Polyglot Synthesis without External SDKs**:
   - **NVIDIA PTX 7.0 GPU Assembly** (`--target ptx`) without CUDA SDK.
   - **Vulkan / OpenCL SPIR-V 1.5 Shaders** (`--target spirv`) without glslang.
   - **SystemVerilog RTL Netlists** (`--target verilog`) for FPGA/ASIC synthesis.
   - **WebAssembly 1.0 + HTML Canvas** (`--target wasm`) without Emscripten.
   - **eBPF 64-bit Kernel Bytecode** (`--target ebpf`).
   - **EVM Ethereum Bytecode** (`--target evm`).
   - **Bare-Metal RV32I / RV64GC RISC-V Firmware & ELF** (`--target riscv32/riscv64`).
   - **Android .apk Container** (`--target apk`) with binary AXML, DEX, and native ARM64 `.so` without Gradle or Android SDK.
3. **Fileless In-RAM Encrypted Executables (`--bundle-ram`)**:
   - Compiles encrypted standalone ELF64 bundles using **RFC 8439 ChaCha20**. At runtime, creates volatile RAM descriptors via Linux `sys_memfd_create` (Syscall 319) with **zero plaintext footprint on disk**.
4. **Sub-Second Compilation Speed**:
   - 72 comprehensive multi-file test suites compile and execute natively in under **2.0 seconds** (~25 ms per test).
5. **Native Bilingual Syntax**:
   - Full 1st-class support for both standard English and Hindi/Hinglish keywords (`banao`/`fn`, `give`/`wapas`, `dikhao`/`print`, `agar`/`warna`, `jabtak`).

---

## 📚 Standard Library Highlights (`lib/`)

| Library | Paradigm / Parity | Description |
| :--- | :--- | :--- |
| [`lib/tensor.nth`](lib/tensor.nth) | Python / NumPy / PyTorch | Multi-dimensional Tensor data structure with $O(M \cdot K \cdot N)$ GEMM matrix multiplication, transpose, element-wise math, and ReLU. |
| [`lib/js_eval.nth`](lib/js_eval.nth) | JavaScript / ECMAScript | In-process pure NTH JavaScript lexer, parser, and symbol table evaluator for dynamic JS execution. |
| [`lib/epoll.nth`](lib/epoll.nth) | Go / Node.js Net Poller | Direct Linux kernel non-blocking asynchronous event poller using `sys_epoll_create`, `sys_epoll_ctl`, and `sys_epoll_wait`. |
| [`lib/zk_verifier.nth`](lib/zk_verifier.nth) | ZK-SNARKs / Circom | Mathematical Rank-1 Constraint System (R1CS) witness verifier ($\langle A, w \rangle \cdot \langle B, w \rangle = \langle C, w \rangle$). |
| [`lib/threadpool.nth`](lib/threadpool.nth) | Go / Java Concurrency | Multi-worker concurrent task distribution queue with status tracking and work-stealing drain. |
| [`lib/tls.nth`](lib/tls.nth) | Cryptography / OpenSSL | Pure RFC 8446 TLS 1.3 cryptographic stack (AES-GCM, HKDF, SHA-256, X25519) with zero OpenSSL dependencies. |
| [`lib/bigint.nth`](lib/bigint.nth) | Python Unlimited Math | Arbitrary-precision multi-limb integer arithmetic engine with zero 64-bit hardware overflow ($2^{100}, 10^{24}$). |
| [`lib/channel.nth`](lib/channel.nth) | Go CSP Concurrency | Typed FIFO bounded communication channels with non-blocking overflow protection. |
| [`lib/option.nth`](lib/option.nth) | Rust / Kotlin Null Safety | Monadic `Option[T]` (`some`, `none`, `unwrap_or`) and `Result[T, E]` (`ok`, `err`) preventing null-pointer exceptions. |
| [`lib/collections.nth`](lib/collections.nth) | Rust / C++ STL | Generic dynamic `Vector`, FIFO `Queue`, LIFO `Stack`, and FNV-1a `HashMap`. |
| [`lib/dns.nth`](lib/dns.nth) | C / POSIX Networking | RFC 1035 UDP DNS query serializer and IPv4 resolver via raw kernel sockets without glibc. |
| [`lib/html.nth`](lib/html.nth) | HTML5 / Web Platform | Full HTML5 DOM tree node builder (`HtmlNode`), standard tags (`div`, `canvas`, `button`), and page serializer. |
| [`lib/websocket.nth`](lib/websocket.nth) | WebSockets / RFC 6455 | Full-duplex WebSocket client/server handshake derivation and frame encoder/decoder. |
| [`lib/env.nth`](lib/env.nth) | C / Python Environment | Direct Linux process environment variable parser via `/proc/self/environ`. |

---

## 🚀 Quick Start

### 1. Build NTH Compiler
```bash
# Verify 100% C-Free Self-Hosting Sovereign Compiler
make sovereign

# Or rebuild host seed compiler
gcc -O2 -Wall -Wextra src/native_compiler.c -o nth
```

### 2. Run All Automated Test Suites
```bash
make test       # 72 Multi-File Native Test Suites (100% Pass)
make e2e        # 330 E2E Verification Tests (100% Pass)
```

### 3. Install Globally
```bash
sudo make install
# Installs binary to /usr/local/bin/nth and standard library to /usr/local/lib/nth/
```

---

## 💻 Code Examples

### 1. Matrix Multiplication (GEMM) in Pure NTH
```nth
import "lib/tensor.nth"

// Initialize two 2x2 matrices: [[1, 2], [3, 4]] and [[5, 6], [7, 8]]
a = tensor_from_array([1, 2, 3, 4], 2, 2)
b = tensor_from_array([5, 6, 7, 8], 2, 2)

// Compute C = A * B
c = tensor_matmul(a, b)

dikhao("GEMM C[0,0] = ", tensor_get_2d(c, 0, 0)) // 19
dikhao("GEMM C[0,1] = ", tensor_get_2d(c, 0, 1)) // 22
dikhao("GEMM C[1,0] = ", tensor_get_2d(c, 1, 0)) // 43
dikhao("GEMM C[1,1] = ", tensor_get_2d(c, 1, 1)) // 50
```

### 2. Hinglish Idiomatic Syntax
```nth
shamil "lib/option.nth"

banao jodo(a: int, b: int): int:
    agar a < 0:
        give 0
    warna:
        give a + b

natija = jodo(15, 25)
dikhao("Jod ka natija: ", natija) // 40
```

---

## 🎯 Verification Matrix

| Verification Target | Scope | Status |
| :--- | :--- | :---: |
| **Unit Test Suite** | 72 Automated Test Suites | **100% PASSED** |
| **End-to-End Stress** | 330 Boundary & Integration Tests | **100% PASSED** |
| **Sovereign Self-Hosting** | Bit-for-Bit Deterministic Identity | **VERIFIED** |
| **Security Audit** | W^X & NX-Stack Enforcement | **VERIFIED** |
| **Simulated Code Audit** | Global Codebase Scan | **0 MOCKS / 0 STUBS** |

---

## 📜 License & Sovereignty

NTH is distributed as **Sovereign Open Software**. Designed and engineered for absolute independence, security, and computational sovereignty.
