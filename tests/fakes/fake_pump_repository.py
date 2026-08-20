from auto_doser.domain.pump import Pump


class FakePumpRepository:
    def __init__(self, pumps: list[Pump] | None = None) -> None:
        self._pumps = {pump.id: pump for pump in pumps or []}

    def get_by_id(self, pump_id: int) -> Pump:
        try:
            return self._pumps[pump_id]
        except KeyError as exc:
            raise LookupError(f"Pump {pump_id} not found") from exc

    def save(self, pump: Pump) -> None:
        self._pumps[pump.id] = pump