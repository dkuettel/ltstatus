from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Callable, Self


def compact_ratio(v: float) -> str:
    """return a compact ratio with one digit"""
    i = round(10 * v)
    if 0 <= i <= 9:
        return f".{i}"
    if i == 10:
        return "1."
    return f"{v:.1f}"


@dataclass
class Intervals:
    seconds: float
    last: None | float

    @classmethod
    def from_seconds(cls, seconds: float) -> Self:
        return cls(seconds, None)

    def redo(self) -> bool:
        """check if it is time to redo (return True) and reset in that case"""
        now = time.perf_counter()
        if (self.last is None) or (now >= self.last + self.seconds):
            self.last = now
            return True
        return False


def limited(seconds: float) -> Callable[[Callable[[], str]], Callable[[], str]]:
    def decorator(fn: Callable[[], str]) -> Callable[[], str]:
        interval = Intervals.from_seconds(seconds)
        last: str | None = None

        def wrapped() -> str:
            nonlocal interval, last
            if interval.redo():
                last = fn()
            if last is None:
                last = fn()
            return last

        return wrapped

    return decorator
