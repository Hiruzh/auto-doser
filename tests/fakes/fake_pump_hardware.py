from auto_doser.domain.pump import Pump


class FakePumpHardware:
    def __init__(self) -> None:
        self.started_pumps: list[int] = []
        self.stopped_pumps: list[int] = []
        self.all_off_calls: list[list[int]] = []
        self.closed = False

    def start(self, pump: Pump) -> None:
        if pump.id is not None:
            self.started_pumps.append(
                pump.id
            )

    def stop(self, pump: Pump) -> None:
        if pump.id is not None:
            self.stopped_pumps.append(
                pump.id
            )

    def all_off(
        self,
        pumps: list[Pump],
    ) -> None:
        self.all_off_calls.append(
            [
                pump.id
                for pump in pumps
                if pump.id is not None
            ]
        )

    def close(self) -> None:
        self.closed = True