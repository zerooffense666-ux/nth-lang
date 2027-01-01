#!/usr/bin/env python3
# TEST: t1_f16_malformed_header
# FEATURE: 16 - LSP Mode
# TIER: 1
# MILESTONE: M3
# EXPECT_EXIT: 0

import os
import sys
import json
import subprocess

compiler = os.environ.get("NTH_COMPILER", "./nth")
proc = subprocess.Popen(
    [compiler, "lsp"],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
    text=True
)

bad_header = "Bad-Header: true\r\n\r\n"
valid_req = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
valid_msg = f"Content-Length: {len(valid_req)}\r\n\r\n{valid_req}"

try:
    proc.stdin.write(bad_header + valid_msg)
    proc.stdin.flush()
    cl = 0
    while True:
        line = proc.stdout.readline()
        if not line:
            break
        if line.startswith("Content-Length:"):
            cl = int(line.split(":")[1].strip())
        if line in ("\r\n", "\n"):
            break
    assert cl > 0, "LSP server should recover from malformed header"
    body = proc.stdout.read(cl)
    resp = json.loads(body)
    assert resp.get("id") == 1, "Expected valid response ID 1"
    print("[PASS] LSP malformed header tolerance verified")
    sys.exit(0)
finally:
    proc.kill()
