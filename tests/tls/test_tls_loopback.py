#!/usr/bin/env python3
"""
Test Suite: Encrypted TLS Loopback Network Verification (M5)
Feature: R5 - Real TLS 1.2/1.3 Client via Host OpenSSL FFI (libssl.so.3 / libcrypto.so.3)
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
COMPILER = REPO_ROOT / "nth"
TLS_DIR = REPO_ROOT / "tests" / "tls"
CERTS_DIR = TLS_DIR / ".certs"
BIN_DIR = TLS_DIR / ".bin"
PORT = 19443

TESTS = [
    {
        "name": "test_tls_echo",
        "file": TLS_DIR / "test_tls_echo.nth",
        "expect_stdout": "[PASS] test_tls_echo verified",
    },
    {
        "name": "test_tls_http",
        "file": TLS_DIR / "test_tls_http.nth",
        "expect_stdout": "[PASS] test_tls_http verified",
    },
    {
        "name": "test_tls_lifecycle",
        "file": TLS_DIR / "test_tls_lifecycle.nth",
        "expect_stdout": "[PASS] test_tls_lifecycle verified",
    },
]

class TLSServerThread:
    def __init__(self, port, cert_file, key_file):
        self.port = port
        self.cert_file = cert_file
        self.key_file = key_file
        self.running = False
        self.server_thread = None
        self.bind_sock = None

    def start(self):
        self.running = True
        self.server_thread = threading.Thread(target=self._run, daemon=True)
        self.server_thread.start()
        # Wait until server is listening
        for _ in range(50):
            try:
                s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                s.settimeout(0.1)
                s.connect(("127.0.0.1", self.port))
                s.close()
                break
            except Exception:
                time.sleep(0.05)

    def _run(self):
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(certfile=str(self.cert_file), keyfile=str(self.key_file))

        self.bind_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.bind_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.bind_sock.bind(("127.0.0.1", self.port))
        self.bind_sock.listen(10)
        self.bind_sock.settimeout(1.0)

        while self.running:
            try:
                raw_conn, addr = self.bind_sock.accept()
            except socket.timeout:
                continue
            except Exception:
                break

            try:
                with context.wrap_socket(raw_conn, server_side=True) as ssock:
                    ssock.settimeout(5.0)
                    data = ssock.recv(4096)
                    if not data:
                        continue
                    
                    if data.startswith(b"GET /"):
                        body = b'{"status":"secure_online"}'
                        resp = (
                            b"HTTP/1.1 200 OK\r\n"
                            b"Content-Type: application/json\r\n"
                            b"Content-Length: " + str(len(body)).encode() + b"\r\n"
                            b"Connection: close\r\n\r\n" + body
                        )
                        ssock.sendall(resp)
                    elif data.startswith(b"POST /"):
                        body = b'{"result":"ok_posted"}'
                        resp = (
                            b"HTTP/1.1 200 OK\r\n"
                            b"Content-Type: application/json\r\n"
                            b"Content-Length: " + str(len(body)).encode() + b"\r\n"
                            b"Connection: close\r\n\r\n" + body
                        )
                        ssock.sendall(resp)
                    else:
                        # Raw echo protocol
                        ssock.sendall(b"ECHO:" + data)
            except Exception:
                pass

    def stop(self):
        self.running = False
        if self.bind_sock:
            try:
                self.bind_sock.close()
            except Exception:
                pass
        if self.server_thread:
            self.server_thread.join(timeout=2.0)

def generate_certs():
    CERTS_DIR.mkdir(parents=True, exist_ok=True)
    cert_path = CERTS_DIR / "cert.pem"
    key_path = CERTS_DIR / "key.pem"
    if not cert_path.exists() or not key_path.exists():
        cmd = [
            "openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes",
            "-keyout", str(key_path), "-out", str(cert_path),
            "-days", "1", "-subj", "/CN=127.0.0.1"
        ]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0:
            raise RuntimeError(f"openssl cert generation failed: {res.stderr}")
    return cert_path, key_path

def run_test(test):
    print(f"[RUN] {test['name']} ({test['file'].name})...", end=" ", flush=True)
    t0 = time.time()
    out_bin = BIN_DIR / f"{test['name']}.bin"
    if out_bin.exists():
        try:
            out_bin.unlink()
        except Exception:
            pass

    try:
        # 1. Compile to distinct output binary
        build_proc = subprocess.run(
            [str(COMPILER), str(test["file"]), "-o", str(out_bin)],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            timeout=30,
        )
        if build_proc.returncode != 0:
            elapsed = time.time() - t0
            print(f"BUILD FAILED [{elapsed:.2f}s]")
            print("STDOUT:\n", build_proc.stdout)
            print("STDERR:\n", build_proc.stderr)
            return False

        # 2. Execute compiled binary
        run_proc = subprocess.run(
            [str(out_bin)],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            timeout=30,
        )
        elapsed = time.time() - t0
        if run_proc.returncode != 0:
            print(f"FAILED (exit code {run_proc.returncode}) [{elapsed:.2f}s]")
            print("STDOUT:\n", run_proc.stdout)
            print("STDERR:\n", run_proc.stderr)
            return False
            
        if test["expect_stdout"] not in run_proc.stdout:
            print(f"FAILED (missing expected output: {test['expect_stdout']}) [{elapsed:.2f}s]")
            print("STDOUT:\n", run_proc.stdout)
            return False
            
        print(f"PASSED [{elapsed:.2f}s]")
        return True
    except subprocess.TimeoutExpired:
        print("FAILED (Timeout > 30s)")
        return False
    except Exception as e:
        print(f"ERROR: {e}")
        return False
    finally:
        if out_bin.exists():
            try:
                out_bin.unlink()
            except Exception:
                pass

def main():
    if not COMPILER.exists():
        print(f"Error: Compiler binary not found at {COMPILER}")
        sys.exit(1)
        
    BIN_DIR.mkdir(parents=True, exist_ok=True)
    cert_path, key_path = generate_certs()

    print("=" * 70)
    print("  NTH ENCRYPTED TLS LOOPBACK HANDSHAKE & NETWORKING TEST SUITE (M5)")
    print("=" * 70)

    server = TLSServerThread(PORT, cert_path, key_path)
    server.start()
    time.sleep(0.2)

    passed = 0
    total = len(TESTS)

    try:
        for t in TESTS:
            if run_test(t):
                passed += 1
    finally:
        server.stop()
        # Clean up temporary certs and bins
        try:
            cert_path.unlink()
            key_path.unlink()
            CERTS_DIR.rmdir()
        except Exception:
            pass
        try:
            BIN_DIR.rmdir()
        except Exception:
            pass

    print("-" * 70)
    print(f"Results: {passed}/{total} tests passed ({passed/total*100:.1f}%)")
    print("=" * 70)

    if passed == total:
        print("[ALL PASS] Encrypted TLS test matrix 100% verified.")
        sys.exit(0)
    else:
        print("[FAIL] Some TLS tests failed.")
        sys.exit(1)

if __name__ == "__main__":
    main()
