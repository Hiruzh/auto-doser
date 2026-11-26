import asyncio
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from auto_doser.api.auth import require_auth
from auto_doser.api.errors import register_exception_handlers
from auto_doser.api.routes.calibration import router as calibration_router
from auto_doser.api.routes.pumps import router as pumps_router
from auto_doser.api.routes.system import router as system_router
from auto_doser.application.calibration import CalibrationService
from auto_doser.application.clock.monotonic_clock import MonotonicClock
from auto_doser.application.clock.system_clock import SystemClock
from auto_doser.application.dosing import DoseExecutor
from auto_doser.application.execution_coordinator import ExecutionCoordinator
from auto_doser.application.pump_service import PumpService
from auto_doser.application.safety import SafetyValidator
from auto_doser.application.schedule_service import ScheduleService
from auto_doser.application.scheduler import Scheduler
from auto_doser.application.sleeper.async_sleeper import AsyncSleeper
from auto_doser.domain.safety import SafetyLimits
from auto_doser.hardware.base import PumpHardware
from auto_doser.hardware.simulated_pump import SimulatedPumpHardware
from auto_doser.repositories.pump.sqlite_pump import SQLitePumpRepository
from auto_doser.repositories.schedule.sqlite_schedule import (
    SQLiteScheduleRepository,
)

DB_PATH = "auto_doser.db"
FRONTEND_DIST = Path(__file__).resolve().parents[3] / "frontend" / "dist"

def create_hardware() -> PumpHardware:
    hardware_mode = os.getenv(
        "AUTO_DOSER_HARDWARE",
        "simulated",
    )

    if hardware_mode == "lgpio":
        from auto_doser.hardware.lgpio_pump import LgpioPumpHardware

        return LgpioPumpHardware()

    if hardware_mode == "simulated":
        return SimulatedPumpHardware()

    raise ValueError(
        f"Unknown hardware mode: {hardware_mode}"
    )

@asynccontextmanager
async def lifespan(app: FastAPI):
    pump_repository = SQLitePumpRepository(DB_PATH)
    schedule_repository = SQLiteScheduleRepository(DB_PATH)

    hardware = create_hardware()

    # Fail-safe startup.
    hardware.all_off(
        pump_repository.get_all()
    )

    sleeper = AsyncSleeper()
    monotonic_clock = MonotonicClock()
    system_clock = SystemClock()

    safety_limits = SafetyLimits()
    safety_validator = SafetyValidator(
        safety_limits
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
        schedule_repository=schedule_repository,
        pump_repository=pump_repository,
        safety_validator=safety_validator,
    )

    scheduler = Scheduler(
        scheduleRepository=schedule_repository,
        executionCoordinator=coordinator,
        clock=system_clock,
    )

    pump_service = PumpService(
        pump_repository=pump_repository
    )

    coordinator_worker = asyncio.create_task(
        coordinator.run()
    )

    scheduler_worker = asyncio.create_task(
        scheduler.run()
    )

    # Store long-lived application dependencies on the FastAPI app.
    app.state.pump_repository = pump_repository
    app.state.schedule_repository = schedule_repository
    app.state.schedule_service = schedule_service
    app.state.coordinator = coordinator
    app.state.scheduler = scheduler
    app.state.hardware = hardware
    app.state.pump_service = pump_service
    app.state.calibration_service = calibration_service
    try:
        yield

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


app = FastAPI(
    title="Auto Doser API",
    lifespan=lifespan,
)
app.middleware("http")(require_auth)
register_exception_handlers(app)

app.include_router(system_router)
app.include_router(pumps_router)
app.include_router(calibration_router)

if FRONTEND_DIST.is_dir():
    app.mount(
        "/",
        StaticFiles(directory=FRONTEND_DIST, html=True),
        name="frontend",
    )
