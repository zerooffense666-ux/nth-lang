# NTH Programming Language — Formal Specification (v5.0)

---

## 1. Vision & Architecture

NTH is a modern, high-performance, crash-proof systems programming language engineered for direct bare-metal execution.
- **Speed**: Direct emission of optimized x86_64 machine code with a built-in zero-latency peephole optimizer (equivalent to C and Rust).
- **Zero Runtime Dependencies**: Zero VM, zero Python, zero libc runtime requirement. Communicates directly with kernel syscalls.
- **Military-Grade Security & Safety**: Hardware-level W^X memory layout (separate Read-Execute code and Read-Write data segments), `PT_GNU_STACK` NX-Stack protection, division-by-zero traps, array & string bounds enforcement, null dereference traps, and native `try: ... catch err:` exception handling.
- **Developer Experience**: Rust-grade visual compiler diagnostics with source code snippets, caret underlines, and Levenshtein typo suggestion engine ("did you mean '...'?").
- **Cross-Platform**: Compile for Linux ELF64, Windows PE32+ (`.exe`), Bare-Metal UEFI (`BOOTX64.EFI`), WebAssembly (`.wasm`), or EVM bytecode directly from a single command.

---

## 2. Type System

NTH is statically typed with strong type inference:
| Type | Description | Memory Representation |
|---|---|---|
| `int` | 64-bit signed integer | 8-byte QWORD |
| `float` | 64-bit IEEE-754 double precision | 8-byte XMM / QWORD |
| `string` | UTF-8 null-terminated byte sequence | Contiguous byte array |
| `array` | Dynamic homogeneous/heterogeneous vector | Length-prefixed 8-byte aligned buffer |
| `dict` | Dynamic key-value hash/slot store | Chained slot bucket map |
| `struct` | Fixed-layout contiguous data record | Direct field offset table |
| `enum` | Named integer constants | Compile-time 64-bit immediate |
| `Option[T]` | Null-safe wrapper (`Some(val)`, `None()`) | 16-byte tagged union (tag: 3/4) |
| `Result[T, E]` | Error-safe wrapper (`Ok(val)`, `Err(msg)`) | 16-byte tagged union (tag: 1/2) |

---

## 3. Core Syntax & Constructs

### 3.1 Custom Structs
```nth
struct Point: x, y

p = Point(10, 20)
print(p.x)       # Field read
p.x = 99         # Field write
```

### 3.2 Enums
```nth
enum Status: Idle, Running, Done

s = Status.Running
if s == 1:
    print("Task running")
```

### 3.3 Pattern Matching (`match / case / default`)
```nth
match status_code:
    case 200:
        print("OK")
    case 404:
        print("Not Found")
    default:
        print("Unknown Status")
```

### 3.4 Safe Error & Absence Handling (`Result` and `Option`)
```nth
# Result type
res = Ok(100)
if res.is_ok:
    print(res.unwrap())

err = Err("Connection reset")
if err.is_err:
    print("Caught expected failure")

# Option type (Eliminates Null crashes)
opt = Some("Config loaded")
if opt.is_some:
    print(opt.unwrap())

empty = None()
if empty.is_none:
    print("Nothing to display")
```

### 3.5 Hardware Safety & Exceptions
```nth
try:
    bad = 100 / 0
catch err:
    print("Caught zero-division safely!")
```

---

## 4. Standard Library Reference

### 4.1 System & Concurrency
- `spawn(worker_func, arg)`: Spawns an OS-level thread via `sys_clone` (56).
- `m = mutex.create()`, `mutex.lock(m)`, `mutex.unlock(m)`: Atomic hardware `lock cmpxchg` SMP synchronization.
- `dir.create(path)`: Kernel `sys_mkdir` (83).
- `dir.list(path)`: Kernel `sys_getdents64` (217). Returns dynamic array of entries.
- `os.exec(cmd)`: Forks and executes system shell command via `fork` + `pipe` + `execve` + `wait4`.

