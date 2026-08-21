class PumpHardwareError(Exception):
    pass


class PumpStopError(PumpHardwareError):
    pass