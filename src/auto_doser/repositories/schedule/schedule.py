from typing import Protocol

from auto_doser.domain.schedule import DoseSchedule


class ScheduleRepository(Protocol):
    def get_by_id(self, schedule_id: int) -> DoseSchedule:
        ...
    def get_by_pump_id(self, pump_id: int) -> DoseSchedule | None:
        ...

    def get_all(self) -> list[DoseSchedule]:
        ...

    def get_active(self) -> list[DoseSchedule]:
        ...

    def save(self, schedule: DoseSchedule) -> DoseSchedule:
        ...

    def update(self, schedule: DoseSchedule) -> DoseSchedule:
        ...

    def delete(self, schedule_id: int) -> None:
        ...