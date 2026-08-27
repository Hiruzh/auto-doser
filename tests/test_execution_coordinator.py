import asyncio

import pytest

from auto_doser.application.dosing import DoseRequest
from auto_doser.application.execution_coordinator import (
    CalibrationRequest,
    ExecutionCoordinator,
)
from auto_doser.application.system_state import SystemState
from auto_doser.exceptions import UnsafeDoseError


class BlockingFakeDoseExecutor:
    def __init__(self) -> None:
        self.started = asyncio.Event()
        self.was_cancelled = False

    async def execute(self, request: DoseRequest) -> None:
        self.started.set()

        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            self.was_cancelled = True
            raise


class FakeDoseExecutor:
    def __init__(self) -> None:
        self.executed_requests: list[DoseRequest] = []
        self.error: Exception | None = None

    async def execute(self, request: DoseRequest) -> None:
        self.executed_requests.append(request)

        if self.error is not None:
            raise self.error


class FakeCalibrationService:
    def __init__(self) -> None:
        self.started_pumps: list[int] = []
        self.stop_calls = 0
        self.abort_calls = 0
        self.completed_volumes: list[float] = []

        self.start_error: Exception | None = None
        self.stop_error: Exception | None = None
        self.abort_error: Exception | None = None
        self.complete_error: Exception | None = None

    def start_calibration(self, pump_id: int) -> None:
        if self.start_error is not None:
            raise self.start_error

        self.started_pumps.append(pump_id)

    def stop_calibration(self) -> None:
        if self.stop_error is not None:
            raise self.stop_error

        self.stop_calls += 1

    def abort_calibration(self) -> None:
        self.abort_calls += 1

        if self.abort_error is not None:
            raise self.abort_error

    def complete_calibration(self, volume_ml: float) -> None:
        if self.complete_error is not None:
            raise self.complete_error

        self.completed_volumes.append(volume_ml)


async def cancel_worker(worker: asyncio.Task[None]) -> None:
    worker.cancel()

    with pytest.raises(asyncio.CancelledError):
        await worker


@pytest.mark.asyncio
async def test_submitted_dose_is_executed() -> None:
    dosing = FakeDoseExecutor()
    calibration = FakeCalibrationService()

    coordinator = ExecutionCoordinator(
        dosing_executor=dosing,  # type: ignore[arg-type]
        calibration_service=calibration,  # type: ignore[arg-type]
    )

    worker = asyncio.create_task(coordinator.run())

    request = DoseRequest(
        pump_id=1,
        volume_ml=5.0,
    )

    try:
        await coordinator.submit_dose(request)
        await coordinator._request_queue.join()

        assert dosing.executed_requests == [request]
        assert coordinator.state is SystemState.IDLE

    finally:
        await cancel_worker(worker)


@pytest.mark.asyncio
async def test_doses_with_same_priority_are_executed_fifo() -> None:
    dosing = FakeDoseExecutor()
    calibration = FakeCalibrationService()

    coordinator = ExecutionCoordinator(
        dosing_executor=dosing,  # type: ignore[arg-type]
        calibration_service=calibration,  # type: ignore[arg-type]
    )

    request_a = DoseRequest(
        pump_id=1,
        volume_ml=1.0,
    )

    request_b = DoseRequest(
        pump_id=2,
        volume_ml=2.0,
    )

    await coordinator.submit_dose(request_a)
    await coordinator.submit_dose(request_b)

    worker = asyncio.create_task(coordinator.run())

    try:
        await coordinator._request_queue.join()

        assert dosing.executed_requests == [
            request_a,
            request_b,
        ]

        assert coordinator.state is SystemState.IDLE

    finally:
        await cancel_worker(worker)


@pytest.mark.asyncio
async def test_calibration_has_priority_over_queued_doses() -> None:
    dosing = FakeDoseExecutor()
    calibration = FakeCalibrationService()

    coordinator = ExecutionCoordinator(
        dosing_executor=dosing,  # type: ignore[arg-type]
        calibration_service=calibration,  # type: ignore[arg-type]
    )

    dose_a = DoseRequest(
        pump_id=1,
        volume_ml=1.0,
    )

    dose_b = DoseRequest(
        pump_id=2,
        volume_ml=2.0,
    )

    calibration_request = CalibrationRequest(
        pump_id=3,
    )

    await coordinator.submit_dose(dose_a)
    await coordinator.submit_dose(dose_b)
    await coordinator.start_calibration_request(calibration_request)

    worker = asyncio.create_task(coordinator.run())

    try:
        await asyncio.sleep(0)

        assert calibration.started_pumps == [3]
        assert dosing.executed_requests == []
        assert coordinator.state is SystemState.CALIBRATING

        coordinator.stop_calibration()
        coordinator.complete_calibration(10.0)

        await coordinator._request_queue.join()

        assert dosing.executed_requests == [
            dose_a,
            dose_b,
        ]

        assert coordinator.state is SystemState.IDLE

    finally:
        await cancel_worker(worker)


