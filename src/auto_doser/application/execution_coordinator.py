import asyncio
import logging
from dataclasses import dataclass, field

from auto_doser.application.calibration import CalibrationService
from auto_doser.application.dosing import DoseExecutor, DoseRequest
from auto_doser.application.system_state import SystemState, validate_transition

logger = logging.getLogger(__name__)


@dataclass
class CalibrationRequest:
    pump_id: int


type ExecutionRequest = DoseRequest | CalibrationRequest


@dataclass(order=True)
class QueuedRequest:
    """Queue item ordered by priority, then FIFO sequence number."""

    priority: int
    sequence: int
    request: ExecutionRequest = field(compare=False)


_DOSING_PRIORITY = 10
_CALIBRATION_PRIORITY = 1
_BLOCKED_STATES = {SystemState.FAULT, SystemState.EMERGENCY_STOPPED}


class ExecutionCoordinator:
    """Serialize pump operations and maintain their shared execution state."""

    def __init__(
        self,
        dosing_executor: DoseExecutor,
        calibration_service: CalibrationService,
    ) -> None:
        self._dosing_executor = dosing_executor
        self._calibration_service = calibration_service
        self._state = SystemState.IDLE
        self._request_queue: asyncio.PriorityQueue[QueuedRequest] = asyncio.PriorityQueue()
        self._sequence_counter = 0
        self._execution_allowed = asyncio.Event()
        self._execution_allowed.set()
        self._current_request: QueuedRequest | None = None
        self._execution_task: asyncio.Task[None] | None = None

    def _transition_state(self, new_state: SystemState) -> None:
        validate_transition(self._state, new_state)
        self._state = new_state

    @property
    def state(self) -> SystemState:
        return self._state

    async def run(self) -> None:
        """Continuously dispatch queued requests while execution is allowed."""

        while True:
            await self._execution_allowed.wait()
            queued_request = await self._request_queue.get()

            # The state may have changed while the worker was blocked in queue.get().
            if not self._execution_allowed.is_set():
                self._request_queue.task_done()
                continue

            await self._process_request(queued_request)

    async def submit_dose(self, dose_request: DoseRequest) -> None:
        await self._enqueue(dose_request, _DOSING_PRIORITY)

    async def start_calibration_request(
        self,
        calibration_request: CalibrationRequest,
    ) -> None:
        await self._enqueue(calibration_request, _CALIBRATION_PRIORITY)

    async def _enqueue(self, request: ExecutionRequest, priority: int) -> None:
        """Add an executable request unless the coordinator is blocked."""

        if self._state in _BLOCKED_STATES:
            raise RuntimeError(f"Cannot submit requests while system is {self._state.name}.")

        self._sequence_counter += 1
        await self._request_queue.put(
            QueuedRequest(
                priority=priority,
                sequence=self._sequence_counter,
                request=request,
            )
        )

    async def _process_request(self, queued_request: QueuedRequest) -> None:
        """Dispatch one request and own its queue bookkeeping."""

        self._current_request = queued_request
        calibration_started = False

        try:
            match queued_request.request:
                case DoseRequest():
                    await self._execute_dose(queued_request.request)
                    
                case CalibrationRequest():
                    self._start_calibration(queued_request.request)
                    calibration_started = True
                case _:
                    raise ValueError(f"Unknown request type: {type(queued_request.request)}")
        except asyncio.CancelledError:
            # Emergency stop deliberately cancels the dose task. Cancellation of
            # the coordinator worker itself must still propagate to its caller.
            if self._state is not SystemState.EMERGENCY_STOPPED:
                raise
        except Exception as error:  # noqa: BLE001 - execution failures fault the coordinator
            self._enter_fault(error)
        finally:
            # Calibration remains active across the later stop and complete calls.
            if not calibration_started:
                self._finish_current_request()

    async def _execute_dose(self, dose_request: DoseRequest) -> None:
        """Execute one dose in a separately cancellable task."""

        self._transition_state(SystemState.DOSING)
        self._execution_task = asyncio.create_task(self._dosing_executor.execute(dose_request))

        try:
            await self._execution_task
        finally:
            self._execution_task = None

        self._transition_state(SystemState.IDLE)

    def _start_calibration(self, calibration_request: CalibrationRequest) -> None:
        """Start calibration and pause dispatch until the user completes it."""

        self._transition_state(SystemState.CALIBRATING)
        self._execution_allowed.clear()
        self._calibration_service.start_calibration(calibration_request.pump_id)

    def stop_calibration(self) -> None:
        if self._state is not SystemState.CALIBRATING:
            raise ValueError("Cannot stop calibration when not in CALIBRATING state.")

        try:
            self._calibration_service.stop_calibration()
        except Exception as error:
            self._enter_fault(error)
            self._finish_current_request()
            raise

    def complete_calibration(self, volume_ml: float) -> None:
        if self._state is not SystemState.CALIBRATING:
            raise ValueError("Cannot complete calibration when not in CALIBRATING state.")

        try:
            self._calibration_service.complete_calibration(volume_ml)
            self._transition_state(SystemState.IDLE)
            self._execution_allowed.set()
        except Exception as error:
            self._enter_fault(error)
            raise
        finally:
            self._finish_current_request()

    def _enter_fault(self, error: Exception) -> None:
        """Block further execution and enter FAULT when transition is valid."""

        self._execution_allowed.clear()

        if self._state not in _BLOCKED_STATES:
            self._transition_state(SystemState.FAULT)

        logger.exception("Execution failed", exc_info=error)

    def _finish_current_request(self) -> None:
        """Mark the active queue item complete exactly once."""

        if self._current_request is None:
            return

        self._current_request = None
        self._request_queue.task_done()

    def _clear_request_queue(self) -> None:
        """Discard pending work while preserving PriorityQueue accounting."""

        while True:
            try:
                self._request_queue.get_nowait()
            except asyncio.QueueEmpty:
                return
            else:
                self._request_queue.task_done()

    async def emergency_stop(self) -> None:
        """Cancel active work, discard queued work, and block new execution."""

        previous_state = self._state
        self._execution_allowed.clear()

        if self._state is not SystemState.EMERGENCY_STOPPED:
            self._transition_state(SystemState.EMERGENCY_STOPPED)

        task = self._execution_task
        if task is not None and not task.done():
            task.cancel()

            try:
                await task
            except asyncio.CancelledError:
                pass

        try:
            if previous_state is SystemState.CALIBRATING:
                self._calibration_service.abort_calibration()
        finally:
            if previous_state is SystemState.CALIBRATING:
                self._finish_current_request()
            self._clear_request_queue()

    def reset(self) -> None:
        if self._state is not SystemState.EMERGENCY_STOPPED and self._state is not SystemState.FAULT:
            return
        self._execution_allowed.set()
        self._transition_state(SystemState.IDLE)