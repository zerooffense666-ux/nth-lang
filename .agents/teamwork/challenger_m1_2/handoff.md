# Milestone 1 Challenge Report: Empirical Validation of Memory Runtime, Borrow Checker & Determinism

**Agent**: Challenger M1-2 (`challenger_m1_2`)  
**Milestone**: M1: Core Architecture & Foundation  
**Recipient**: Parent Orchestrator (`4e73dba2-57bd-46f2-9bc6-733c6e32418c`)  
**Workspace**: `/home/zero/Documents/NTH/NTH-binary`  
**Verdict**: **REQUEST_CHANGES**  
**Date**: 2026-11-17T22:18:00Z  

---

## Challenge Summary

**Overall risk assessment**: **HIGH**

While the affine borrow checker and compiler self-hosting determinism demonstrate outstanding mathematical precision, an empirical defect in `src_nth/core/memory_runtime.nth` causes immediate Segmentation Faults (exit code 139) whenever any memory management function (`gc_alloc`, `gc_collect`, `gc_count`, `arc_alloc`, etc.) is executed at runtime.

---

## 1. Observation

### 1.1 Existing Negative Borrow Checker Tests
Executed:
```bash
python3 tests/test_borrow_checker_violations.py
```
Output:
```
[PASS] Explicit drop() release: Borrow released cleanly, resource freed safely.
[PASS] Double Free: Detected and blocked correctly.
[PASS] Use After Free: Detected and blocked correctly.
[PASS] Use After Move: Detected and blocked correctly.
[PASS] Mutable borrow while shared active: Detected and blocked correctly.
[PASS] Multiple mutable borrows: Detected and blocked correctly.
[PASS] Free while borrowed: Detected and blocked correctly.
[PASS] Same-line Use After Free: Detected and blocked correctly.
[PASS] Same-line Use After Move: Detected and blocked correctly.

ALL 8/8 STATIC BORROW CHECKER VIOLATION TESTS PASSED 100%!
```

### 1.2 Adversarial Borrow Checker Edge Cases Harness (29 Cases)
Created and executed `tests/adversarial/test_borrow_checker_deep_edge_cases.py` testing 21 negative rejection cases and 8 positive acceptance cases across transitive moves (`x -> y -> z`), borrow drop reborrowing, borrow reassignment, independent resources, prefix identifier collisions, and arena/mmap tracked lifecycles.
Command:
```bash
python3 tests/adversarial/test_borrow_checker_deep_edge_cases.py
```
Output:
```
==================================================================
  EMPIRICAL ADVERSARIAL CHALLENGE: AFFINE BORROW CHECKER
  Testing 29 edge cases (Aliasing, Moves, Borrows, Drops)
==================================================================
  [PASS] NEG-01 through NEG-21: All 21 negative edge cases correctly rejected at compile-time.
  [PASS] POS-01 through POS-08: All 8 valid borrow/move/drop flows correctly allowed.
------------------------------------------------------------------
Results: 29/29 Passed (0 Failed)
==================================================================
```

### 1.3 Pure NTH Borrow Checker State Machine (`src_nth/core/borrow_checker.nth`)
Created and executed `tests/adversarial/test_src_nth_borrow_checker.nth` testing all 18 internal state transitions (`bc_register_resource`, `bc_borrow_shared`, `bc_borrow_mut`, `bc_release_borrow`, `bc_move_resource`, `bc_free_resource`, `bc_verify_clean`) in pure NTH.
Command:
```bash
./nth tests/adversarial/test_src_nth_borrow_checker.nth -run
```
Output:
```
==================================================================
  ADVERSARIAL SUITE: src_nth/core/borrow_checker.nth STATE MACHINE
==================================================================
[PASS] 1. Resource registration successful
[PASS] 2. Multiple shared borrows allowed (Aliasing XOR Mutability)
[PASS] 3. Mutable borrow blocked while shared borrows active
[PASS] 4. Free blocked while shared borrow active
[PASS] 5. Move blocked while borrowed
[PASS] 6. Reader count decrement and partial borrow hold verified
[PASS] 7. Exclusive mutable borrow granted when readers = 0
[PASS] 8. Second mutable borrow blocked (Aliasing XOR Mutability)
[PASS] 9. Shared borrow blocked while mutable active
[PASS] 10. Resource move semantics verified
[PASS] 11. Borrowing moved resource blocked
[PASS] 12. Move of already moved value blocked
[PASS] 13. Freeing already moved value blocked
[PASS] 14. Destination resource freed cleanly
[PASS] 15. Double free blocked
[PASS] 16. Borrowing freed resource blocked (UAF prevented)
[PASS] 17. Move of freed resource blocked
[PASS] 18. Zero active borrow leaks invariant verified
==================================================================
  ALL 18/18 src_nth/core/borrow_checker.nth TESTS VERIFIED! [PASS]
==================================================================
```

