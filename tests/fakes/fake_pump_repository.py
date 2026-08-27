from auto_doser.domain.pump import Pump


class FakePumpRepository:
    def __init__(self, pumps: list[Pump] | None = None) -> None:
        self._pumps = {
            pump.id: self._copy_pump(pump)
            for pump in pumps or []
            if pump.id is not None
        }

    def get_by_id(self, pump_id: int) -> Pump:
        try:
            return self._copy_pump(
                self._pumps[pump_id]
            )
        except KeyError as exc:
            raise LookupError(
                f"Pump {pump_id} not found"
            ) from exc

    def get_all(self) -> list[Pump]:
        return [
            self._copy_pump(pump)
            for pump in self._pumps.values()
        ]

    def save(self, pump: Pump) -> None:
        if pump.id is None:
            raise ValueError(
                "Pump must have an ID."
            )

        self._pumps[pump.id] = self._copy_pump(
            pump
        )

    def update_pump(self, pump: Pump) -> Pump:
        if pump.id is None:
            raise ValueError(
                "Pump must have an ID."
            )

        if pump.id not in self._pumps:
            raise LookupError(
                f"Pump {pump.id} not found"
            )

        updated_pump = self._copy_pump(
            pump
        )

        self._pumps[pump.id] = updated_pump

        return self._copy_pump(
            updated_pump
        )

    @staticmethod
    def _copy_pump(pump: Pump) -> Pump:
        return Pump(
            id=pump.id,
            name=pump.name,
            gpio_pin=pump.gpio_pin,
            pwm_duty_cycle=pump.pwm_duty_cycle,
            calibration_ml_per_second=pump.calibration_ml_per_second,
            is_active=pump.is_active,
        )