### 4.2 High-Scale Networking & Async I/O
- `net.listen(port)`: Starts socket listener.
- `net.accept(server_fd)`: Accepts client connection.
- `net.send(client_fd, data)`: Sends TCP payload.
- `net.recv(client_fd, max_len)`: Receives incoming data.
- `net.close(fd)`: Closes socket handle.
- `net.epoll_create()`: Creates Linux `epoll1` asynchronous event-poll instance (C10M scalable).
- `net.epoll_ctl(epfd, op, fd, events)`: Registers, modifies, or deletes socket event descriptors.
- `net.epoll_wait(epfd, max_events, timeout_ms)`: High-performance event polling with millisecond timeouts.
- `net.udp_socket()`, `net.udp_bind(fd, port)`: High-speed raw UDP datagram socket engine.
- `net.udp_send(fd, ip, port, data)`, `net.udp_recv(fd, max_len)`: Direct UDP packet transmission.

### 4.3 Zero-Copy Virtual Memory & Storage (mmap)
- `mmap.open(path, size_bytes)`: Direct virtual memory file mapping (`sys_mmap` + `sys_ftruncate`) for database storage.
- `mmap.sync(ptr, size_bytes)`: Flushes dirty memory pages to disk (`sys_msync`).
- `mmap.close(ptr, size_bytes)`: Unmaps virtual memory pages (`sys_munmap`).

### 4.4 Hardware SIMD & AVX2 Vector Acceleration (AI & HPC)
- `simd.available()`: Probes hardware CPUID for AVX2 and vector extensions.
- `simd.f32x8_add(out, a, b)`, `simd.f32x8_mul(out, a, b)`: 256-bit AVX2 single-precision floating point vector ops.
- `simd.i64x4_add(out, a, b)`: 256-bit AVX2 64-bit integer vector addition.
- `simd.dot(a_ptr, b_ptr, count)`: Hardware-accelerated vector dot product for AI tensor and neural net inference.

### 4.5 Bare-Metal Graphical GUI Engine (Zero-X11 Framebuffer)
- `gui.alloc(w, h)`: Allocates anonymous RGBA pixel framebuffer.
- `gui.clear(fb, w, h, color)`: Fast hardware-accelerated 64-bit color fill.
- `gui.pixel(fb, w, x, y, color)`: Bounds-checked direct pixel rasterization.
- `gui.rect(fb, w, h, x, y, rw, rh, color)`: Hardware-clipped 2D rectangle rendering.
- `gui.save_ppm(fb, w, h, path)`: Direct Netpbm PPM image export.

### 4.6 Cryptography & Data
- `str.split(source, delim)`: Splits string into array.
- `str.replace(source, old, new)`: Replaces occurrences in string.
- `json.stringify(dict)`: Serializes dictionary to JSON string.
- `json.parse(str)`: Parses JSON string to dictionary.
- `crypto.sha256(str)`: Bare-metal SHA-256 (64-character hex output).
- `crypto.base64(str)`: RFC-4648 Base64 encoding.
- `crypto.aes_supported()`: Probes CPUID for hardware AES-NI instructions.
- `crypto.aes128_block(out, in, keys)`: Hardware-accelerated AES-128 block cipher (`aesenc` / `aesenclast`).

### 4.7 Time & Math
- `time.now()`: Current Unix timestamp (seconds).
- `time.sleep_ms(ms)`: High-precision sleep via `sys_nanosleep`.
- `math.sqrt(x)`: Hardware IEEE floating-point square root.
- `math.abs(x)`: Absolute value.
- `math.pow(base, exp)`: Integer exponentiation.

---

## 5. Developer Tooling & CLI

| Command | Action |
|---|---|
| `./nth` | Launch Interactive REPL shell |
| `./nth app.nth -o app.bin -run` | Compile to Linux ELF64 and execute immediately |
| `./nth app.nth -target windows -o app.exe` | Cross-compile directly to Windows PE32+ (x86_64) |
| `./nth check app.nth` | Perform static syntax & type verification |
| `./nth new my_project` | Scaffold fresh project directory |
| `./nth fmt app.nth` | Format source code |