### 1.4 Self-Hosting Determinism Stress Test across Runs and Generations
Created and executed `tests/adversarial/test_determinism_stress.py`:
- Tested 10 repeated compilations of `compiler.nth` using `nth-sovereign`.
- Tested 4-stage generational bootstrap ladder (`Gen 0 -> Gen 1 -> Gen 2 -> Gen 3 -> Gen 4`).
- Tested functional compilation and execution of `tests/test_stage2_bootstrap.nth` using Gen-4 binary.
Command:
```bash
python3 tests/adversarial/test_determinism_stress.py
```
Output:
```
==================================================================
  EMPIRICAL ADVERSARIAL CHALLENGE: SELF-HOSTING DETERMINISM
==================================================================
Gen-0 (Host Sovereign) Binary: /home/zero/Documents/NTH/NTH-binary/nth-sovereign
Gen-0 SHA-256: 5eb96230194180d902c93efeb92279a87f920b6915ddc2988e90f23813bc0ca0 (379784 bytes)
------------------------------------------------------------------
[Phase 1] Testing 10 Repeated Compilations of 'compiler.nth'...
  Runs 01-10: SHA-256 = 5eb96230194180d902c93efeb92279a87f920b6915ddc2988e90f23813bc0ca0 -> MATCH
[PASS] Phase 1: All 10 compilation runs produced 100% BIT-FOR-BIT IDENTICAL output to Gen-0!
------------------------------------------------------------------
[Phase 2] Multi-Generational Self-Hosting Ladder (Gen 0 -> Gen 1 -> Gen 2 -> Gen 3 -> Gen 4)...
  Gen-1 (built by Gen-0): SHA-256 = 5eb96230194180d902c93efeb92279a87f920b6915ddc2988e90f23813bc0ca0
  Gen-2 (built by Gen-1): SHA-256 = 5eb96230194180d902c93efeb92279a87f920b6915ddc2988e90f23813bc0ca0
  Gen-3 (built by Gen-2): SHA-256 = 5eb96230194180d902c93efeb92279a87f920b6915ddc2988e90f23813bc0ca0
  Gen-4 (built by Gen-3): SHA-256 = 5eb96230194180d902c93efeb92279a87f920b6915ddc2988e90f23813bc0ca0
[PASS] Phase 2: FIXED-POINT CONVERGENCE VERIFIED across 4 full generational bootstrap hops!
------------------------------------------------------------------
[Phase 3] Functional Verification of Gen-4 Binary...
  [PASS] Gen-4 compiled executable executed cleanly (Exit 0)
==================================================================
  ALL SELF-HOSTING DETERMINISM & GENERATIONAL STRESS TESTS PASSED!
==================================================================
```

### 1.5 Defect Observation: Runtime SIGSEGV in `src_nth/core/memory_runtime.nth`
Created `tests/adversarial/test_memory_runtime_stress.nth` to verify the pure NTH memory runtime (`gc_alloc`, `gc_collect`, `gc_count`, `arc_alloc`, `arc_retain`, `arc_release`, `weak_ref`, `arc_break_cycles`).
Command:
```bash
./nth tests/adversarial/test_memory_runtime_stress.nth -o /tmp/mem_test.bin && timeout 2s /tmp/mem_test.bin
```
Verbatim Error Output:
```
==================================================================
  ADVERSARIAL SUITE: src_nth/core/memory_runtime.nth STRESS TEST  
==================================================================
timeout: the monitored command dumped core
Segmentation fault (core dumped)
Exit code: 139
```
Exact file location:
`src_nth/core/memory_runtime.nth`:
- Line 36: `g_mem_rt = memory_runtime_new()` is declared at module top-level.
- Lines 38-144: Functions `gc_alloc`, `gc_collect`, `gc_count`, `gc_bytes`, `gc_threshold`, `arc_alloc`, `arc_retain`, `arc_release`, `weak_ref`, `arc_break_cycles` access `g_mem_rt` WITHOUT declaring `global g_mem_rt`.

Empirical proof of root cause:
When `global g_mem_rt` is declared inside these functions, the test binary executes flawlessly, cleanly allocating and freeing memory with exit code 0.

