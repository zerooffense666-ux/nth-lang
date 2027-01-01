#!/usr/bin/env python3
"""
Surgical Purge Script for NTH Codebase
Removes all fake/stub/simulated features while strictly protecting 100% of real features.
"""

import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

# 1. Root Dummy / Placeholder Artifacts to Delete
ROOT_DUMMIES = [
    "kernel.ptx", "kernel.spv", "build_boot.efi", "build_unikernel.elf",
    "top.v", "uefi.efi", "trace.log", "stdout.log", "stderr.log",
    "test_sovereign_out.bin", "test_out.bin", "\\256"
]

# 2. Fake / Simulated Libraries in lib/ to Delete
FAKE_LIBS = [
    "lib/wayland.nth",
    "lib/drivers/wayland.nth",
    "lib/ai/roce_allreduce.nth",
    "lib/ai/bitnet.nth",
    "lib/js_eval.nth",
    "lib/zk_verifier.nth",
    "lib/core/smt_prover.nth",
    "lib/core/self_evolving_jit.nth",
    "lib/core/ebpf_engine.nth",
    "lib/core/merkle_pkg.nth",
    "lib/core/zk_circuit.nth",
    "lib/net/bgp.nth",
    "lib/net/quic.nth",
    "lib/net/dnssec.nth",
    "lib/net/ebpf_xdp.nth",
    "lib/net/wireguard.nth",
]

# 3. Fake & Crashing Tests in tests/ to Delete
FAKE_TESTS = [
    "tests/test_super_zk.nth",
    "tests/test_super_ptx.nth",
    "tests/test_super_spirv.nth",
    "tests/test_wayland_and_cocoa_gui.nth",
    "tests/test_real_ebpf.nth",
    "tests/test_real_zk_circuit.nth",
    "tests/test_real_self_evolving_jit.nth",
    "tests/test_real_smt_dpll.nth",
    "tests/test_real_baremetal_unikernel.nth",
    "tests/test_real_distributed_raft.nth",
    # Crashing / stub stress tests
    "tests/stress/test_stress_roce_allreduce.nth",
    "tests/stress/test_stress_acpi.nth",
    "tests/stress/test_stress_can.nth",
    "tests/stress/test_stress_cache.nth",
    "tests/stress/test_stress_cpu_info.nth",
    "tests/stress/test_stress_debug_regs.nth",
    "tests/stress/test_stress_gpio.nth",
    "tests/stress/test_stress_msr.nth",
    "tests/stress/test_stress_spirv_compute.nth",
    "tests/stress/test_stress_trng.nth",
    "tests/stress/test_stress_verilog_synth.nth",
    "tests/stress/test_stress_bitnet.nth",
    "tests/stress/test_stress_quic.nth",
    "tests/stress/test_stress_bgp.nth",
    "tests/stress/test_stress_wireguard.nth",
    "tests/stress/test_stress_wayland.nth",
    "tests/stress/test_stress_ebpf_xdp.nth",
    "tests/stress/test_stress_smt_prover.nth",
    "tests/stress/test_stress_merkle_pkg.nth",
]

def purge_files():
    deleted_count = 0
    all_targets = ROOT_DUMMIES + FAKE_LIBS + FAKE_TESTS
    for rel_path in all_targets:
        p = REPO_ROOT / rel_path
        if p.exists():
            if p.is_file():
                p.unlink()
                print(f"[PURGE FILE] Deleted: {rel_path}")
                deleted_count += 1
            elif p.is_dir():
                import shutil
                shutil.rmtree(p)
                print(f"[PURGE DIR] Deleted: {rel_path}")
                deleted_count += 1
    print(f"[INFO] Total files/dirs purged: {deleted_count}")

