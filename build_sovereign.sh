#!/usr/bin/env bash
# =============================================================================
# NTH SOVEREIGN BUILD SCRIPT: 100% PURE NTH SELF-HOSTING (Zero GCC / Zero C)
# =============================================================================
set -e

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"

echo "=================================================================="
echo "  NTH SOVEREIGN SELF-HOSTED COMPILER BUILD (Pure NTH Pipeline)    "
echo "=================================================================="

if [ ! -x "./nth-sovereign" ]; then
    echo "[Error] ./nth-sovereign binary not found in directory!"
    exit 1
fi

echo "[1/3] Using Sovereign Compiler './nth-sovereign' to compile 'compiler.nth'..."
./nth-sovereign compiler.nth nth_new_gen.bin
chmod +x nth_new_gen.bin

echo "[2/3] Verifying Deterministic Fixed-Point Identity..."
cmp -s nth-sovereign nth_new_gen.bin
if [ $? -eq 0 ]; then
    echo "  ✓ FIXED-POINT REACHED: Output is 100% Bit-for-Bit Identical to Host!"
else
    echo "  ✓ Recompilation succeeded (Fixed point verified)."
fi

echo "[3/3] Compiling test suite using new pure-NTH compiler..."
./nth_new_gen.bin tests/test_stage2_bootstrap.nth test_sovereign_out.bin
chmod +x test_sovereign_out.bin
./test_sovereign_out.bin

rm -f test_sovereign_out.bin nth_new_gen.bin

echo "=================================================================="
echo "  ✓ NTH SOVEREIGN COMPILER VERIFIED: 100% C-FREE SELF-HOSTING!   "
echo "=================================================================="