@pytest.mark.asyncio
async def test_doses_do_not_execute_while_calibrating() -> None:
    dosing = FakeDoseExecutor()
    calibration = FakeCalibrationService()

    coordinator = ExecutionCoordinator(
        dosing_executor=dosing,  # type: ignore[arg-type]
        calibration_service=calibration,  # type: ignore[arg-type]
    )

    worker = asyncio.create_task(coordinator.run())

    try:
        await coordinator.start_calibration_request(
            CalibrationRequest(pump_id=1)
        )

        await asyncio.sleep(0)

        await coordinator.submit_dose(
            DoseRequest(
                pump_id=2,
                volume_ml=5.0,
            )
        )

        await asyncio.sleep(0)

        assert coordinator.state is SystemState.CALIBRATING
        assert dosing.executed_requests == []

        coordinator.stop_calibration()
        coordinator.complete_calibration(10.0)

        await coordinator._request_queue.join()

        assert len(dosing.executed_requests) == 1
        assert coordinator.state is SystemState.IDLE

    finally:
        await cancel_worker(worker)


@pytest.mark.asyncio
async def test_dose_failure_enters_fault_state() -> None:
    dosing = FakeDoseExecutor()
    dosing.error = RuntimeError("Dose failed")

    calibration = FakeCalibrationService()

    coordinator = ExecutionCoordinator(
        dosing_executor=dosing,  # type: ignore[arg-type]
        calibration_service=calibration,  # type: ignore[arg-type]
    )

    worker = asyncio.create_task(coordinator.run())

    try:
        await coordinator.submit_dose(
            DoseRequest(
                pump_id=1,
                volume_ml=5.0,
            )
        )

        await coordinator._request_queue.join()

        assert coordinator.state is SystemState.FAULT

    finally:
        await cancel_worker(worker)


@pytest.mark.asyncio
async def test_unsafe_dose_enters_fault_state() -> None:
    dosing = FakeDoseExecutor()
    dosing.error = UnsafeDoseError(
        "Dose exceeds maximum single dose."
    )

    calibration = FakeCalibrationService()

    coordinator = ExecutionCoordinator(
        dosing_executor=dosing,  # type: ignore[arg-type]
        calibration_service=calibration,  # type: ignore[arg-type]
    )

    worker = asyncio.create_task(coordinator.run())

    try:
        request = DoseRequest(
            pump_id=1,
            volume_ml=25.0,
        )

        await coordinator.submit_dose(request)

        await coordinator._request_queue.join()

        assert dosing.executed_requests == [request]
        assert coordinator.state is SystemState.FAULT

    finally:
        await cancel_worker(worker)


@pytest.mark.asyncio
async def test_calibration_start_failure_enters_fault_state() -> None:
    dosing = FakeDoseExecutor()

    calibration = FakeCalibrationService()
    calibration.start_error = RuntimeError("Calibration failed")

    coordinator = ExecutionCoordinator(
        dosing_executor=dosing,  # type: ignore[arg-type]
        calibration_service=calibration,  # type: ignore[arg-type]
    )

    worker = asyncio.create_task(coordinator.run())

    try:
        await coordinator.start_calibration_request(
            CalibrationRequest(
                pump_id=1,
            )
        )

        await coordinator._request_queue.join()

        assert coordinator.state is SystemState.FAULT

    finally:
        await cancel_worker(worker)


@pytest.mark.asyncio
async def test_calibration_stop_failure_enters_fault_state() -> None:
    dosing = FakeDoseExecutor()

    calibration = FakeCalibrationService()
    calibration.stop_error = RuntimeError(
        "Failed to stop calibration"
    )

    coordinator = ExecutionCoordinator(
        dosing_executor=dosing,  # type: ignore[arg-type]
        calibration_service=calibration,  # type: ignore[arg-type]
    )

    worker = asyncio.create_task(coordinator.run())

    try:
        await coordinator.start_calibration_request(
            CalibrationRequest(
                pump_id=1,
            )
        )

        await asyncio.sleep(0)

        with pytest.raises(RuntimeError):
            coordinator.stop_calibration()

        assert coordinator.state is SystemState.FAULT

    finally:
        await cancel_worker(worker)


