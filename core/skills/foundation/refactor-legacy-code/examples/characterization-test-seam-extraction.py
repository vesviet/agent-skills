"""Worked example: extracting a pure pricing seam covered by a characterization test."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Callable


@dataclass(frozen=True)
class DiscountInput:
    subtotal_minor: int
    is_vip: bool


def legacy_compute_discount(item: DiscountInput, *, now_fn: Callable[[], datetime] | None = None) -> int:
    """Extracted pure core with injectable clock seam preserving exact legacy truncation rules."""
    clock = now_fn or (lambda: datetime.now(timezone.utc))
    now = clock()
    rate = 15 if (item.is_vip and now.weekday() == 4) else (10 if item.is_vip else 0)
    return (item.subtotal_minor * rate) // 100


def test_characterization_friday_vip_discount_preserved() -> None:
    friday = lambda: datetime(2026, 11, 27, 12, 0, tzinfo=timezone.utc)  # Friday
    monday = lambda: datetime(2026, 11, 23, 12, 0, tzinfo=timezone.utc)  # Monday
    assert legacy_compute_discount(DiscountInput(1999, True), now_fn=friday) == 299
    assert legacy_compute_discount(DiscountInput(1999, True), now_fn=monday) == 199
    assert legacy_compute_discount(DiscountInput(1999, False), now_fn=friday) == 0


if __name__ == "__main__":
    test_characterization_friday_vip_discount_preserved()
    print("Characterization test passed.")