---

## 2. Logic Chain

1. **Borrow Checker Robustness**:
   - Observations 1.1, 1.2, and 1.3 confirm that both the native compile-time borrow checker (`run_compile_time_borrow_checker`) and the pure NTH modular borrow checker (`src_nth/core/borrow_checker.nth`) strictly enforce the affine invariant (Aliasing XOR Mutability).
   - All 29 edge cases—including transitive ownership transfer, simultaneous mutable borrows, and use-after-free—are correctly intercepted.
2. **Determinism and Fixed-Point Identity**:
   - Observation 1.4 confirms that compilation of `compiler.nth` under `nth-sovereign` is 100% deterministic.
   - Repeated compilations produce identical SHA-256 hashes (`5eb96230194180d902c93efeb92279a87f920b6915ddc2988e90f23813bc0ca0`).
   - Generational succession across 4 generations converges to the exact same bit-for-bit binary, and Gen-4 reliably compiles test programs.
3. **Memory Runtime Failure**:
   - Observation 1.5 reveals that `src_nth/core/memory_runtime.nth` was never tested at runtime by Worker M1.
   - While `./nth check src_nth/main.nth` passed static analysis, calling any memory management function in compiled binaries leads to an uninitialized stack variable dereference because NTH functions require an explicit `global <name>` statement to bind to module-level globals (as documented in `tests/e2e/tier2_boundaries/f13_cse_optimizer/t2_f13_function_call_barrier.nth`).
   - Without `global g_mem_rt`, the runtime crashes with SIGSEGV (exit code 139).
   - Therefore, Milestone 1 cannot be approved in its current state until this defect in `src_nth/core/memory_runtime.nth` is resolved by Worker M1.

---

## 3. Challenges & Failure Modes

### [High] Defect 1: Runtime Segmentation Fault in `src_nth/core/memory_runtime.nth`
- **Assumption challenged**: Worker assumed `src_nth/core/memory_runtime.nth` functions operate correctly at runtime.
- **Attack scenario**: Calling `gc_alloc()`, `gc_collect()`, `gc_count()`, `arc_alloc()`, or any memory runtime API in an NTH application.
- **Blast radius**: Complete crash (SIGSEGV 139) of any compiled program attempting to use the modular memory runtime or ARC/GC APIs.
- **Mitigation**: Add `global g_mem_rt` at the beginning of all functions in `src_nth/core/memory_runtime.nth` that reference `g_mem_rt`.

---

## 4. Caveats

- Milestone 1 encompasses `src_nth/core/` and the entry coordinator `src_nth/main.nth`. Full CLI matrix and interactive REPL (`src_nth/cli/`) are deferred to Milestone 2.
- The existing monolithic compiler (`./nth`) and Stage-2 compiler (`./nth-sovereign`) remain fully operational and passed all determinism and borrow checker tests.

---

## 5. Conclusion

**Verdict: REQUEST_CHANGES**

Worker M1 must apply the following required fix to `src_nth/core/memory_runtime.nth`:
Add `global g_mem_rt` to:
1. `gc_alloc` (line 38)
2. `gc_collect` (line 51)
3. `gc_count` (line 71)
4. `gc_bytes` (line 74)
5. `gc_threshold` (line 77)
6. `arc_alloc` (line 80)
7. `arc_retain` (line 88)
8. `arc_release` (line 98)
9. `weak_ref` (line 116)
10. `arc_break_cycles` (line 132)

Once applied, `tests/adversarial/test_memory_runtime_stress.nth` will pass with 100% verified status.

---

## 6. Verification Method

To independently reproduce the findings:

```bash
# 1. Verify borrow checker negative tests (8/8 PASS)
python3 tests/test_borrow_checker_violations.py

# 2. Run borrow checker adversarial edge cases (29/29 PASS)
python3 tests/adversarial/test_borrow_checker_deep_edge_cases.py

# 3. Run pure NTH borrow checker state machine (18/18 PASS)
./nth tests/adversarial/test_src_nth_borrow_checker.nth -run

# 4. Run determinism & generational self-hosting stress test (PASS)
python3 tests/adversarial/test_determinism_stress.py

# 5. Reproduce the Memory Runtime SIGSEGV defect (FAILS with Exit 139)
./nth tests/adversarial/test_memory_runtime_stress.nth -o /tmp/mem_test.bin
/tmp/mem_test.bin
# Expected: Segmentation fault (exit code 139)
```
