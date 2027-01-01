#!/usr/bin/env bash
# =============================================================================
# NTH SOVEREIGN BUILD SCRIPT: 100% PURE NTH SELF-HOSTING (Zero GCC / Zero C)
# 3-Generation Deterministic Fixed-Point Bootstrap Ladder
# =============================================================================
set -e

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"

echo "=================================================================="
echo "  NTH SOVEREIGN PURE NTH BOOTSTRAP LADDER (Zero GCC / Zero C)    "
echo "=================================================================="

if [ ! -x "./nth-sovereign" ]; then
    if [ -x "./nth" ]; then
        echo "[Stage 0] ./nth-sovereign not found; bootstrapping from compiler.nth via ./nth..."
        ./nth compiler.nth -o nth-sovereign
    else
        echo "[Error] Neither ./nth-sovereign nor ./nth seed compiler was found! Run 'make seed' first."
        exit 1
    fi
fi

echo "[1/4] Generation 1 ('./nth-sovereign') compiling 'compiler.nth' -> 'nth_gen2.bin'..."
./nth-sovereign compiler.nth nth_gen2.bin
chmod +x nth_gen2.bin

echo "[2/4] Generation 2 ('./nth_gen2.bin') compiling 'compiler.nth' -> 'nth_gen3.bin'..."
./nth_gen2.bin compiler.nth nth_gen3.bin
chmod +x nth_gen3.bin

echo "[3/4] Generation 3 ('./nth_gen3.bin') compiling 'compiler.nth' -> 'nth_gen4.bin'..."
./nth_gen3.bin compiler.nth nth_gen4.bin
chmod +x nth_gen4.bin

echo "[4/4] Verifying Bit-for-Bit Identity Across All Generations..."
H_HOST=$(sha256sum ./nth-sovereign | cut -d' ' -f1)
H_GEN2=$(sha256sum ./nth_gen2.bin | cut -d' ' -f1)
H_GEN3=$(sha256sum ./nth_gen3.bin | cut -d' ' -f1)
H_GEN4=$(sha256sum ./nth_gen4.bin | cut -d' ' -f1)

echo "  • Host Sovereign SHA256 : $H_HOST"
echo "  • Generation 2 SHA256   : $H_GEN2"
echo "  • Generation 3 SHA256   : $H_GEN3"
echo "  • Generation 4 SHA256   : $H_GEN4"

if [ "$H_GEN2" = "$H_GEN3" ] && [ "$H_GEN3" = "$H_GEN4" ]; then
    echo "  ✓ 100% DETERMINISTIC FIXED-POINT REACHED (Gen 2 == Gen 3 == Gen 4)!"
else
    echo "[Error] Fixed point mismatch between generations!"
    exit 1
fi

echo -e "\n[Verification] Compiling test program with Generation-3 Pure NTH Compiler..."
./nth_gen3.bin tests/test_stage2_bootstrap.nth test_sovereign_out.bin
chmod +x test_sovereign_out.bin
./test_sovereign_out.bin

rm -f test_sovereign_out.bin nth_gen2.bin nth_gen3.bin nth_gen4.bin

echo "=================================================================="
echo "  ✓ NTH SOVEREIGN COMPILER VERIFIED: 100% PURE NTH BOOTSTRAPPING! "
echo "  Zero C | Zero GCC | Zero Clang | Mathematical Fixed Point OK    "
echo "=================================================================="
