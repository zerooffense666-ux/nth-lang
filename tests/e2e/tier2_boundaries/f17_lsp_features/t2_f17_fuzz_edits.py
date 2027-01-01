#!/usr/bin/env python3
# TEST: t2_f17_fuzz_edits
# FEATURE: 17 - LSP Core Capabilities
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


reqs = [
    {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
    {"jsonrpc": "2.0", "method": "textDocument/didOpen", "params": {"textDocument": {"uri": "file:///fuzz.nth", "text": "fn main(): give 0"}}},
]
for i in range(10):
    reqs.append({"jsonrpc": "2.0", "method": "textDocument/didChange", "params": {"textDocument": {"uri": "file:///fuzz.nth"}, "contentChanges": [{"text": f"var x_{i} = {i * 7}\n"}]}})
reqs.append({"jsonrpc": "2.0", "id": 2, "method": "shutdown", "params": {}})
reqs.append({"jsonrpc": "2.0", "method": "exit", "params": {}})

resps, code = run_lsp_session(reqs)
assert code == 0, "Server survived rapid incremental edits"
print("[PASS] LSP fuzz edits boundary verified")
sys.exit(0)
