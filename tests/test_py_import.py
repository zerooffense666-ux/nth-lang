import sys
import os

tests_dir = os.path.dirname(os.path.abspath(__file__))
if tests_dir not in sys.path:
    sys.path.insert(0, tests_dir)

print("=== NTH POLYGLOT NATIVE PYTHON IMPORT TEST ===")
import fast_math

print("[1] Module 'fast_math' imported successfully into Python runtime!")

# 1. fast_add
r1 = fast_math.fast_add(40, 2)
print(f"  fast_add(40, 2) = {r1}")
assert r1 == 42, f"Expected 42, got {r1}"
print("  -> PASS: Native fast_add executed cleanly")

# 2. fast_mul
r2 = fast_math.fast_mul(12, 12)
print(f"  fast_mul(12, 12) = {r2}")
assert r2 == 144, f"Expected 144, got {r2}"
print("  -> PASS: Native fast_mul executed cleanly")

# 3. fast_collatz
r3 = fast_math.fast_collatz(27)
print(f"  fast_collatz(27) = {r3}")
assert r3 == 111, f"Expected 111, got {r3}"
print("  -> PASS: Native fast_collatz (111 steps) computed at raw C speed!")

print("\n[SUCCESS] NTH Polyglot Python Native C-Extension Verified!")
