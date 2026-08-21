import asyncio
from dataclasses import dataclass, field

from auto_doser.application.calibration import CalibrationService
from auto_doser.application.dosing import DoseExecutor, DoseRequest
from auto_doser.application.system_state import SystemState, validate_transition


@dataclass
class CalibrationRequest:
    pump_id: int

type ExecutionRequest = DoseRequest | CalibrationRequest

@dataclass(order=True)
class QueuedRequest:
    priority: int
    sequence: int
    request: ExecutionRequest = field(compare=False)


_DOSING_PRIORITY = 10
_CALIBRATION_PRIORITY = 1

class ExecutionCoordinator:
    def __init__(self, dosing_executor: DoseExecutor, calibration_service: CalibrationService) -> None:
        self.dosing_executor = dosing_executor
        self.calibration_service = calibration_service 
        self._state: SystemState = SystemState.IDLE
        self._request_queue: asyncio.PriorityQueue[QueuedRequest] = asyncio.PriorityQueue()
        self._sequence_counter: int = 0  # To maintain FIFO order for requests with the same priority
        self._execution_allowed = asyncio.Event()  # Event to signal when a request is being processed
        self._execution_allowed.set()  # Initially set to allow processing
        self._current_request: QueuedRequest | None = None  # Track the current request being processed

    def _transition_state(self, new_state: SystemState) -> None:
        validate_transition(self._state, new_state)
        self._state = new_state

    @property
    def state(self) -> SystemState:
        return self._state

    async def run(self) -> None:
        while True:
            await self._execution_allowed.wait()  # Wait until execution is allowed 
            request = await self._request_queue.get()
            print(f"Received request: {request}")

            try:
                self._current_request = request  # Track the current request being processed
                match request.request:
                    case DoseRequest():
                        await self._process_dose_request(request.request)
                    case CalibrationRequest():
                        self._start_process_calibration_request(request.request)
                    case _:
                        raise ValueError(f"Unknown request type: {type(request.request)}")
            except Exception as e:
                self._transition_state(SystemState.FAULT)
                self._execution_allowed.clear()  # Block further requests until the fault is resolved
                print(f"Error processing request: {e}")



    async def submit_dose(self, dose_request: DoseRequest) -> None:
        
        self._sequence_counter += 1
        await self._request_queue.put(QueuedRequest(
            priority=_DOSING_PRIORITY, 
            sequence=self._sequence_counter, 
            request=dose_request)
            )


    async def start_calibration_request(self, calibration_request: CalibrationRequest) -> None:
        
        self._sequence_counter += 1
        await self._request_queue.put(QueuedRequest(
                    priority=_CALIBRATION_PRIORITY, 
                    sequence=self._sequence_counter, 
                    request=calibration_request)
        )


    def emergency_stop(self) -> None:
        # allowed from any state
        # transition to EMERGENCY_STOPPED state
        # stop any ongoing dosing or calibration
        ...



    async def _process_dose_request(self, dose_request: DoseRequest) -> None:
        self._transition_state(SystemState.DOSING)
        try:
            await self.dosing_executor.execute(dose_request)
            self._transition_state( SystemState.IDLE)
        finally:
            self._request_queue.task_done()
            self._current_request = None

    def _start_process_calibration_request(self, calibration_request: CalibrationRequest) -> None:
        self._transition_state( SystemState.CALIBRATING)
        self._execution_allowed.clear() # Block further requests until calibration is complete
        try:
            self.calibration_service.start_calibration(calibration_request.pump_id)
        except Exception:
            self._request_queue.task_done()
            self._current_request = None
            raise

    def _stop_process_calibration_request(self,) -> None:
        try:
            self.calibration_service.stop_calibration()
        except Exception:
            self._transition_state( SystemState.FAULT)
            self._execution_allowed.clear()  # Block further requests until the fault is resolved
            raise
        

    def _complete_process_calibration_request(self, volume_ml: float) -> None:
        try:
            self.calibration_service.complete_calibration(volume_ml)
            self._transition_state( SystemState.IDLE)
            self._execution_allowed.set()  # Allow processing of the next request
        except Exception:
            self._transition_state( SystemState.FAULT)
            self._execution_allowed.clear()  # Block further requests until the fault is resolved
            raise
        finally:
            self._request_queue.task_done()
            self._current_request = None

    def stop_calibration(self) -> None:
        if self._state != SystemState.CALIBRATING:
            raise ValueError("Cannot stop calibration when not in CALIBRATING state.")
        self._stop_process_calibration_request()

    def complete_calibration(self, volume_ml: float) -> None:
        if self._state != SystemState.CALIBRATING:
            raise ValueError("Cannot complete calibration when not in CALIBRATING state.")
        self._complete_process_calibration_request(volume_ml)
        
        