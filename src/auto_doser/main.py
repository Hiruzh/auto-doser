import asyncio

from auto_doser.application.calibration import CalibrationService
from auto_doser.application.dosing import DoseExecutor
from auto_doser.application.execution_coordinator import ExecutionCoordinator
from auto_doser.application.clock.monotonic_clock import MonotonicClock
from auto_doser.application.sleeper.real_sleeper import RealSleeper
from auto_doser.hardware.lgpio_pump import LgpioPumpHardware
from auto_doser.repositories.pump.sqlite_pump import SQLitePumpRepository
from auto_doser.terminal import Terminal


async def main() -> None:
    repository = SQLitePumpRepository("auto_doser.db")
    hardware = LgpioPumpHardware()
    sleeper = RealSleeper()
    clock = MonotonicClock()

    dosing_executor = DoseExecutor(
        pump_repository=repository,
        hardware=hardware,
        sleeper=sleeper,
    )

    calibration_service = CalibrationService(
        pump_repository=repository,
        hardware=hardware,
        clock=clock,
    )

    coordinator = ExecutionCoordinator(
        dosing_executor=dosing_executor,
        calibration_service=calibration_service,
    )

    worker = asyncio.create_task(coordinator.run())

    terminal = Terminal(
        pump_repository=repository,
        coordinator=coordinator,
    )

    try:
        await terminal.run()
    finally:
        worker.cancel()

        try:
            await worker
        except asyncio.CancelledError:
            pass


if __name__ == "__main__":
    asyncio.run(main())