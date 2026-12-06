#!/usr/bin/env python3
"""Tier 2 Routing Validation - Entry point for CI.

Delegates to validate-routing-collisions.py for BM25 + DenseSim collision
detection and trigger routing evaluation.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path


def main() -> int:
    script = Path(__file__).resolve().parent / "validate-routing-collisions.py"
    result = subprocess.run([sys.executable, str(script)], check=False)
    return result.returncode


if __name__ == "__main__":
    sys.exit(main())