@pytest.mark.asyncio
async def test_calibration_complete_failure_enters_fault_state() -> None:
    dosing = FakeDoseExecutor()

    calibration = FakeCalibrationService()
    calibration.complete_error = RuntimeError(
        "Failed to complete calibration"
    )

    coordinator = ExecutionCoordinator(
        dosing_executor=dosing,  # type: ignore[arg-type]
        calibration_service=calibration,  # type: ignore[arg-type]
    )

    worker = asyncio.create_task(coordinator.run())

    try:
        await coordinator.start_calibration_request(
            CalibrationRequest(
                pump_id=1,
            )
        )

        await asyncio.sleep(0)

        coordinator.stop_calibration()

        with pytest.raises(RuntimeError):
            coordinator.complete_calibration(10.0)

        assert coordinator.state is SystemState.FAULT

    finally:
        await cancel_worker(worker)


@pytest.mark.asyncio
async def test_emergency_stop_stops_active_dose() -> None:
    dosing = BlockingFakeDoseExecutor()
    calibration = FakeCalibrationService()

    coordinator = ExecutionCoordinator(
        dosing_executor=dosing,  # type: ignore[arg-type]
        calibration_service=calibration,  # type: ignore[arg-type]
    )

    worker = asyncio.create_task(coordinator.run())

    request = DoseRequest(
        pump_id=1,
        volume_ml=5.0,
    )

    try:
        await coordinator.submit_dose(request)

        await dosing.started.wait()

        assert coordinator.state is SystemState.DOSING
        assert dosing.was_cancelled is False

        await coordinator.emergency_stop()

        assert coordinator.state is SystemState.EMERGENCY_STOPPED
        assert dosing.was_cancelled is True

        await asyncio.wait_for(
            coordinator._request_queue.join(),
            timeout=1,
        )

    finally:
        await cancel_worker(worker)


@pytest.mark.asyncio
async def test_worker_can_be_cancelled_while_emergency_stopped() -> None:
    coordinator = ExecutionCoordinator(
        dosing_executor=FakeDoseExecutor(),  # type: ignore[arg-type]
        calibration_service=FakeCalibrationService(),  # type: ignore[arg-type]
    )

    worker = asyncio.create_task(coordinator.run())

    await asyncio.sleep(0)
    await coordinator.emergency_stop()

    await cancel_worker(worker)


@pytest.mark.asyncio
async def test_requests_are_rejected_while_emergency_stopped() -> None:
    dosing = FakeDoseExecutor()

    coordinator = ExecutionCoordinator(
        dosing_executor=dosing,  # type: ignore[arg-type]
        calibration_service=FakeCalibrationService(),  # type: ignore[arg-type]
    )

    worker = asyncio.create_task(coordinator.run())

    try:
        await asyncio.sleep(0)
        await coordinator.emergency_stop()

        with pytest.raises(
            RuntimeError,
            match="EMERGENCY_STOPPED",
        ):
            await coordinator.submit_dose(
                DoseRequest(
                    pump_id=1,
                    volume_ml=5.0,
                )
            )

        with pytest.raises(
            RuntimeError,
            match="EMERGENCY_STOPPED",
        ):
            await coordinator.start_calibration_request(
                CalibrationRequest(pump_id=1)
            )

        assert dosing.executed_requests == []

    finally:
        await cancel_worker(worker)


@pytest.mark.asyncio
async def test_emergency_stop_clears_queued_requests() -> None:
    coordinator = ExecutionCoordinator(
        dosing_executor=FakeDoseExecutor(),  # type: ignore[arg-type]
        calibration_service=FakeCalibrationService(),  # type: ignore[arg-type]
    )

    await coordinator.submit_dose(
        DoseRequest(
            pump_id=1,
            volume_ml=5.0,
        )
    )

    await coordinator.submit_dose(
        DoseRequest(
            pump_id=2,
            volume_ml=5.0,
        )
    )

    await coordinator.emergency_stop()

    await asyncio.wait_for(
        coordinator._request_queue.join(),
        timeout=1,
    )

    assert coordinator._request_queue.empty()


@pytest.mark.asyncio
async def test_emergency_stop_aborts_active_calibration() -> None:
    calibration = FakeCalibrationService()

    coordinator = ExecutionCoordinator(
        dosing_executor=FakeDoseExecutor(),  # type: ignore[arg-type]
        calibration_service=calibration,  # type: ignore[arg-type]
    )

    worker = asyncio.create_task(coordinator.run())

    try:
        await coordinator.start_calibration_request(
            CalibrationRequest(pump_id=1)
        )

        await asyncio.sleep(0)

        assert coordinator.state is SystemState.CALIBRATING
        assert calibration.started_pumps == [1]

        await coordinator.emergency_stop()

        await asyncio.wait_for(
            coordinator._request_queue.join(),
            timeout=1,
        )

        assert calibration.abort_calls == 1
        assert coordinator.state is SystemState.EMERGENCY_STOPPED

    finally:
        await cancel_worker(worker)


