"""Weekly heating schedule: pure domain logic, independent of Flask and hardware.

Each day has a target temperature and up to three heating windows. Times are
expressed in hours as floats with half-hour resolution (``6.5`` is 06:30), the
same representation used by the sliders in the web page.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime

SLOTS_PER_DAY = 3
WEEKDAYS = ("MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN")


@dataclass(frozen=True)
class TimeSlot:
    start: float
    end: float

    def __post_init__(self) -> None:
        if not 0 <= self.start <= self.end <= 24:
            raise ValueError(f"invalid time slot {self.start}-{self.end}")
        for value in (self.start, self.end):
            if (value * 2) % 1:
                raise ValueError(f"{value} is not a multiple of half an hour")

    def contains(self, hour: float) -> bool:
        return self.start <= hour < self.end


@dataclass(frozen=True)
class DaySchedule:
    """Heating plan for one ISO weekday (1 = Monday ... 7 = Sunday)."""

    weekday: int
    target_celsius: float
    slots: tuple[TimeSlot, ...]

    def __post_init__(self) -> None:
        if not 1 <= self.weekday <= 7:
            raise ValueError(f"weekday must be 1-7, got {self.weekday}")
        if len(self.slots) != SLOTS_PER_DAY:
            raise ValueError(f"expected {SLOTS_PER_DAY} slots, got {len(self.slots)}")
        bounds = [b for slot in self.slots for b in (slot.start, slot.end)]
        if bounds != sorted(bounds):
            raise ValueError("time slots must be in order and must not overlap")

    @property
    def label(self) -> str:
        return WEEKDAYS[self.weekday - 1]

    def is_heating_time(self, hour: float) -> bool:
        return any(slot.contains(hour) for slot in self.slots)

    @classmethod
    def from_bounds(cls, weekday: int, target_celsius: float, bounds: Sequence[float]):
        """Build a day from a flat list ``[start1, end1, start2, end2, ...]``."""
        if len(bounds) != SLOTS_PER_DAY * 2:
            raise ValueError(f"expected {SLOTS_PER_DAY * 2} time values, got {len(bounds)}")
        slots = tuple(TimeSlot(bounds[i], bounds[i + 1]) for i in range(0, len(bounds), 2))
        return cls(weekday, target_celsius, slots)


def hour_of_day(moment: datetime) -> float:
    """Fractional hour of ``moment``, e.g. 07:45 -> 7.75."""
    return moment.hour + moment.minute / 60


def should_heat(
    temperature_celsius: float,
    day: DaySchedule,
    now: datetime,
    currently_heating: bool = False,
    hysteresis: float = 0.0,
) -> bool:
    """Decide whether the boiler must be on.

    Heating is allowed only inside a time slot. Once on, it stays on until the
    target is exceeded by ``hysteresis`` degrees; once off, it turns on again
    below the target. This avoids rapid relay switching around the target.
    """
    if not day.is_heating_time(hour_of_day(now)):
        return False
    threshold = day.target_celsius + (hysteresis if currently_heating else 0.0)
    return temperature_celsius < threshold
