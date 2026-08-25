import asyncio
from dataclasses import dataclass
from datetime import datetime, timedelta

from auto_doser.application.clock.datetime_clock import DateTimeClock
from auto_doser.application.dosing import DoseRequest
from auto_doser.application.execution_coordinator import ExecutionCoordinator
from auto_doser.domain.schedule import DoseSchedule
from auto_doser.repositories.schedule.schedule import ScheduleRepository


@dataclass(frozen=True)
class ScheduledDose:
    schedule_id: int
    pump_id: int
    volume_ml: float
    run_at: datetime




class Scheduler:
    

    def __init__(self, scheduleRepository: ScheduleRepository, executionCoordinator: ExecutionCoordinator, clock: DateTimeClock):
        self._schedule_repository = scheduleRepository
        self._execution_coordinator = executionCoordinator
        self._clock = clock

    @staticmethod
    def calculate_next_dose(schedule: DoseSchedule, now: datetime) -> ScheduledDose:
        if schedule.id is None:
            raise ValueError("Scheduled dose requires a persisted schedule with an ID.")

        dose_volume = schedule.daily_volume_ml / schedule.doses_per_day

        interval = timedelta(days=1) / schedule.doses_per_day

        first_dose_today = datetime.combine(
            now.date(),
        schedule.start_time,
            tzinfo=now.tzinfo,
        )

        next_run = first_dose_today

        while next_run < now:
            next_run += interval

        return ScheduledDose(
            schedule_id=schedule.id,
            pump_id=schedule.pump_id,
            volume_ml=dose_volume,
            run_at=next_run,
        )

    async def run(self) -> None:
        while True:
            active_schedules = self._schedule_repository.get_active()

            print(
                f"Scheduler found {len(active_schedules)} active schedules",
                flush=True,
            )

            if not active_schedules:
                await asyncio.sleep(30)
                continue

            now = self._clock.now()

            print(f"Scheduler time: {now}", flush=True)

            scheduled_doses = [
                self.calculate_next_dose(schedule, now)
                for schedule in active_schedules
            ]

            schedules_by_id = {
                schedule.id: schedule
                for schedule in active_schedules
                if schedule.id is not None
            }

            for dose in scheduled_doses:
                print(
                    f"Scheduled: schedule={dose.schedule_id}, "
                    f"pump={dose.pump_id}, "
                    f"volume={dose.volume_ml}, "
                    f"run_at={dose.run_at}",
                    flush=True,
                )

            while scheduled_doses:
                next_dose = min(
                    scheduled_doses,
                    key=lambda dose: dose.run_at,
                )

                delay = (
                    next_dose.run_at - self._clock.now()
                ).total_seconds()

                print(
                    f"Next dose: {next_dose.run_at}, "
                    f"delay={delay:.1f}s",
                    flush=True,
                )

                if delay > 0:
                    await asyncio.sleep(delay)

                print(
                    f"DISPATCHING pump {next_dose.pump_id}, "
                    f"{next_dose.volume_ml} ml",
                    flush=True,
                )

                await self._execution_coordinator.submit_dose(
                    DoseRequest(
                        pump_id=next_dose.pump_id,
                        volume_ml=next_dose.volume_ml,
                    )
                )

                schedule = schedules_by_id[
                    next_dose.schedule_id
                ]

                scheduled_doses.remove(next_dose)

                following_dose = self.calculate_following_dose(
                    schedule,
                    next_dose,
                )

                scheduled_doses.append(following_dose)
            

            
    @staticmethod
    def calculate_following_dose(
        schedule: DoseSchedule,
        current_dose: ScheduledDose,
    ) -> ScheduledDose:
        if schedule.id is None:
            raise ValueError("Schedule must have an ID.")

        interval = timedelta(days=1) / schedule.doses_per_day

        return ScheduledDose(
                    schedule_id=schedule.id,
                    pump_id=schedule.pump_id,
                    volume_ml=schedule.daily_volume_ml / schedule.doses_per_day,
                    run_at=current_dose.run_at+interval,
                )
            

            

        
        