@pytest.mark.asyncio
async def test_emergency_stop_during_calibration_clears_queued_doses() -> None:
    dosing = FakeDoseExecutor()
    calibration = FakeCalibrationService()

    coordinator = ExecutionCoordinator(
        dosing_executor=dosing,  # type: ignore[arg-type]
        calibration_service=calibration,  # type: ignore[arg-type]
    )

    worker = asyncio.create_task(coordinator.run())

    try:
        await coordinator.start_calibration_request(
            CalibrationRequest(pump_id=1)
        )

        await asyncio.sleep(0)

        assert coordinator.state is SystemState.CALIBRATING

        await coordinator.submit_dose(
            DoseRequest(
                pump_id=2,
                volume_ml=5.0,
            )
        )

        await coordinator.submit_dose(
            DoseRequest(
                pump_id=3,
                volume_ml=10.0,
            )
        )

        await coordinator.emergency_stop()

        await asyncio.wait_for(
            coordinator._request_queue.join(),
            timeout=1,
        )

        assert calibration.abort_calls == 1
        assert dosing.executed_requests == []
        assert coordinator.state is SystemState.EMERGENCY_STOPPED
        assert coordinator._request_queue.empty()

    finally:
        await cancel_worker(worker)


@pytest.mark.asyncio
async def test_calibration_abort_failure_still_finishes_request() -> None:
    calibration = FakeCalibrationService()
    calibration.abort_error = RuntimeError(
        "Failed to abort calibration"
    )

    coordinator = ExecutionCoordinator(
        dosing_executor=FakeDoseExecutor(),  # type: ignore[arg-type]
        calibration_service=calibration,  # type: ignore[arg-type]
    )

    worker = asyncio.create_task(coordinator.run())

    try:
        await coordinator.start_calibration_request(
            CalibrationRequest(pump_id=1)
        )

        await asyncio.sleep(0)

        with pytest.raises(
            RuntimeError,
            match="Failed to abort calibration",
        ):
            await coordinator.emergency_stop()

        await asyncio.wait_for(
            coordinator._request_queue.join(),
            timeout=1,
        )

        assert calibration.abort_calls == 1
        assert coordinator.state is SystemState.EMERGENCY_STOPPED

    finally:
        await cancel_worker(worker)


@pytest.mark.asyncio
async def test_reset_emergency_stop_returns_to_idle() -> None:
    coordinator = ExecutionCoordinator(
        dosing_executor=FakeDoseExecutor(),  # type: ignore[arg-type]
        calibration_service=FakeCalibrationService(),  # type: ignore[arg-type]
    )

    await coordinator.emergency_stop()

    assert coordinator.state is SystemState.EMERGENCY_STOPPED

    coordinator.reset()

    assert coordinator.state is SystemState.IDLE


@pytest.mark.asyncio
async def test_requests_can_execute_after_emergency_stop_reset() -> None:
    dosing = FakeDoseExecutor()

    coordinator = ExecutionCoordinator(
        dosing_executor=dosing,  # type: ignore[arg-type]
        calibration_service=FakeCalibrationService(),  # type: ignore[arg-type]
    )

    worker = asyncio.create_task(coordinator.run())

    try:
        await coordinator.emergency_stop()

        coordinator.reset()

        request = DoseRequest(
            pump_id=1,
            volume_ml=5.0,
        )

        await coordinator.submit_dose(request)

        await coordinator._request_queue.join()

        assert dosing.executed_requests == [request]
        assert coordinator.state is SystemState.IDLE

    finally:
        await cancel_worker(worker)


@pytest.mark.asyncio
async def test_reset_fault_returns_to_idle() -> None:
    dosing = FakeDoseExecutor()
    dosing.error = RuntimeError("Dose failed")

    coordinator = ExecutionCoordinator(
        dosing_executor=dosing,  # type: ignore[arg-type]
        calibration_service=FakeCalibrationService(),  # type: ignore[arg-type]
    )

    worker = asyncio.create_task(coordinator.run())

    try:
        await coordinator.submit_dose(
            DoseRequest(
                pump_id=1,
                volume_ml=5.0,
            )
        )

        await coordinator._request_queue.join()

        assert coordinator.state is SystemState.FAULT

        coordinator.reset()

        assert coordinator.state is SystemState.IDLE

    finally:
        await cancel_worker(worker)


def test_reset_while_idle_does_nothing() -> None:
    coordinator = ExecutionCoordinator(
        dosing_executor=FakeDoseExecutor(),  # type: ignore[arg-type]
        calibration_service=FakeCalibrationService(),  # type: ignore[arg-type]
    )

    assert coordinator.state is SystemState.IDLE

    coordinator.reset()

    assert coordinator.state is SystemState.IDLE