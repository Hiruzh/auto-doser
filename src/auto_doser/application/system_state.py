from enum import Enum, auto


class SystemState(Enum):
    STARTING = auto()
    IDLE = auto()
    DOSING = auto()
    CALIBRATING = auto()
    FAULT = auto()
    EMERGENCY_STOPPED = auto()

ALLOWED_TRANSITIONS: dict[SystemState, set[SystemState]] = {
    SystemState.STARTING: {
        SystemState.IDLE,
        SystemState.FAULT,
    },
    SystemState.IDLE: {
        SystemState.DOSING,
        SystemState.CALIBRATING,
        SystemState.FAULT,
        SystemState.EMERGENCY_STOPPED,
    },
    SystemState.DOSING: {
        SystemState.IDLE,
        SystemState.FAULT,
        SystemState.EMERGENCY_STOPPED,
    },
    SystemState.CALIBRATING: {
        SystemState.IDLE,
        SystemState.FAULT,
        SystemState.EMERGENCY_STOPPED,
    },
    SystemState.FAULT: {
        SystemState.IDLE,
        SystemState.EMERGENCY_STOPPED,
    },
    SystemState.EMERGENCY_STOPPED: {
        SystemState.IDLE,
    },
}

def validate_transition(
    current: SystemState,
    target: SystemState,
) -> None:
    if target not in ALLOWED_TRANSITIONS[current]:
        raise ValueError(
            f"Invalid state transition: {current.name} -> {target.name}"
        )