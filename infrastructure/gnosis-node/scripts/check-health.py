#!/usr/bin/env python3
"""Read-only local health probes for the Erigon + Teku staging stack."""
from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request


def request(url: str, *, payload: dict | None = None) -> tuple[int, bytes]:
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    headers = {"Content-Type": "application/json"} if data is not None else {}
    req = urllib.request.Request(url, data=data, headers=headers, method="GET" if data is None else "POST")
    try:
        with urllib.request.urlopen(req, timeout=5) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read()


def main() -> int:
    failures = 0

    try:
        status, body = request(
            "http://127.0.0.1:8545",
            payload={"jsonrpc": "2.0", "id": 1, "method": "eth_chainId", "params": []},
        )
        result = json.loads(body.decode("utf-8"))
        if status != 200 or result.get("result", "").lower() != "0x64":
            raise ValueError(f"unexpected HTTP/status or chainId: HTTP {status}, response={result}")
        print("Erigon JSON-RPC: PASS (chainId 100)")
    except Exception as exc:  # report a concise local diagnostic
        failures += 1
        print(f"Erigon JSON-RPC: FAIL ({exc})", file=sys.stderr)

    try:
        status, _ = request("http://127.0.0.1:5051/teku/v1/admin/liveness")
        if status != 200:
            raise ValueError(f"expected HTTP 200, received {status}")
        print("Teku liveness: PASS")
    except Exception as exc:
        failures += 1
        print(f"Teku liveness: FAIL ({exc})", file=sys.stderr)

    try:
        status, body = request("http://127.0.0.1:5051/eth/v1/node/syncing")
        if status != 200:
            raise ValueError(f"expected HTTP 200, received {status}")
        syncing = json.loads(body.decode("utf-8")).get("data", {}).get("is_syncing")
        print(f"Teku Beacon API: PASS (is_syncing={syncing!r}; liveness is not sync completion)")
    except Exception as exc:
        failures += 1
        print(f"Teku Beacon API: FAIL ({exc})", file=sys.stderr)

    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
