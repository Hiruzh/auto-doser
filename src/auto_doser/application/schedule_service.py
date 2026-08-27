from auto_doser.application.safety import SafetyValidator
from auto_doser.domain.schedule import DoseSchedule
from auto_doser.repositories.schedule.schedule import ScheduleRepository


class ScheduleService:
    def __init__(
        self,
        repository: ScheduleRepository,
        safety_validator: SafetyValidator,
    ) -> None:
        self._repository = repository
        self._safety_validator = safety_validator

    def create(self, schedule: DoseSchedule) -> DoseSchedule:
        self._safety_validator.validate_schedule(schedule)

        return self._repository.save(schedule)

    def update(self, schedule: DoseSchedule) -> DoseSchedule:
        self._safety_validator.validate_schedule(schedule)

        return self._repository.update(schedule)

    def delete(self, schedule_id: int) -> None:
        self._repository.delete(schedule_id)

    def get_by_id(self, schedule_id: int) -> DoseSchedule:
        return self._repository.get_by_id(schedule_id)

    def get_all(self) -> list[DoseSchedule]:
        return self._repository.get_all()