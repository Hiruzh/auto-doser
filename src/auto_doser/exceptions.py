class PumpHardwareError(Exception):
    pass


class PumpStopError(PumpHardwareError):
    pass

class DatabaseNotInitializedError(RuntimeError):
    pass

class PumpAlreadyExistsError(RuntimeError):
    pass

class RepositoryInitializationError(RuntimeError):
    pass

class PumpNotFoundError(RuntimeError):
    pass

class ScheduleNotFoundError(RuntimeError):
    pass

class ScheduleAlreadyExistsError(RuntimeError):
    pass

class UnsafeDoseError(RuntimeError):
    pass

class UnsafeCalibrationError(RuntimeError):
    pass

class PumpNotCalibratedError(ValueError):
    pass