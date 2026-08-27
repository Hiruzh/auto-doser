from auto_doser.domain.schedule import DoseSchedule
from auto_doser.exceptions import ScheduleNotFoundError


class FakeScheduleRepository:
    def __init__(
        self,
        schedules: list[DoseSchedule] | None = None,
    ) -> None:
        self._schedules = schedules or []
        self._next_id = 1

    def get_by_id(
        self,
        schedule_id: int,
    ) -> DoseSchedule:
        for schedule in self._schedules:
            if schedule.id == schedule_id:
                return DoseSchedule(
                    id=schedule.id,
                    pump_id=schedule.pump_id,
                    daily_volume_ml=schedule.daily_volume_ml,
                    doses_per_day=schedule.doses_per_day,
                    start_time=schedule.start_time,
                    is_active=schedule.is_active,
                )

        raise ScheduleNotFoundError(
            f"Could not find schedule with id {schedule_id}"
        )

    def get_by_pump_id(
        self,
        pump_id: int,
    ) -> DoseSchedule | None:
        for schedule in self._schedules:
            if schedule.pump_id == pump_id:
                return DoseSchedule(
                    id=schedule.id,
                    pump_id=schedule.pump_id,
                    daily_volume_ml=schedule.daily_volume_ml,
                    doses_per_day=schedule.doses_per_day,
                    start_time=schedule.start_time,
                    is_active=schedule.is_active,
                )

        return None

    def get_all(self) -> list[DoseSchedule]:
        return [
            DoseSchedule(
                id=schedule.id,
                pump_id=schedule.pump_id,
                daily_volume_ml=schedule.daily_volume_ml,
                doses_per_day=schedule.doses_per_day,
                start_time=schedule.start_time,
                is_active=schedule.is_active,
            )
            for schedule in self._schedules
        ]

    def get_active(self) -> list[DoseSchedule]:
        return [
            schedule
            for schedule in self._schedules
            if schedule.is_active
        ]

    def save(
        self,
        schedule: DoseSchedule,
    ) -> DoseSchedule:
        saved_schedule = DoseSchedule(
            id=self._next_id,
            pump_id=schedule.pump_id,
            daily_volume_ml=schedule.daily_volume_ml,
            doses_per_day=schedule.doses_per_day,
            start_time=schedule.start_time,
            is_active=schedule.is_active,
        )

        self._next_id += 1
        self._schedules.append(saved_schedule)

        return DoseSchedule(
            id=saved_schedule.id,
            pump_id=saved_schedule.pump_id,
            daily_volume_ml=saved_schedule.daily_volume_ml,
            doses_per_day=saved_schedule.doses_per_day,
            start_time=saved_schedule.start_time,
            is_active=saved_schedule.is_active,
        )

    def update(
        self,
        schedule: DoseSchedule,
    ) -> DoseSchedule:
        if schedule.id is None:
            raise ValueError(
                "Schedule must have an ID."
            )

        for index, existing in enumerate(
            self._schedules
        ):
            if existing.id == schedule.id:
                updated_schedule = DoseSchedule(
                    id=schedule.id,
                    pump_id=schedule.pump_id,
                    daily_volume_ml=schedule.daily_volume_ml,
                    doses_per_day=schedule.doses_per_day,
                    start_time=schedule.start_time,
                    is_active=schedule.is_active,
                )

                self._schedules[index] = updated_schedule

                return updated_schedule

        raise ScheduleNotFoundError(
            f"Could not find schedule with id {schedule.id}"
        )

    def delete(
        self,
        schedule_id: int,
    ) -> None:
        for index, schedule in enumerate(
            self._schedules
        ):
            if schedule.id == schedule_id:
                del self._schedules[index]
                return

        raise ScheduleNotFoundError(
            f"Could not find schedule with id {schedule_id}"
        )
