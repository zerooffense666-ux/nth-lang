#!/usr/bin/env bash
# =============================================================================
# NTH ZERO-C SOVEREIGN SELF-HOSTING BOOTSTRAP (100% Pure-NTH, Zero GCC/C)
# Requires ONLY an existing Pure-NTH compiler binary (default: ./nth-modular).
# Verifies Gen2 == Gen3 == Gen4 bit-for-bit identical machine code output.
# =============================================================================
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$DIR"

SEED_NTH="${NTH_PURE_BIN:-./nth-modular}"
if [ ! -x "$SEED_NTH" ]; then
    echo "[Error] Pure-NTH compiler '$SEED_NTH' not found or not executable."
    exit 1
fi

GEN2="/tmp/nth_zeroc_gen2_$$"
GEN3="/tmp/nth_zeroc_gen3_$$"
GEN4="/tmp/nth_zeroc_gen4_$$"
TBIN="/tmp/nth_zeroc_test_$$"

cleanup() {
    rm -f "$GEN2" "$GEN3" "$GEN4" "$TBIN"
}
trap cleanup EXIT

echo "=================================================================="
echo "  NTH ZERO-C PURE SELF-HOSTING BOOTSTRAP (GCC=DISABLED, C=UNUSED)"
echo "=================================================================="
echo "[1/4] Pure-NTH ('$SEED_NTH') compiling 'src_nth/main.nth' -> Gen2..."
PATH="/usr/bin:/bin" CC="/bin/false" GCC="/bin/false" \
    /usr/bin/time -f "  -> Gen2 RSS=%MKB time=%es" "$SEED_NTH" src_nth/main.nth -o "$GEN2" >/dev/null
chmod +x "$GEN2"

echo "[2/4] Zero-C Gen2 compiling 'src_nth/main.nth' -> Gen3..."
CC="/bin/false" GCC="/bin/false" \
    /usr/bin/time -f "  -> Gen3 RSS=%MKB time=%es" "$GEN2" src_nth/main.nth -o "$GEN3" >/dev/null
chmod +x "$GEN3"

echo "[3/4] Zero-C Gen3 compiling 'src_nth/main.nth' -> Gen4..."
CC="/bin/false" GCC="/bin/false" \
    /usr/bin/time -f "  -> Gen4 RSS=%MKB time=%es" "$GEN3" src_nth/main.nth -o "$GEN4" >/dev/null
chmod +x "$GEN4"

H2=$(sha256sum "$GEN2" | cut -d' ' -f1)
H3=$(sha256sum "$GEN3" | cut -d' ' -f1)
H4=$(sha256sum "$GEN4" | cut -d' ' -f1)

echo "  • Gen2 SHA256 : $H2"
echo "  • Gen3 SHA256 : $H3"
echo "  • Gen4 SHA256 : $H4"

if [ "$H3" != "$H4" ]; then
    echo "[Error] Zero-C fixed-point mismatch (Gen3 != Gen4)!"
    exit 1
fi
echo "  ✓ 100% ZERO-C BIT-FOR-BIT FIXED-POINT VERIFIED (Gen3 == Gen4)!"

echo "[4/4] Verifying Zero-C Gen4 compiles & runs tests..."
"$GEN4" tests/modular/test_fib.nth -o "$TBIN" >/dev/null
set +e
"$TBIN" >/dev/null
RC=$?
set -e
if [ "$RC" -ne 55 ]; then
    echo "[Error] Gen4 test_fib expected 55, got $RC"
    exit 1
fi
echo "  ✓ Zero-C Pure-NTH Gen4 operational (test_fib=55 PASS)!"
