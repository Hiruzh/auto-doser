import asyncio

from auto_doser.application.calibration import CalibrationService
from auto_doser.application.clock.monotonic_clock import MonotonicClock
from auto_doser.application.clock.system_clock import SystemClock
from auto_doser.application.dosing import DoseExecutor
from auto_doser.application.execution_coordinator import ExecutionCoordinator
from auto_doser.application.safety import SafetyValidator
from auto_doser.application.schedule_service import ScheduleService
from auto_doser.application.scheduler import Scheduler
from auto_doser.application.sleeper.real_sleeper import RealSleeper
from auto_doser.domain.safety import SafetyLimits
from auto_doser.hardware.lgpio_pump import LgpioPumpHardware
from auto_doser.repositories.pump.sqlite_pump import SQLitePumpRepository
from auto_doser.repositories.schedule.sqlite_schedule import (
    SQLiteScheduleRepository,
)
from auto_doser.terminal import Terminal


async def main() -> None:
    db_path = "auto_doser.db"

    pump_repository = SQLitePumpRepository(db_path)
    schedule_repository = SQLiteScheduleRepository(db_path)

    hardware = LgpioPumpHardware()
    sleeper = RealSleeper()
    monotonic_clock = MonotonicClock()
    datetime_clock = SystemClock()

    hardware.all_off(pump_repository.get_all())

    safety_limits = SafetyLimits(
        max_single_dose_ml=20.0,
        max_continuous_runtime_seconds=120.0,
        min_calibration_ml_per_second=0.01,
        max_calibration_ml_per_second=10.0,
        max_daily_volume_ml=100.0,
    )

    safety_validator = SafetyValidator(
        limits=safety_limits,
    )

    dosing_executor = DoseExecutor(
        pump_repository=pump_repository,
        hardware=hardware,
        sleeper=sleeper,
        safety_validator=safety_validator,
    )

    calibration_service = CalibrationService(
        pump_repository=pump_repository,
        hardware=hardware,
        clock=monotonic_clock,
        safety_validator=safety_validator,
    )

    coordinator = ExecutionCoordinator(
        dosing_executor=dosing_executor,
        calibration_service=calibration_service,
    )

    schedule_service = ScheduleService(
        repository=schedule_repository,
        safety_validator=safety_validator,
    )

    scheduler = Scheduler(
        scheduleRepository=schedule_repository,
        executionCoordinator=coordinator,
        clock=datetime_clock,
    )

    coordinator_worker = asyncio.create_task(
        coordinator.run()
    )

    scheduler_worker = asyncio.create_task(
        scheduler.run()
    )

    terminal = Terminal(
        pump_repository=pump_repository,
        schedule_service=schedule_service,
        coordinator=coordinator,
        scheduler=scheduler,
    )

    try:
        await terminal.run()

    finally:
        scheduler_worker.cancel()
        coordinator_worker.cancel()

        try:
            await scheduler_worker
        except asyncio.CancelledError:
            pass

        try:
            await coordinator_worker
        except asyncio.CancelledError:
            pass

        try:
            hardware.all_off(
                pump_repository.get_all()
            )
        finally:
            hardware.close()


if __name__ == "__main__":
    asyncio.run(main())