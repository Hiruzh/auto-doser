## Execution Coordinator

### Responsibilities
- Be the single entry point for executable operations
- Maintain system state
- Queue execution requests
- Execute requests sequentially
- Ensure only one operation uses pump hardware at a time
- Dispatch work to the appropriate application service
- Handle cancellation
- Handle failures from executions
- Enter FAULT state on critical failures
- Prevent execution while FAULTED or EMERGENCY_STOPPED
- Provide current execution/system status

### Non-responsibilities
- Calculate dose runtime
- Perform calibration calculations
- Control GPIO/PWM directly
- Calculate schedules
- Persist pump configuration directly

### Initial states
- STARTING
- IDLE
- DOSING
- CALIBRATING
- FAULT
- EMERGENCY_STOPPED

### Execution model
The coordinator owns execution.

Callers submit requests to the coordinator. The coordinator decides when
the request may execute and delegates the actual operation to the
appropriate application component.

Example:

Scheduler
    ↓
ExecutionCoordinator.submit(dose_request)
    ↓
queue
    ↓
IDLE → DOSING
    ↓
DoseExecutor.execute(request)
    ↓
DOSING → IDLE

On critical failure:

DOSING
    ↓
exception
    ↓
stop all hardware
    ↓
FAULT