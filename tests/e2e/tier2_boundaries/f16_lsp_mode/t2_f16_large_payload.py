#!/usr/bin/env python3
# TEST: t2_f16_large_payload
# FEATURE: 16 - LSP Mode
# TIER: 2
# MILESTONE: M3
# EXPECT_EXIT: 0

import os
import sys
import json
import subprocess


def run_lsp_session(requests):
    compiler = os.environ.get("NTH_COMPILER", "./nth")
    proc = subprocess.Popen(
        [compiler, "lsp"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )
    responses = []
    try:
        for req in requests:
            payload = json.dumps(req)
            msg = f"Content-Length: {len(payload)}\r\n\r\n{payload}"
            proc.stdin.write(msg)
            proc.stdin.flush()
            if "id" in req:
                cl = 0
                while True:
                    line = proc.stdout.readline()
                    if not line:
                        break
                    if line.startswith("Content-Length:"):
                        cl = int(line.split(":")[1].strip())
                    if line in ("\r\n", "\n"):
                        break
                if cl > 0:
                    body = proc.stdout.read(cl)
                    responses.append(json.loads(body))
        proc.stdin.close()
        proc.wait(timeout=3)
    finally:
        if proc.poll() is None:
            proc.kill()
    return responses, proc.returncode


large_text = "fn foo(): int: give 42\n" * 500
reqs = [
    {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
    {"jsonrpc": "2.0", "method": "textDocument/didOpen", "params": {"textDocument": {"uri": "file:///large.nth", "text": large_text}}},
    {"jsonrpc": "2.0", "id": 2, "method": "textDocument/completion", "params": {"textDocument": {"uri": "file:///large.nth"}, "position": {"line": 10, "character": 0}}},
    {"jsonrpc": "2.0", "id": 3, "method": "shutdown", "params": {}},
    {"jsonrpc": "2.0", "method": "exit", "params": {}},
]
resps, code = run_lsp_session(reqs)
assert len(resps) >= 2, "Expected valid response on large payload"
print("[PASS] LSP large payload handling verified")
sys.exit(0)
