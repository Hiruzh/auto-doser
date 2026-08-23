import asyncio

from auto_doser.application.dosing import DoseRequest
from auto_doser.application.execution_coordinator import (
    CalibrationRequest,
    ExecutionCoordinator,
)
from auto_doser.domain.pump import Pump
from auto_doser.repositories.pump.pump import PumpRepository


class Terminal:
    def __init__(
        self,
        pump_repository: PumpRepository,
        coordinator: ExecutionCoordinator,
    ) -> None:
        self._pump_repository = pump_repository
        self._coordinator = coordinator

    async def run(self) -> None:
        while True:
            self._print_menu()

            choice = (
                await asyncio.to_thread(input, "> ")
            ).strip()

            try:
                match choice:
                    case "1":
                        self._list_pumps()

                    case "2":
                        await self._add_pump()

                    case "3":
                        await self._change_pump_pwm()

                    case "4":
                        await self._manual_dose()

                    case "5":
                        await self._calibrate_pump()

                    case "6":
                        self._show_status()

                    case "7":
                        await self._emergency_stop()

                    case "8":
                        self._reset()

                    case "0":
                        return

                    case _:
                        print("Unknown option.")

            except Exception as error:  # noqa: BLE001 - terminal boundary
                print(f"Error: {error}")

    def _print_menu(self) -> None:
        print()
        print("=== Auto Doser ===")
        print("1. List pumps")
        print("2. Add pump")
        print("3. Change pump PWM")
        print("4. Manual dose")
        print("5. Calibrate pump")
        print("6. System status")
        print("7. EMERGENCY STOP")
        print("8. Reset")
        print("0. Exit")

    def _list_pumps(self) -> None:
        pumps = self._pump_repository.get_all()

        if not pumps:
            print("No pumps configured.")
            return

        for pump in pumps:
            calibration = (
                f"{pump.calibration_ml_per_second:.4f} ml/s"
                if pump.calibration_ml_per_second is not None
                else "not calibrated"
            )

            status = (
                "active"
                if pump.is_active
                else "inactive"
            )

            print(
                f"{pump.id}: {pump.name} | "
                f"GPIO {pump.gpio_pin} | "
                f"PWM {pump.pwm_duty_cycle:.0%} | "
                f"{calibration} | "
                f"{status}"
            )

    async def _add_pump(self) -> None:
        name = (
            await asyncio.to_thread(
                input,
                "Name: ",
            )
        ).strip()

        gpio_pin = int(
            await asyncio.to_thread(
                input,
                "GPIO pin: ",
            )
        )

        pwm_duty_cycle = float(
            await asyncio.to_thread(
                input,
                "PWM duty cycle (0.0-1.0): ",
            )
        )

        pump = Pump(
            id=None,
            name=name,
            gpio_pin=gpio_pin,
            pwm_duty_cycle=pwm_duty_cycle,
            calibration_ml_per_second=None,
            is_active=True,
        )

        saved_pump = self._pump_repository.save_pump(pump)

        print(
            f"Created pump {saved_pump.name} "
            f"with ID {saved_pump.id}."
        )

    async def _manual_dose(self) -> None:
        pump_id = int(
            await asyncio.to_thread(
                input,
                "Pump ID: ",
            )
        )

        volume_ml = float(
            await asyncio.to_thread(
                input,
                "Volume (ml): ",
            )
        )

        await self._coordinator.submit_dose(
            DoseRequest(
                pump_id=pump_id,
                volume_ml=volume_ml,
            )
        )

        print("Dose queued.")

    async def _calibrate_pump(self) -> None:
        pump_id = int(
            await asyncio.to_thread(
                input,
                "Pump ID: ",
            )
        )

        await self._coordinator.start_calibration_request(
            CalibrationRequest(
                pump_id=pump_id,
            )
        )

        print("Calibration requested.")
        print("Press Enter when enough liquid has been dispensed.")

        await asyncio.to_thread(input)

        self._coordinator.stop_calibration()

        volume_ml = float(
            await asyncio.to_thread(
                input,
                "Measured volume (ml): ",
            )
        )

        self._coordinator.complete_calibration(
            volume_ml
        )

        pump = self._pump_repository.get_by_id(
            pump_id
        )

        if pump.calibration_ml_per_second is None:
            raise RuntimeError(
                "Calibration value was not saved."
            )

        print(
            "Calibration complete: "
            f"{pump.calibration_ml_per_second:.4f} ml/s"
        )

    def _show_status(self) -> None:
        print(
            f"System state: "
            f"{self._coordinator.state.name}"
        )

    async def _emergency_stop(self) -> None:
        await self._coordinator.emergency_stop()

        print("EMERGENCY STOP activated.")

    def _reset(self) -> None:
        self._coordinator.reset()

        print(
            f"System state: "
            f"{self._coordinator.state.name}"
        )

    async def _change_pump_pwm(self) -> None:
        pump_id = int(
            await asyncio.to_thread(
                input,
                "Pump ID: ",
            )
        )

        pump = self._pump_repository.get_by_id(pump_id)

        print(f"Current PWM duty cycle: {pump.pwm_duty_cycle:.0%}")

        pwm_duty_cycle = float(
            await asyncio.to_thread(
                input,
                "New PWM duty cycle (0.0-1.0): ",
            )
        )

        if not 0.0 <= pwm_duty_cycle <= 1.0:
            raise ValueError("PWM duty cycle must be between 0.0 and 1.0.")

        pump.pwm_duty_cycle = pwm_duty_cycle

        updated_pump = self._pump_repository.update_pump(pump)

        print(
            f"PWM duty cycle for {updated_pump.name} "
            f"changed to {updated_pump.pwm_duty_cycle:.0%}."
        )