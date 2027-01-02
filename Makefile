# =============================================================================
# NTH SUPER PROGRAMMING LANGUAGE MASTER MAKEFILE
# Complete Self-Hosting & Multi-Target Build Pipeline
# =============================================================================

CC ?= gcc
CFLAGS ?= -O2 -Wall -Wextra
PREFIX ?= /usr/local
DESTDIR ?=
VERSION ?= 5.0.0-beta

.PHONY: all seed sovereign modular modular-sovereign singularity e2e-modular verify-singularity test e2e verify-all clean bootstrap bootstrap-pure bootstrap-zero-c fuzz install uninstall dist

all: seed modular

# Stage-0 Host Bootstrap Seed Compiler (Frozen C Bootstrap Seed -> ./nth)
seed:
	$(CC) $(CFLAGS) src/native_compiler.c -o nth

# Stage-2 Pure NTH Subset Bootstrap Verification
sovereign:
	@bash build_sovereign.sh

# Compile Unified Pure-NTH Singularity Compiler (src_nth/main.nth -> ./nth-modular)
modular: seed
	@./nth src_nth/main.nth -o nth-modular

# 3-Generation Pure-NTH Self-Hosting Fixed-Point Verification (Gen3 == Gen4 == Gen5)
modular-sovereign: modular
	@bash build_modular_sovereign.sh

# Pure-NTH Singularity Build: Self-Host Fixed-Point & Promote Verified Gen4 -> ./nth-modular
singularity: modular-sovereign

# Run Full 331 E2E Verification Suite against ./nth (Stage-0 seed)
test: seed e2e

# Run 331 E2E Verification Suite against ./nth (Stage-0 seed)
e2e:
	@python3 tests/e2e/run_e2e_tests.py --compiler ./nth --timeout 30

# Run Full 331 E2E Verification Suite against Pure-NTH ./nth-modular
e2e-modular: modular
	@python3 tests/e2e/run_e2e_tests.py --compiler ./nth-modular --timeout 30

# Complete Pure-NTH Singularity Verification Gate (All 8 parity suites, Milestone C/D, Modular 18/18, 331/331 E2E, Gen2==Gen5, Fuzz)
verify-singularity: modular
	@COMPILER=./nth-modular python3 tests/test_phase_a_verifier.py
	@NTH_COMPILER=./nth-modular python3 tests/test_phase_c_strict_widths_abi.py
	@COMPILER=./nth-modular python3 tests/test_ssa_regalloc.py
	@COMPILER=./nth-modular python3 tests/test_packed_mmio_asm.py
	@COMPILER=./nth-modular python3 tests/test_ring0_kernel_kit.py
	@COMPILER=./nth-modular python3 tests/test_qemu_kernel_setup.py
	@COMPILER=./nth-modular python3 tests/test_abi_stability_soak.py
	@COMPILER=./nth-modular python3 tests/test_cross_os_matrix.py --static-only
	@python3 tests/modular/run_modular_tests.py
	@python3 tests/modular/test_milestone_c_cli.py
	@python3 tests/modular/test_milestone_d_cli.py
	@python3 tests/modular/test_info_flow_security.py
	@python3 tests/modular/test_nth_v2_world_first_features.py
	@python3 tests/modular/test_supercharger_simd_parallel.py
	@python3 tests/modular/test_nth_v3_revolutionary_features.py
	@python3 tests/e2e/run_e2e_tests.py --compiler ./nth-modular --timeout 30
	@bash build_modular_sovereign.sh
	@python3 fuzzer.py --compiler ./nth-modular --iterations 100 --seed 42 --timeout 5 --log /tmp/nth_fuzz_mod.log --crash-dir /tmp/nth_fuzz_mod_crashes && rm -rf /tmp/nth_fuzz_mod.log /tmp/nth_fuzz_mod_crashes

# Run Complete Pre-Release Verification Gate (Stage-0 Seed + Verifier, SSA, MMIO/ASM, Ring-0, QEMU, ABI/Soak, Cross-OS, E2E)
verify-all: seed
	@python3 tests/test_phase_a_verifier.py
	@python3 tests/test_phase_c_strict_widths_abi.py
	@python3 tests/test_ssa_regalloc.py
	@python3 tests/test_packed_mmio_asm.py
	@python3 tests/test_ring0_kernel_kit.py
	@python3 tests/test_qemu_kernel_setup.py
	@python3 tests/test_abi_stability_soak.py
	@python3 tests/test_cross_os_matrix.py
	@python3 tests/e2e/run_e2e_tests.py --compiler ./nth --timeout 30

