import asyncio

from auto_doser.application.calibration import CalibrationService
from auto_doser.application.clock.system_clock import SystemClock
from auto_doser.application.clock.monotonic_clock import MonotonicClock
from auto_doser.application.dosing import DoseExecutor
from auto_doser.application.execution_coordinator import ExecutionCoordinator
from auto_doser.application.scheduler import Scheduler
from auto_doser.application.sleeper.real_sleeper import RealSleeper
from auto_doser.hardware.lgpio_pump import LgpioPumpHardware
from auto_doser.repositories.pump.sqlite_pump import SQLitePumpRepository
from auto_doser.repositories.schedule.sqlite_schedule import SQLiteScheduleRepository
from auto_doser.terminal import Terminal


async def main() -> None:
    db_path = "auto_doser.db"

    pump_repository = SQLitePumpRepository(db_path)
    schedule_repository = SQLiteScheduleRepository(db_path)

    hardware = LgpioPumpHardware()
    sleeper = RealSleeper()
    monotonic_clock = MonotonicClock()
    datetime_clock = SystemClock()

    dosing_executor = DoseExecutor(
        pump_repository=pump_repository,
        hardware=hardware,
        sleeper=sleeper,
    )

    calibration_service = CalibrationService(
        pump_repository=pump_repository,
        hardware=hardware,
        clock=monotonic_clock,
    )

    coordinator = ExecutionCoordinator(
        dosing_executor=dosing_executor,
        calibration_service=calibration_service,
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
        schedule_repository=schedule_repository,
        coordinator=coordinator,
        scheduler=scheduler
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

        hardware.close()


if __name__ == "__main__":
    asyncio.run(main())