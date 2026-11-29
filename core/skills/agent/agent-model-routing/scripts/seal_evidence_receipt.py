#!/usr/bin/env python3
"""Deterministic Model-Provenance Receipt & Local HMAC Evidence Sealer.

Pure-stdlib utility verifying:
1) Execution receipts prove actual_model == requested_model, no context window inflation / MAX mode.
2) Local HMAC-SHA256 seals detect any post-measurement tampering on verification artifacts.
"""

from __future__ import annotations

import argparse
import hashlib
import hmac
import json
from pathlib import Path
import secrets
import sys
from typing import Any


def verify_model_receipt(receipt: dict[str, Any]) -> dict[str, Any]:
    """Verify executed model and context window match what was requested (exit 3 semantics on mismatch)."""
    errors: list[str] = []
    req_model = str(receipt.get("requested_model", "")).strip()
    act_model = str(receipt.get("actual_model", "")).strip()
    max_win = int(receipt.get("max_context_window", 300_000))
    act_win = int(receipt.get("actual_context_window", 0))

    if not req_model or not act_model:
        errors.append("missing requested_model or actual_model")
    elif req_model != act_model:
        errors.append(f"model mismatch: requested '{req_model}' != actual '{act_model}'")

    if act_win <= 0:
        errors.append("actual_context_window must be positive")
    elif act_win > max_win:
        errors.append(f"context window exceeded: {act_win} > {max_win}")

    if receipt.get("unrequested_max_mode", False):
        errors.append("unrequested MAX mode active")

    return {"passed": len(errors) == 0, "errors": errors}


def sign_payload(payload_bytes: bytes, key_hex: str) -> str:
    """Compute HMAC-SHA256 hex digest over payload bytes."""
    return hmac.new(bytes.fromhex(key_hex), payload_bytes, hashlib.sha256).hexdigest()


def verify_seal(payload_bytes: bytes, seal_hex: str, key_hex: str) -> bool:
    """Constant-time verification of HMAC-SHA256 evidence seal."""
    expected = sign_payload(payload_bytes, key_hex)
    return hmac.compare_digest(expected, seal_hex.strip().lower())


def run_self_test() -> int:
    ok_rcpt = verify_model_receipt({
        "requested_model": "claude-opus-4-6",
        "actual_model": "claude-opus-4-6",
        "max_context_window": 300_000,
        "actual_context_window": 200_000,
        "unrequested_max_mode": False,
    })
    assert ok_rcpt["passed"] is True, ok_rcpt

    downgraded = verify_model_receipt({
        "requested_model": "muse-wonder-1.0",
        "actual_model": "composer-2.5-fast",
        "max_context_window": 300_000,
        "actual_context_window": 200_000,
    })
    assert downgraded["passed"] is False and "model mismatch" in downgraded["errors"][0], downgraded

    key = secrets.token_hex(32)
    raw_report = json.dumps({"passed": 1009, "failed": 0}, sort_keys=True).encode("utf-8")
    seal = sign_payload(raw_report, key)
    assert verify_seal(raw_report, seal, key) is True
    tampered = json.dumps({"passed": 1010, "failed": 0}, sort_keys=True).encode("utf-8")
    assert verify_seal(tampered, seal, key) is False

    print("seal_evidence_receipt.py --self-test PASSED (model provenance check + HMAC-SHA256 tamper detection)")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify model-provenance receipts and HMAC evidence seals.")
    parser.add_argument("--self-test", action="store_true", help="Run built-in self-verification suite.")
    sub = parser.add_subparsers(dest="cmd")

    rec_p = sub.add_parser("verify-receipt")
    rec_p.add_argument("receipt_json", type=Path)

    seal_p = sub.add_parser("verify-seal")
    seal_p.add_argument("artifact", type=Path)
    seal_p.add_argument("--seal-hex", required=True)
    seal_p.add_argument("--key-hex", required=True)

    args = parser.parse_args()
    if args.self_test:
        return run_self_test()
    if args.cmd == "verify-receipt":
        res = verify_model_receipt(json.loads(args.receipt_json.read_text(encoding="utf-8")))
        print(json.dumps(res, indent=2))
        return 0 if res["passed"] else 3
    if args.cmd == "verify-seal":
        ok = verify_seal(args.artifact.read_bytes(), args.seal_hex, args.key_hex)
        print(json.dumps({"seal_valid": ok}, indent=2))
        return 0 if ok else 1
    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
