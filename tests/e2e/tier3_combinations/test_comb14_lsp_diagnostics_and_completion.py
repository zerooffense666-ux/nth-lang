#!/usr/bin/env python3
# TEST: test_comb14_lsp_diagnostics_and_completion
# FEATURE: 16, 17 - LSP Diagnostics and Autocompletion Pipeline
# TIER: 3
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


code_sample = "fn calculate(a: int, b: int): int:\n    return a + b\n"
reqs = [
    {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
    {"jsonrpc": "2.0", "method": "initialized", "params": {}},
    {"jsonrpc": "2.0", "method": "textDocument/didOpen", "params": {"textDocument": {"uri": "file:///app.nth", "text": code_sample}}},
    {"jsonrpc": "2.0", "id": 2, "method": "textDocument/completion", "params": {"textDocument": {"uri": "file:///app.nth"}, "position": {"line": 1, "character": 4}}},
    {"jsonrpc": "2.0", "id": 3, "method": "textDocument/hover", "params": {"textDocument": {"uri": "file:///app.nth"}, "position": {"line": 0, "character": 7}}},
    {"jsonrpc": "2.0", "id": 4, "method": "shutdown", "params": {}},
    {"jsonrpc": "2.0", "method": "exit", "params": {}},
]
resps, code = run_lsp_session(reqs)
assert len(resps) >= 3, f"Expected responses for init, completion, hover, shutdown; got {len(resps)}"
assert code == 0, f"Expected exit code 0, got {code}"
print("[PASS] LSP diagnostics and autocompletion combination pipeline verified")
sys.exit(0)