# Run Fuzzing Suite against ./nth and ./nth-modular
fuzz: seed modular
	@python3 fuzzer.py --compiler ./nth --iterations 250 --seed 42 --log /tmp/nth_fuzz.log --crash-dir /tmp/nth_fuzz_crashes && rm -rf /tmp/nth_fuzz.log /tmp/nth_fuzz_crashes
	@python3 fuzzer.py --compiler ./nth-modular --iterations 250 --seed 42 --log /tmp/nth_fuzz_mod.log --crash-dir /tmp/nth_fuzz_mod_crashes && rm -rf /tmp/nth_fuzz_mod.log /tmp/nth_fuzz_mod_crashes

# 3-Stage Deterministic Fixed-Point Ladder
bootstrap:
	@./nth bootstrap .

# 100% Pure NTH Sovereign Self-Hosting Bootstrap (Zero C, Zero GCC)
bootstrap-pure:
	@bash build_sovereign.sh

# 100% Zero-C Pure-NTH Modular Bootstrap (Uses only Pure-NTH binary, CC=/bin/false)
bootstrap-zero-c: modular
	@bash scripts/sovereign_zero_c.sh



clean:
	@rm -f *.o *.bin *.exe *.macho *.bundle *.wasm *.img test_out.bin /tmp/.nth_* nth_gen*.bin nth_mod_gen*.bin
	@rm -rf dist build cross_artifacts tests/modular/.bin

install: seed
	@install -d "$(DESTDIR)$(PREFIX)/bin" "$(DESTDIR)$(PREFIX)/lib/nth"
	@install -m 755 nth "$(DESTDIR)$(PREFIX)/bin/nth"
	@if [ -x nth-sovereign ]; then install -m 755 nth-sovereign "$(DESTDIR)$(PREFIX)/bin/nth-sovereign"; fi
	@if [ -x nth-modular ]; then install -m 755 nth-modular "$(DESTDIR)$(PREFIX)/bin/nth-modular"; fi
	@if [ -d lib ]; then cp -r lib/* "$(DESTDIR)$(PREFIX)/lib/nth/"; fi
	@echo "[NTH Release] ✓ Installed to $(DESTDIR)$(PREFIX)/bin"

uninstall:
	@rm -f "$(DESTDIR)$(PREFIX)/bin/nth" "$(DESTDIR)$(PREFIX)/bin/nth-sovereign" "$(DESTDIR)$(PREFIX)/bin/nth-modular"
	@rm -rf "$(DESTDIR)$(PREFIX)/lib/nth"
	@echo "[NTH Release] ✓ Uninstalled from $(DESTDIR)$(PREFIX)/bin"

dist: seed sovereign modular
	@rm -rf dist
	@mkdir -p "dist/nth-$(VERSION)-linux-x86_64/bin" "dist/nth-$(VERSION)-linux-x86_64/lib" "dist/nth-$(VERSION)-linux-x86_64/docs"
	@install -m 755 nth "dist/nth-$(VERSION)-linux-x86_64/bin/nth"
	@install -m 755 nth-sovereign "dist/nth-$(VERSION)-linux-x86_64/bin/nth-sovereign"
	@install -m 755 nth-modular "dist/nth-$(VERSION)-linux-x86_64/bin/nth-modular"
	@cp -r lib/* "dist/nth-$(VERSION)-linux-x86_64/lib/"
	@cp README.md LICENSE SPEC.md TUTORIAL.md CHANGELOG.md SECURITY.md CODE_OF_CONDUCT.md "dist/nth-$(VERSION)-linux-x86_64/"
	@if [ -f docs/ABI_STABILITY.md ]; then cp docs/ABI_STABILITY.md "dist/nth-$(VERSION)-linux-x86_64/docs/"; fi
	@tar -czf "dist/nth-$(VERSION)-linux-x86_64.tar.gz" -C dist "nth-$(VERSION)-linux-x86_64"
	@rm -rf "dist/nth-$(VERSION)-linux-x86_64"
	@(cd dist && sha256sum "nth-$(VERSION)-linux-x86_64.tar.gz" > "nth-$(VERSION)-linux-x86_64.tar.gz.sha256")
	@echo "[NTH Release] ✓ Created dist/nth-$(VERSION)-linux-x86_64.tar.gz"
