from auto_doser.application.safety import SafetyValidator
from auto_doser.domain.schedule import DoseSchedule
from auto_doser.exceptions import PumpNotCalibratedError, ScheduleNotFoundError
from auto_doser.repositories.pump.pump import PumpRepository
from auto_doser.repositories.schedule.schedule import ScheduleRepository


class ScheduleService:
    def __init__(
        self,
        schedule_repository: ScheduleRepository,
        pump_repository: PumpRepository,
        safety_validator: SafetyValidator,
    ) -> None:
        self._schedule_repository = schedule_repository
        self._pump_repository = pump_repository
        self._safety_validator = safety_validator

    def create(self, schedule: DoseSchedule) -> DoseSchedule:
        self._safety_validator.validate_schedule(schedule)

        return self._schedule_repository.save(schedule)

    def update(self, schedule: DoseSchedule) -> DoseSchedule:
        self._safety_validator.validate_schedule(schedule)

        return self._schedule_repository.update(schedule)

    def delete(self, schedule_id: int) -> None:
        self._schedule_repository.delete(schedule_id)

    def get_by_id(self, schedule_id: int) -> DoseSchedule:
        return self._schedule_repository.get_by_id(schedule_id)

    def get_all(self) -> list[DoseSchedule]:
        return self._schedule_repository.get_all()

    def get_for_pump(self, pump_id: int) -> DoseSchedule | None:
        return self._schedule_repository.get_by_pump_id(pump_id)

    def delete_for_pump(self, pump_id: int) -> None:
        schedule = self._schedule_repository.get_by_pump_id(pump_id)

        if schedule is None:
            raise ScheduleNotFoundError(f"Could not find schedule for pump {pump_id}")

        if schedule.id is None:
            raise ValueError("Persisted schedule must have an ID.")

        self._schedule_repository.delete(schedule.id)


    def set_for_pump(self, schedule: DoseSchedule) -> DoseSchedule:
        pump = self._pump_repository.get_by_id(schedule.pump_id)
        if pump.calibration_ml_per_second is None:
            raise PumpNotCalibratedError(f"Pump {schedule.pump_id} must be calibrated before configuring a schedule.")
        self._safety_validator.validate_schedule(schedule)

        existing_schedule = self._schedule_repository.get_by_pump_id(
            schedule.pump_id
        )

        if existing_schedule is None:
            return self._schedule_repository.save(schedule)

        schedule.id = existing_schedule.id

        return self._schedule_repository.update(schedule)

