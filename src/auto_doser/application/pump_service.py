from auto_doser.domain.pump import Pump
from auto_doser.repositories.pump.pump import PumpRepository


class PumpService():
    def __init__(self, pump_repository: PumpRepository) -> None:
        self._pump_repository = pump_repository 

    def get_all(self) -> list[Pump]:
        return self._pump_repository.get_all()

    def get_pump(self, pump_id: int) -> Pump:
        return self._pump_repository.get_by_id(pump_id)

    def add_pump(self, pump: Pump) -> Pump:
        return self._pump_repository.save_pump(pump)

    def update_pump(self, pump: Pump) -> Pump:
        if pump.id is None:
            raise ValueError("Pump must have an ID.")

        existing_pump = self._pump_repository.get_by_id(pump.id)

        pump.calibration_ml_per_second = (
            existing_pump.calibration_ml_per_second
        )

        return self._pump_repository.update_pump(pump)

    def delete_pump(self, pump_id: int) -> None:
        self._pump_repository.delete(pump_id)