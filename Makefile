# =============================================================================
# NTH SUPER PROGRAMMING LANGUAGE MASTER MAKEFILE
# Complete Self-Hosting & Multi-Target Build Pipeline
# =============================================================================

CC ?= gcc
CFLAGS ?= -O2 -Wall -Wextra

.PHONY: all sovereign test e2e clean bootstrap

all: sovereign

# 100% Pure NTH Sovereign Self-Hosting (Zero GCC / Zero C)
sovereign:
	@bash build_sovereign.sh

# Run Multi-File Native Test Suites
test:
	@./nth test

# Run 330 E2E Verification Suites
e2e:
	@python3 tests/e2e/run_e2e_tests.py

# 3-Stage Deterministic Fixed-Point Ladder
bootstrap:
	@./nth bootstrap .

# Legacy Bootstrap Seed Recompilation
seed:
	$(CC) $(CFLAGS) src/native_compiler.c -o nth

clean:
	@rm -f *.o *.bin *.exe *.macho *.bundle *.wasm test_out.bin /tmp/.nth_*

install:
	@install -m 755 nth /usr/local/bin/nth 2>/dev/null || cp nth /usr/local/bin/nth
	@install -m 755 nth-sovereign /usr/local/bin/nth-sovereign 2>/dev/null || cp nth-sovereign /usr/local/bin/nth-sovereign
	@mkdir -p /usr/local/lib/nth 2>/dev/null || true
	@cp -r lib/* /usr/local/lib/nth/ 2>/dev/null || true
	@echo "[NTH Release] ✓ Successfully installed to /usr/local/bin/nth"

uninstall:
	@rm -f /usr/local/bin/nth /usr/local/bin/nth-sovereign
	@rm -rf /usr/local/lib/nth
	@echo "[NTH Release] ✓ Successfully uninstalled from /usr/local/bin/nth"
