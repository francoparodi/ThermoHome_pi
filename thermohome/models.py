"""Persistence of settings and schedule, with conversion to the domain objects."""

from __future__ import annotations

from sqlalchemy import Enum, select
from sqlalchemy.orm import Mapped, mapped_column

from thermohome.extensions import db
from thermohome.schedule import DaySchedule
from thermohome.units import TemperatureUnit

DEFAULT_TARGET_CELSIUS = 19.5
DEFAULT_BOUNDS = (6.0, 8.5, 11.0, 14.0, 17.0, 22.5)


class Settings(db.Model):
    """Single-row table holding the user preferences."""

    __tablename__ = "settings"

    id: Mapped[int] = mapped_column(primary_key=True)
    temperature_unit: Mapped[TemperatureUnit] = mapped_column(
        Enum(TemperatureUnit, native_enum=False), default=TemperatureUnit.CELSIUS
    )
    read_interval_seconds: Mapped[int] = mapped_column(default=10)
    # Minimum temperature change (Celsius) that triggers a push to the clients.
    min_delta_celsius: Mapped[float] = mapped_column(default=0.5)
    # Calibration offsets added to every raw reading.
    temperature_offset: Mapped[float] = mapped_column(default=0.0)
    humidity_offset: Mapped[float] = mapped_column(default=0.0)
    # Extra degrees above target before switching off (see schedule.should_heat).
    hysteresis_celsius: Mapped[float] = mapped_column(default=0.3)

    @classmethod
    def get(cls) -> Settings:
        """Return the settings row, creating it with defaults on first use."""
        settings = db.session.get(cls, 1)
        if settings is None:
            settings = cls(id=1)
            db.session.add(settings)
            db.session.commit()
        return settings


class ScheduleDay(db.Model):
    __tablename__ = "schedule"

    weekday: Mapped[int] = mapped_column(primary_key=True)  # ISO: 1 = Monday
    target_celsius: Mapped[float] = mapped_column(default=DEFAULT_TARGET_CELSIUS)
    slot1_start: Mapped[float]
    slot1_end: Mapped[float]
    slot2_start: Mapped[float]
    slot2_end: Mapped[float]
    slot3_start: Mapped[float]
    slot3_end: Mapped[float]

    @property
    def bounds(self) -> tuple[float, ...]:
        return (
            self.slot1_start,
            self.slot1_end,
            self.slot2_start,
            self.slot2_end,
            self.slot3_start,
            self.slot3_end,
        )

    def to_domain(self) -> DaySchedule:
        return DaySchedule.from_bounds(self.weekday, self.target_celsius, self.bounds)

    def update_from(self, day: DaySchedule) -> None:
        self.target_celsius = day.target_celsius
        (
            self.slot1_start,
            self.slot1_end,
            self.slot2_start,
            self.slot2_end,
            self.slot3_start,
            self.slot3_end,
        ) = (bound for slot in day.slots for bound in (slot.start, slot.end))


def load_week() -> list[DaySchedule]:
    """Return the seven days of the schedule, creating defaults for missing days."""
    rows = {row.weekday: row for row in db.session.scalars(select(ScheduleDay))}
    created = False
    for weekday in range(1, 8):
        if weekday not in rows:
            default = DaySchedule.from_bounds(weekday, DEFAULT_TARGET_CELSIUS, DEFAULT_BOUNDS)
            rows[weekday] = ScheduleDay(weekday=weekday)
            rows[weekday].update_from(default)
            db.session.add(rows[weekday])
            created = True
    if created:
        db.session.commit()
    return [rows[weekday].to_domain() for weekday in range(1, 8)]


def save_week(days: list[DaySchedule]) -> None:
    for day in days:
        row = db.session.get(ScheduleDay, day.weekday) or ScheduleDay(weekday=day.weekday)
        row.update_from(day)
        db.session.add(row)
    db.session.commit()
