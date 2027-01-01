#!/usr/bin/env python3
"""
Adversarial Stress Test Matrix for Milestone M5 (Multi-Core Concurrency & TLS Client)
Author: reviewer_m5_2 (Adversarial Critic)
"""

import os
import sys
import time
import socket
import ssl
import threading
import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
COMPILER = Path(os.environ.get("COMPILER", str(REPO_ROOT / "nth")))
if not COMPILER.is_absolute():
    COMPILER = REPO_ROOT / COMPILER
ADVERSARIAL_DIR = REPO_ROOT / "tests" / "adversarial"
BIN_DIR = ADVERSARIAL_DIR / ".bin"
BIN_DIR.mkdir(parents=True, exist_ok=True)

def compile_and_run(nth_source_code: str, name: str, timeout=30):
    src_file = ADVERSARIAL_DIR / f"{name}.nth"
    bin_file = BIN_DIR / f"{name}.bin"
    src_file.write_text(nth_source_code)
    try:
        # 1. Compile
        cp = subprocess.run(
            [str(COMPILER), str(src_file), "-o", str(bin_file)],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            timeout=20,
        )
        if cp.returncode != 0:
            return False, f"Compilation failed: {cp.stderr}\n{cp.stdout}"

        # 2. Execute
        rp = subprocess.run(
            [str(bin_file)],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        return (rp.returncode == 0), f"Exit code: {rp.returncode}\nStdout: {rp.stdout}\nStderr: {rp.stderr}"
    except subprocess.TimeoutExpired:
        return False, f"Execution timed out (> {timeout}s) - Deadlock!"
    except Exception as e:
        return False, f"Exception: {e}"
    finally:
        if src_file.exists():
            src_file.unlink()
        if bin_file.exists():
            bin_file.unlink()

def test_high_contention_channel():
    print("[ADVERSARIAL] Test 1: High-Contention MPSC Channel (8 workers, 200 items each, cap=4)...", end=" ", flush=True)
    code = """
import "lib/channel.nth"

struct Cfg:
    ch: Channel
    wg: WaitGroup
    wid: int
    items: int

fn producer(cfg):
    ch = cfg.ch
    wg = cfg.wg
    wid = cfg.wid
    n = cfg.items
    i = 1
    while i <= n:
        chan_send_blocking(ch, wid * 10000 + i)
        i = i + 1
    wg_done(wg)

NUM_WORKERS = 8
ITEMS = 200
TOTAL = 1600

ch = chan_make(4) // very small buffer to force extreme contention
wg = wg_make()
wg_add(wg, NUM_WORKERS)

w1 = Cfg(ch, wg, 1, ITEMS)
w2 = Cfg(ch, wg, 2, ITEMS)
w3 = Cfg(ch, wg, 3, ITEMS)
w4 = Cfg(ch, wg, 4, ITEMS)
w5 = Cfg(ch, wg, 5, ITEMS)
w6 = Cfg(ch, wg, 6, ITEMS)
w7 = Cfg(ch, wg, 7, ITEMS)
w8 = Cfg(ch, wg, 8, ITEMS)

spawn(producer, w1)
spawn(producer, w2)
spawn(producer, w3)
spawn(producer, w4)
spawn(producer, w5)
spawn(producer, w6)
spawn(producer, w7)
spawn(producer, w8)

recv_count = 0
total_sum = 0
while recv_count < TOTAL:
    val = chan_recv(ch)
    if val > 0:
        total_sum = total_sum + val
        recv_count = recv_count + 1
    else:
        hardware.pause()

wg_wait(wg)
assert(recv_count == TOTAL, "All items received")

// Expected sum:
// for w in 1..8: sum(w*10000 + i for i in 1..200) = 200*10000*w + 200*201/2 = 2000000*w + 20100
// sum for w=1..8: 2000000 * 36 + 20100 * 8 = 72000000 + 160800 = 72160800
assert(total_sum == 72160800, "Sum matches exact math")

chan_close(ch)
chan_free(ch)
wg_free(wg)
print("[PASS]")
"""
    ok, out = compile_and_run(code, "adv_chan_stress", timeout=30)
    if ok and "[PASS]" in out:
        print("PASSED")
        return True
    else:
        print(f"FAILED!\n{out}")
        return False

def test_channel_closure_race():
    print("[ADVERSARIAL] Test 2: Channel Closure Under Concurrent Send Attempts...", end=" ", flush=True)
    code = """
import "lib/channel.nth"

struct CloseCfg:
    ch: Channel
    wg: WaitGroup

fn aggressive_sender(cfg):
    ch = cfg.ch
    wg = cfg.wg
    i = 0
    while i < 500:
        rc = chan_send(ch, 42)
        if rc == -1:
            // Channel closed, terminate early
            i = 500
        else:
            i = i + 1
    wg_done(wg)

ch = chan_make(8)
wg = wg_make()
wg_add(wg, 4)

c1 = CloseCfg(ch, wg)
c2 = CloseCfg(ch, wg)
c3 = CloseCfg(ch, wg)
c4 = CloseCfg(ch, wg)

spawn(aggressive_sender, c1)
spawn(aggressive_sender, c2)
spawn(aggressive_sender, c3)
spawn(aggressive_sender, c4)

time.sleep_ms(2)
chan_close(ch)

wg_wait(wg)
assert(chan_is_closed(ch) == 1, "Channel marked closed")

chan_free(ch)
wg_free(wg)
print("[PASS]")
"""
    ok, out = compile_and_run(code, "adv_chan_close", timeout=20)
    if ok and "[PASS]" in out:
        print("PASSED")
        return True
    else:
        print(f"FAILED!\n{out}")
        return False

def test_waitgroup_scalability():
    print("[ADVERSARIAL] Test 3: WaitGroup Heavy Atomic Increment (16 workers * 10,000 iters = 160,000)...", end=" ", flush=True)
    code = """
import "lib/channel.nth"

struct WGScaleCfg:
    wg: WaitGroup
    counter: int
    iters: int

fn worker(cfg):
    wg = cfg.wg
    c = cfg.counter
    n = cfg.iters
    i = 0
    while i < n:
        atomic.fetch_add(c, 1)
        i = i + 1
    wg_done(wg)

NUM_WORKERS = 16
ITERS = 10000
EXPECTED = 160000

mem = raw.alloc(8)
poke64(mem, 0)

wg = wg_make()
wg_add(wg, NUM_WORKERS)

w1 = WGScaleCfg(wg, mem, ITERS)
w2 = WGScaleCfg(wg, mem, ITERS)
w3 = WGScaleCfg(wg, mem, ITERS)
w4 = WGScaleCfg(wg, mem, ITERS)
w5 = WGScaleCfg(wg, mem, ITERS)
w6 = WGScaleCfg(wg, mem, ITERS)
w7 = WGScaleCfg(wg, mem, ITERS)
w8 = WGScaleCfg(wg, mem, ITERS)
w9 = WGScaleCfg(wg, mem, ITERS)
w10 = WGScaleCfg(wg, mem, ITERS)
w11 = WGScaleCfg(wg, mem, ITERS)
w12 = WGScaleCfg(wg, mem, ITERS)
w13 = WGScaleCfg(wg, mem, ITERS)
w14 = WGScaleCfg(wg, mem, ITERS)
w15 = WGScaleCfg(wg, mem, ITERS)
w16 = WGScaleCfg(wg, mem, ITERS)

spawn(worker, w1)
spawn(worker, w2)
spawn(worker, w3)
spawn(worker, w4)
spawn(worker, w5)
spawn(worker, w6)
spawn(worker, w7)
spawn(worker, w8)
spawn(worker, w9)
spawn(worker, w10)
spawn(worker, w11)
spawn(worker, w12)
spawn(worker, w13)
spawn(worker, w14)
spawn(worker, w15)
spawn(worker, w16)

wg_wait(wg)
val = atomic.load(mem)
assert(val == EXPECTED, "160,000 exact increments")

wg_free(wg)
raw.free(mem)
print("[PASS]")
"""
    ok, out = compile_and_run(code, "adv_wg_scale", timeout=30)
    if ok and "[PASS]" in out:
        print("PASSED")
        return True
    else:
        print(f"FAILED!\n{out}")
        return False

def test_barrier_multi_round():
    print("[ADVERSARIAL] Test 4: Barrier Multi-Round Rendezvous (4 workers, 5 rounds)...", end=" ", flush=True)
    code = """
import "lib/channel.nth"

struct BMultiCfg:
    b: Barrier
    wg: WaitGroup
    rounds: int

fn b_worker(cfg):
    b = cfg.b
    wg = cfg.wg
    r = cfg.rounds
    i = 0
    while i < r:
        barrier_wait(b)
        i = i + 1
    wg_done(wg)

NUM_WORKERS = 4
ROUNDS = 5

b = barrier_make(NUM_WORKERS)
wg = wg_make()
wg_add(wg, NUM_WORKERS)

c1 = BMultiCfg(b, wg, ROUNDS)
c2 = BMultiCfg(b, wg, ROUNDS)
c3 = BMultiCfg(b, wg, ROUNDS)
c4 = BMultiCfg(b, wg, ROUNDS)

spawn(b_worker, c1)
spawn(b_worker, c2)
spawn(b_worker, c3)
b_worker(c4)

wg_wait(wg)
barrier_free(b)
wg_free(wg)
print("[PASS]")
"""
    ok, out = compile_and_run(code, "adv_barrier_multi", timeout=30)
    if ok and "[PASS]" in out:
        print("PASSED")
        return True
    else:
        print(f"FAILED!\n{out}")
        return False

def test_tls_connection_refused():
    print("[ADVERSARIAL] Test 5: TLS Connect to Unused Port (Graceful Error)...", end=" ", flush=True)
    code = """
import "lib/tls_client.nth"

ctx = tls_init_context()
// Connect to a closed port (e.g. 19999)
sock = tls_connect(ctx, "127.0.0.1", 19999)
assert(sock.is_connected == 0, "Connection refused yields is_connected == 0")
assert(sock.fd == -1, "Socket fd is -1")

// Ensure calling tls_send on disconnected socket fails gracefully
rc_send = tls_send(ctx, sock, "HELLO")
assert(rc_send == -1, "tls_send on unconnected returns -1")

// Ensure calling tls_close on disconnected socket is safe
rc_close = tls_close(ctx, sock)
assert(rc_close == 1, "tls_close safe")

tls_free_context(ctx)
print("[PASS]")
"""
    ok, out = compile_and_run(code, "adv_tls_conn_refused", timeout=20)
    if ok and "[PASS]" in out:
        print("PASSED")
        return True
    else:
        print(f"FAILED!\n{out}")
        return False

def test_tls_connect_to_plain_tcp():
    print("[ADVERSARIAL] Test 6: TLS Handshake against Plain Non-TLS Server (Handshake Failure)...", end=" ", flush=True)
    # Start a plain TCP server
    plain_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    plain_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    plain_sock.bind(("127.0.0.1", 19445))
    plain_sock.listen(1)
    
    server_running = True
    def plain_srv():
        while server_running:
            try:
                plain_sock.settimeout(0.5)
                conn, _ = plain_sock.accept()
                # Just hold connection or send plain text (which is not a valid TLS ServerHello)
                conn.sendall(b"HELLO_PLAIN_TCP")
                conn.close()
            except Exception:
                pass
                
    t = threading.Thread(target=plain_srv, daemon=True)
    t.start()

    code = """
import "lib/tls_client.nth"

ctx = tls_init_context()
// Connect to plain TCP port 19445
sock = tls_connect(ctx, "127.0.0.1", 19445)
// The SSL_connect handshake should fail because server is NOT speaking TLS!
assert(sock.is_connected == 0, "TLS handshake against plain TCP must fail")

tls_free_context(ctx)
print("[PASS]")
"""
    try:
        ok, out = compile_and_run(code, "adv_tls_plain_fail", timeout=20)
        if ok and "[PASS]" in out:
            print("PASSED")
            res = True
        else:
            print(f"FAILED!\n{out}")
            res = False
    finally:
        server_running = False
        plain_sock.close()
        t.join(timeout=1.0)
    return res

def test_channel_cap_zero_clamp():
    print("[ADVERSARIAL] Test 7: Channel Capacity Zero / Negative Clamping...", end=" ", flush=True)
    code = """
import "lib/channel.nth"

ch0 = chan_make(0)
assert(chan_cap(ch0) == 1, "chan_make(0) clamped to 1")
assert(chan_send(ch0, 10) == 1, "Send 1 succeeds")
assert(chan_send(ch0, 20) == 0, "Send 2 to full cap-1 channel returns 0")
assert(chan_recv(ch0) == 10, "Recv item 1")
assert(chan_recv(ch0) == -1, "Recv empty returns -1")
chan_free(ch0)

ch_neg = chan_make(-5)
assert(chan_cap(ch_neg) == 1, "chan_make(-5) clamped to 1")
chan_free(ch_neg)

print("[PASS]")
"""
    ok, out = compile_and_run(code, "adv_chan_clamp", timeout=20)
    if ok and "[PASS]" in out:
        print("PASSED")
        return True
    else:
        print(f"FAILED!\n{out}")
        return False

def main():
    print("=" * 70)
    print("  ADVERSARIAL CONCURRENCY & TLS STRESS TESTING SUITE (M5)")
    print("=" * 70)
    tests = [
        test_high_contention_channel,
        test_channel_closure_race,
        test_waitgroup_scalability,
        test_barrier_multi_round,
        test_tls_connection_refused,
        test_tls_connect_to_plain_tcp,
        test_channel_cap_zero_clamp,
    ]
    passed = 0
    for t in tests:
        if t():
            passed += 1
            
    print("=" * 70)
    print(f"Adversarial Results: {passed}/{len(tests)} passed ({passed/len(tests)*100:.1f}%)")
    print("=" * 70)
    
    try:
        BIN_DIR.rmdir()
    except Exception:
        pass
        
    if passed == len(tests):
        print("[ALL PASS] Adversarial stress suite 100% verified.")
        sys.exit(0)
    else:
        print("[FAIL] Some adversarial stress tests failed.")
        sys.exit(1)

if __name__ == "__main__":
    main()
