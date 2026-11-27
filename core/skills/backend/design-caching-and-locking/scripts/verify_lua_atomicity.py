#!/usr/bin/env python3
"""Static verifier for Redis Lua atomicity, determinism, TTL discipline, and fencing tokens."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

FORBIDDEN_COMMANDS = (
    ("KEYS", re.compile(r'redis\.call\(\s*["\']KEYS["\']', re.I)),
    ("TIME", re.compile(r'redis\.call\(\s*["\']TIME["\']', re.I)),
    ("RANDOMKEY", re.compile(r'redis\.call\(\s*["\']RANDOMKEY["\']', re.I)),
    ("math.random", re.compile(r'\bmath\.random\b')),
)

TTL_PATTERN = re.compile(r'(["\']EX["\']|["\']PX["\']|["\']EXPIRE["\']|["\']PEXPIRE["\']|SETEX)', re.I)
FENCE_PATTERN = re.compile(r'redis\.call\(\s*["\']INCR["\']', re.I)


def verify_lua_source(source: str, *, require_fence: bool = True) -> list[str]:
    """Return list of safety/atomicity violations for a Redis Lua script."""
    errors: list[str] = []
    for label, pat in FORBIDDEN_COMMANDS:
        if pat.search(source):
            errors.append(f"Non-deterministic or blocking Redis call forbidden in Lua: {label}")
    if "SET" in source and not TTL_PATTERN.search(source):
        errors.append("Lua script mutates keys via SET without explicit TTL (EX/PX/EXPIRE)")
    if require_fence and not FENCE_PATTERN.search(source):
        errors.append("Distributed reservation/lock Lua script must generate a monotonic INCR fencing token")
    return errors


def run_self_test() -> int:
    example_path = Path(__file__).resolve().parent.parent / "examples" / "redis-lua-atomic-reservation-fencing.lua"
    good = example_path.read_text(encoding="utf-8")
    assert verify_lua_source(good) == [], f"Example Lua script failed: {verify_lua_source(good)}"

    bad_time = 'redis.call("SET", KEYS[1], ARGV[1])\nredis.call("TIME")'
    errs = verify_lua_source(bad_time)
    assert len(errs) == 3, f"Expected 3 errors (TIME + missing TTL + missing INCR), got {errs}"
    print("verify_lua_atomicity self-test PASSED")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify Redis Lua script atomicity & TTL invariants.")
    parser.add_argument("path", nargs="?", help="Path to .lua script")
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--no-fence", action="store_true")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()
    if not args.path:
        parser.error("Provide a .lua path or --self-test")
    errs = verify_lua_source(Path(args.path).read_text(encoding="utf-8"), require_fence=not args.no_fence)
    if errs:
        for e in errs:
            print(f"ERROR: {e}", file=sys.stderr)
        return 1
    print(f"OK: {args.path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
