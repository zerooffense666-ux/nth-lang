#!/usr/bin/env bash
# =============================================================================
# NTH MODULAR SOVEREIGN BUILD SCRIPT: 100% PURE-NTH SELF-HOSTING
# Verifies 3-Generation Bit-for-Bit Fixed Point of src_nth/main.nth
# =============================================================================
set -e

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"

echo "=================================================================="
echo "  NTH MODULAR PURE-NTH SELF-HOSTING BOOTSTRAP LADDER (38 Modules)"
echo "=================================================================="

if [ ! -x "./nth-modular" ]; then
    echo "[0/5] Building ./nth-modular from host seed..."
    make modular
fi

GEN2="/tmp/nth_mod_gen2_$$"
GEN3="/tmp/nth_mod_gen3_$$"
GEN4="/tmp/nth_mod_gen4_$$"
GEN5="/tmp/nth_mod_gen5_$$"
TBIN="/tmp/nth_mod_test_$$"

cleanup() {
    rm -f "$GEN2" "$GEN3" "$GEN4" "$GEN5" "$TBIN"
}
trap cleanup EXIT

echo "[1/5] Host-modular ('./nth-modular') compiling 'src_nth/main.nth' -> Gen2..."
./nth-modular src_nth/main.nth -o "$GEN2" >/dev/null
chmod +x "$GEN2"

echo "[2/5] Pure-NTH Gen2 compiling 'src_nth/main.nth' (-O2) -> Gen3..."
"$GEN2" src_nth/main.nth -o "$GEN3" >/dev/null
chmod +x "$GEN3"

echo "[3/5] Pure-NTH Gen3 compiling 'src_nth/main.nth' (-O2) -> Gen4..."
"$GEN3" src_nth/main.nth -o "$GEN4" >/dev/null
chmod +x "$GEN4"

echo "[4/5] Pure-NTH Gen4 compiling 'src_nth/main.nth' (-O2) -> Gen5..."
"$GEN4" src_nth/main.nth -o "$GEN5" >/dev/null
chmod +x "$GEN5"

H_GEN2=$(sha256sum "$GEN2" | cut -d' ' -f1)
H_GEN3=$(sha256sum "$GEN3" | cut -d' ' -f1)
H_GEN4=$(sha256sum "$GEN4" | cut -d' ' -f1)
H_GEN5=$(sha256sum "$GEN5" | cut -d' ' -f1)

echo "  • Gen2 SHA256 (from seed-built modular) : $H_GEN2"
echo "  • Gen3 SHA256 (Pure-NTH -O2 Gen2 output)  : $H_GEN3"
echo "  • Gen4 SHA256 (Pure-NTH -O2 Gen3 output)  : $H_GEN4"
echo "  • Gen5 SHA256 (Pure-NTH -O2 Gen4 output)  : $H_GEN5"

if [ "$H_GEN3" = "$H_GEN4" ] && [ "$H_GEN4" = "$H_GEN5" ]; then
    echo "  ✓ 100% DETERMINISTIC FIXED-POINT REACHED (Gen3 == Gen4 == Gen5)!"
else
    echo "[Error] Fixed-point mismatch across Pure-NTH generations!"
    exit 1
fi

echo "[5/5] Verifying Pure-NTH Gen4 compiler on modular unit tests..."
"$GEN4" tests/modular/test_fn.nth -o "$TBIN" >/dev/null
set +e
"$TBIN" >/dev/null
RC=$?
set -e
if [ "$RC" -ne 42 ]; then
    echo "[Error] test_fn.nth expected exit 42, got $RC"
    exit 1
fi

"$GEN4" tests/modular/test_fib.nth -o "$TBIN" >/dev/null
set +e
"$TBIN" >/dev/null
RC=$?
set -e
if [ "$RC" -ne 55 ]; then
    echo "[Error] test_fib.nth expected exit 55, got $RC"
    exit 1
fi

"$GEN4" tests/modular/test_args.nth -o "$TBIN" >/dev/null
ARGS_OUT=$("$TBIN" hello world)
if ! echo "$ARGS_OUT" | grep -q "args len: 3" || ! echo "$ARGS_OUT" | grep -q "arg: world"; then
    echo "[Error] test_args.nth output mismatch: $ARGS_OUT"
    exit 1
fi

"$GEN4" tests/modular/test_slice.nth -o "$TBIN" >/dev/null
SLICE_OUT=$("$TBIN")
if ! echo "$SLICE_OUT" | grep -q "sub: hello" || ! echo "$SLICE_OUT" | grep -q "MATCH"; then
    echo "[Error] test_slice.nth output mismatch: $SLICE_OUT"
    exit 1
fi

echo "  ✓ Gen4 Pure-NTH verified: test_fn(42), test_fib(55), test_args, test_slice PASS!"
echo "=================================================================="
echo "  ✓ NTH MODULAR COMPILER SELF-HOSTING VERIFIED (Gen3 == Gen4 == Gen5)"
echo "=================================================================="
