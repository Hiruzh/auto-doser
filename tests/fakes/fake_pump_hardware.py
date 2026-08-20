from auto_doser.domain.pump import Pump


class FakePumpHardware:
    def __init__(self) -> None:
        self.started_pumps: list[int] = []
        self.stopped_pumps: list[int] = []

    def start(self, pump: Pump) -> None:
        self.started_pumps.append(pump.id)

    def stop(self, pump: Pump) -> None:
        self.stopped_pumps.append(pump.id)