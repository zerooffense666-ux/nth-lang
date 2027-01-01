# NTH Binary & Language ABI Stability Contract (`v5.0.0-beta`)

> **Release Channel Status:** `5.0.0-beta` (Public Preview).  
> Linux x86-64 ELF64 (`-target linux`), Linux x86-64 `.so` C-FFI (`-shared`), and WebAssembly 1.0 (`-target wasm`) are verified end-to-end on native runtimes. Bare-metal `-target kernel`, Windows PE32+, macOS Mach-O, and Linux ARM64 targets undergo full structural/instruction verification locally and automated live execution on matching GitHub Actions OS/QEMU runners.

---

## 1. Function Calling Conventions (ABIs)

### 1.1 Linux x86-64 (`-target linux`, `-shared`, `-target kernel`)
NTH adheres to the **System V AMD64 ABI** for exported functions, shared libraries (`.so`), and C FFI interop:
- **Integer / Pointer Arguments (1..6):** `RDI`, `RSI`, `RDX`, `RCX`, `R8`, `R9` (remaining arguments pushed right-to-left on stack).
- **Return Value:** `RAX` (64-bit integer / pointer / float bit-pattern).
- **Callee-Saved Registers:** `RBX`, `RBP`, `R12`, `R13`, `R14`, `R15` (all saved in function prologue when live / clobber-protected in inline ASM).
- **Caller-Saved Scratch Registers:** `RAX`, `RCX`, `RDX`, `RSI`, `RDI`, `R8`, `R9`, `R10`, `R11`.
- **Stack Discipline:** `RSP` 16-byte aligned prior to `call` instruction (`NX-Stack`, non-executable stack `PT_GNU_STACK`).

### 1.2 Windows x64 (`-target windows`)
- Emits standalone **PE32+ (`0x8664`)** executables with `.text` (`R|X`), `.rdata`/`.idata` (`kernel32.dll` IAT), and `.data` (`R|W`).
- **Microsoft x64 Calling Convention:** `RCX`, `RDX`, `R8`, `R9` + 32-byte shadow space (`sub rsp, 40` / `add rsp, 40`) around `kernel32.dll` IAT calls.

### 1.3 Linux AArch64 (`-target arm64`) & macOS (`-target macos`, `-target macos-arm64`)
- **Linux AArch64 (`EM_AARCH64 = 183`):** AAPCS64 (`x0..x7` arguments, `x0` return, `svc #0` Linux syscalls).
- **macOS Mach-O (`MH_MAGIC_64 = 0xFEEDFACF`):** `__PAGEZERO`, `__TEXT`, `__DATA`, `LC_MAIN`, `/usr/lib/dyld`, `/usr/lib/libSystem.B.dylib`.

---

## 2. Data Representation & `#[packed]` Struct Layout
- **Primitive sizes:** `u8/i8` = 1B, `u16/i16` = 2B, `u32/i32` = 4B, `u64/i64/int/ptr` = 8B.
- **Unpacked structs:** Each field currently occupies an 8-byte slot for uniform register/heap layout (`sizeof(S)` = `field_count * 8`).
- **`#[packed]` structs:** Strictly tight byte-by-byte layout with zero inter-field padding:
  - `offsetof(S, field_k)` equals the exact sum of preceding field widths (`1/2/4/8`).
  - `S.size()` and `sizeof(S)` equal the exact sum of all field widths.
  - `S.at(addr)` / `S.from_addr(addr)` create zero-allocation hardware/MMIO overlays directly over physical or mapped addresses without changing ownership or invoking allocators.

---

## 3. Bare-Metal Kernel Entry Contract (`-target kernel`)
- **Load Address (`PT_LOAD`):** `0x00100000` (1 MiB)
- **Long-Mode Entry Point (`e_entry`):** `0x00100100` (`RSP` initialized to `0x00200000`, CPU expected in 64-bit Long Mode via Multiboot2 `0xE85250D6`, Multiboot1 ELF32 trampoline `tools/qemu_boot.py`, or Stage-2 MBR bootloader).
- **Embedded GDT/GDTR Layout:** 10-byte GDTR at `0x1000B8`, 3-entry 64-bit GDT at `0x1000C8` (`0x00` Null, `0x08` Code64 `0x00AF9A000000FFFF`, `0x10` Data64 `0x00AF92000000FFFF`), Multiboot2 header at `0x1000E0`.
- **`--emit-bin` Flat Image:** Raw machine code mapped at `0x00100100`.
- **Zero-Syscall Guarantee:** `-target kernel` emits zero `syscall` (`0F 05`) instructions.

---

## 4. Inline ASM & Volatile MMIO Guarantees
- `mmio.read8/16/32/64`, `mmio.write8/16/32/64`, `mmio.barrier()`, `mmio.rmb()` (`lfence`), `mmio.wmb()` (`sfence`), and `mmio.mb()` (`mfence`) lower to non-eliminable IR ops and invalidate peephole/constant-folding state across barriers.
- Extended `asm("..." : out(reg[, var]) : in(reg, expr) : clobber(reg | "memory"))` preserves callee-saved registers listed in `clobber(...)`, resolves register-allocated NTH variables in `R12..R15`, and emits explicit hardware memory barriers across blocks.

---

## 5. Compatibility & Versioning Policy
- **`5.0.0-beta.x` (Public Preview):** Feature flags, experimental targets, and IR dumps (`--dump-ir`) may add diagnostics; core syntax, SysV/Win64/C-`.so` calling conventions, `#[packed]` layout rules, and kernel entry addresses (`0x100100`) are frozen.
- **Verification Gate (`make verify-all`):** Zero-warning GCC build (`-Wall -Wextra`), 331 E2E tests, 24 Phase-A static safety verifier tests, SSA/RegAlloc, `#[packed]`/MMIO/ASM, ABI/Soak tests, and Cross-OS validation must all pass on every release tag.