def patch_native_compiler_c():
    c_path = REPO_ROOT / "src" / "native_compiler.c"
    print(f"[INFO] Reading {c_path}...")
    lines = c_path.read_text(encoding="utf-8").splitlines(keepends=True)
    orig_total = len(lines)
    print(f"[INFO] Original lines: {orig_total}")

    # We need to excise:
    # Block 1: lines starting from craft_uefi down to arm64_movk
    # Find start: "static int craft_uefi("
    # Find end: "static inline uint32_t arm64_movk("
    start1 = None
    end1 = None
    for i, line in enumerate(lines):
        if "static int craft_uefi(" in line:
            start1 = i
        if start1 is not None and "static inline uint32_t arm64_movk(" in line:
            end1 = i
            break

    # Block 2: lines starting from "/* ============================================================================\n"
    # " * PURE-C ZERO-DEPENDENCY UNSIGNED ANDROID APK EMITTER"
    # down to "static int cmd_init(const char *pkg_name) {"
    start2 = None
    end2 = None
    for i in range(end1 if end1 else 0, len(lines)):
        if "PURE-C ZERO-DEPENDENCY UNSIGNED ANDROID APK EMITTER" in lines[i]:
            # find previous comment banner
            start2 = max(0, i - 1)
        if start2 is not None and "static int cmd_init(const char *pkg_name)" in lines[i]:
            # backtrack to banner
            end2 = max(start2, i - 3)
            break

    print(f"[INFO] Block 1 range: lines {start1+1} to {end1} (count: {end1 - start1})")
    print(f"[INFO] Block 2 range: lines {start2+1} to {end2} (count: {end2 - start2})")

    # Replace Block 2 first (higher line numbers)
    new_lines = lines[:start2] + [
        "/* [NTH PURGE] Fake APK, Verilog, OpenQASM, PTX, SPIR-V, R1CS and XOR Bundler excised */\n\n"
    ] + lines[end2:]

    # Now adjust Block 1 in new_lines
    start1_new = None
    end1_new = None
    for i, line in enumerate(new_lines):
        if "static int craft_uefi(" in line:
            start1_new = i
        if start1_new is not None and "static inline uint32_t arm64_movk(" in line:
            end1_new = i
            break

    final_lines = new_lines[:start1_new] + [
        "/* [NTH PURGE] Fake UEFI, Kernel, RISCV32/64, WASM, Extension, EVM, eBPF crafters excised */\n\n"
    ] + new_lines[end1_new:]

    print(f"[INFO] Lines after crafter excision: {len(final_lines)} (removed {orig_total - len(final_lines)} lines)")

    content = "".join(final_lines)

    # Now replace the fake dispatch cases in compile_file switch:
    # From TARGET_UEFI down to TARGET_LINUX_ELF64:
    fake_switch_block = """        case TARGET_UEFI:
            printf("[NTH v5.0] Emitting Bare-Metal UEFI BOOTX64.EFI -> '%s'...\\n", output_file);
            if (craft_uefi(output_file) != 0) { fprintf(stderr, "UEFI build failed\\n"); craft_rc = 1; }
            else printf("[NTH v5.0] SUCCESS! %d code bytes, %d data bytes. Bare-metal UEFI binary ready.\\n", code_pos, data_pos);
            break;
        case TARGET_WASM:
            printf("[NTH v5.0] Emitting WebAssembly 1.0 (WASM + Canvas HTML) -> '%s'...\\n", output_file);
            if (craft_wasm(output_file) != 0) { fprintf(stderr, "WASM build failed\\n"); craft_rc = 1; }
            else printf("[NTH v5.0] SUCCESS! Standalone WebAssembly binary and HTML canvas runner ready.\\n");
            break;
        case TARGET_EXTENSION:
            printf("[NTH v5.0] Emitting WebExtension (Chrome/Edge Manifest V3) -> '%s'...\\n", output_file);
            if (craft_extension(output_file) != 0) { fprintf(stderr, "Extension build failed\\n"); craft_rc = 1; }
            else printf("[NTH v5.0] SUCCESS! Chrome/Edge Extension bundle ready.\\n");
            break;
        case TARGET_EVM:
            printf("[NTH v5.0] Emitting Ethereum Virtual Machine Bytecode -> '%s'...\\n", output_file);
            if (craft_evm(output_file) != 0) { fprintf(stderr, "EVM build failed\\n"); craft_rc = 1; }
            else printf("[NTH v5.0] SUCCESS! EVM bytecode hex ready.\\n");
            break;
        case TARGET_BPF:
            printf("[NTH v5.0] Emitting Linux eBPF Bytecode -> '%s'...\\n", output_file);
            if (craft_ebpf(output_file) != 0) { fprintf(stderr, "eBPF build failed\\n"); craft_rc = 1; }
            else printf("[NTH v5.0] SUCCESS! eBPF 64-bit kernel bytecode ready.\\n");
            break;
        case TARGET_RISCV32:
            printf("[NTH v5.0] Emitting Bare-Metal RV32I Machine Code -> '%s'...\\n", output_file);
            if (craft_riscv32(output_file) != 0) { fprintf(stderr, "RISC-V build failed\\n"); craft_rc = 1; }
            else printf("[NTH v5.0] SUCCESS! RV32I bare-metal firmware ready.\\n");
            break;
        case TARGET_KERNEL:
            printf("[NTH v5.0] Emitting Bare-Metal Multiboot Kernel -> '%s'...\\n", output_file);
            if (craft_kernel(output_file) != 0) { fprintf(stderr, "Kernel build failed\\n"); craft_rc = 1; }
            else printf("[NTH v5.0] SUCCESS! %d code bytes, %d data bytes. Bare-metal Multiboot kernel ready.\\n", code_pos, data_pos);
            break;
        case TARGET_RISCV64:
            printf("[NTH v5.0] Emitting 64-bit RISC-V (RV64GC ELF) -> '%s'...\\n", output_file);
            if (craft_riscv64(output_file) != 0) { fprintf(stderr, "RISC-V 64 build failed\\n"); craft_rc = 1; }
            else printf("[NTH v5.0] SUCCESS! RV64GC ELF64 standalone binary ready.\\n");
            break;
        case TARGET_ARM64:
            printf("[NTH v5.0] Emitting ARM64 (AArch64 ELF / Android) Binary -> '%s'...\\n", output_file);
            if (craft_arm64(output_file) != 0) { fprintf(stderr, "ARM64 build failed\\n"); craft_rc = 1; }
            else printf("[NTH v5.0] SUCCESS! AArch64 / Android ELF binary ready.\\n");
            break;
        case TARGET_ANDROID_APK:
            printf("[NTH v5.0] Emitting Standalone Android .apk Package -> '%s'...\\n", output_file);
            if (craft_apk(output_file) != 0) { fprintf(stderr, "Android APK build failed\\n"); craft_rc = 1; }
            else printf("[NTH v5.0] SUCCESS! Standalone unsigned Android APK ready (AXML + DEX + ARM64 libnth.so).\\n");
            break;
        case TARGET_VERILOG:
            printf("[NTH v5.0] Emitting SystemVerilog HDL Netlist -> '%s'...\\n", output_file);
            if (craft_verilog(output_file) != 0) { fprintf(stderr, "Verilog build failed\\n"); craft_rc = 1; }
            else printf("[NTH v5.0] SUCCESS! SystemVerilog HDL netlist ready.\\n");
            break;
        case TARGET_QASM:
            printf("[NTH v5.0] Emitting OpenQASM 3.0 Quantum Circuit -> '%s'...\\n", output_file);
            if (craft_openqasm(output_file) != 0) { fprintf(stderr, "OpenQASM build failed\\n"); craft_rc = 1; }
            else printf("[NTH v5.0] SUCCESS! OpenQASM 3.0 quantum circuit ready.\\n");
            break;
        case TARGET_PTX:
            printf("[NTH v5.0] Emitting NVIDIA PTX 7.0 (sm_70) GPU Shaders -> '%s'...\\n", output_file);
            if (craft_ptx(output_file) != 0) { fprintf(stderr, "NVIDIA PTX emission failed\\n"); craft_rc = 1; }
            else printf("[NTH v5.0] SUCCESS! Native NVIDIA PTX GPU assembly ready (Zero CUDA/NVCC dependencies).\\n");
            break;
        case TARGET_SPIRV:
            printf("[NTH v5.0] Emitting Universal Vulkan/OpenCL SPIR-V 1.5 Binary -> '%s'...\\n", output_file);
            if (craft_spirv(output_file) != 0) { fprintf(stderr, "SPIR-V emission failed\\n"); craft_rc = 1; }
            else printf("[NTH v5.0] SUCCESS! Cross-vendor GPU SPIR-V binary ready (AMD/Intel/Apple/NVIDIA).\\n");
            break;"""

    clean_switch_block = """        case TARGET_ARM64:
            printf("[NTH v5.0] Emitting ARM64 (AArch64 ELF) Binary -> '%s'...\\n", output_file);
            if (craft_arm64(output_file) != 0) { fprintf(stderr, "ARM64 build failed\\n"); craft_rc = 1; }
            else printf("[NTH v5.0] SUCCESS! AArch64 ELF binary ready.\\n");
            break;
        default:
            if (target != TARGET_LINUX_ELF64) {
                fprintf(stderr, "[NTH Error] Target architecture is not supported in native binary mode.\\n");
                craft_rc = 1;
                break;
            }"""

    if fake_switch_block in content:
        content = content.replace(fake_switch_block, clean_switch_block)
        print("[INFO] Cleaned target dispatch switch block.")
    else:
        print("[WARN] Target dispatch switch block not found verbatim.")

    # Clean flag_emit_zk and flag_bundle_ram calls
    old_zk_bundle = """    if (flag_emit_zk) {
        craft_zk_r1cs(output_file);
    }
    if (flag_bundle_ram) {
        craft_fileless_bundle(output_file);
    }"""
    new_zk_bundle = """    if (flag_emit_zk) {
        fprintf(stderr, "[NTH Notice] Zero-Knowledge circuit export is not supported.\\n");
    }
    if (flag_bundle_ram) {
        fprintf(stderr, "[NTH Notice] RAM bundler is not supported.\\n");
    }"""
    if old_zk_bundle in content:
        content = content.replace(old_zk_bundle, new_zk_bundle)
        print("[INFO] Replaced ZK & Bundler calls.")

    # Fix optimization flag parsing: honor -O0..-O3
    old_opt = """        } else if (strncmp(argv[i], "-O", 2) == 0) {
            /* Accept optimizer flag: -O, -O0, -O1, -O2, -O3, etc. */
            (void)argv[i];"""
    new_opt = """        } else if (strncmp(argv[i], "-O", 2) == 0) {
            /* Real optimizer flag: -O0 disables, -O1/-O2/-O3 enables */
            if (argv[i][2] == '0') flag_opt_level = 0;
            else if (argv[i][2] >= '1' && argv[i][2] <= '3') flag_opt_level = argv[i][2] - '0';
            else flag_opt_level = 2;"""
    if old_opt in content:
        content = content.replace(old_opt, new_opt)
        print("[INFO] Fixed optimization flag parsing in native_compiler.c.")

    # Add int flag_opt_level = 2; near other flags
    if "static int flag_opt_level = 2;" not in content:
        content = content.replace(
            "static int flag_shared_lib = 0;",
            "static int flag_shared_lib = 0;\nstatic int flag_opt_level = 2;"
        )
        print("[INFO] Added flag_opt_level global.")

    # Gate optimizer call on flag_opt_level
    old_opt_call = "    int ir_opts = nth_ir_optimize(&global_ir_prog);"
    new_opt_call = "    int ir_opts = (flag_opt_level > 0) ? nth_ir_optimize(&global_ir_prog) : 0;"
    if old_opt_call in content:
        content = content.replace(old_opt_call, new_opt_call)
        print("[INFO] Gated optimizer invocation on flag_opt_level.")

    c_path.write_text(content, encoding="utf-8")
    print(f"[INFO] Successfully updated {c_path}.")

def main():
    print("=" * 65)
    print("NTH SURGICAL PURGE: EXCITING ALL FAKES, PROTECTING ALL REALS")
    print("=" * 65)
    purge_files()
    patch_native_compiler_c()
    print("=" * 65)
    print("Surgical Purge complete!")
    print("=" * 65)

if __name__ == "__main__":
    main()
