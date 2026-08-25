import asyncio
from datetime import time

from auto_doser.application.dosing import DoseRequest
from auto_doser.application.execution_coordinator import (
    CalibrationRequest,
    ExecutionCoordinator,
)
from auto_doser.application.scheduler import Scheduler
from auto_doser.domain.pump import Pump
from auto_doser.domain.schedule import DoseSchedule
from auto_doser.repositories.pump.pump import PumpRepository
from auto_doser.repositories.schedule.schedule import ScheduleRepository


class Terminal:
    def __init__(
        self,
        pump_repository: PumpRepository,
        schedule_repository: ScheduleRepository,
        coordinator: ExecutionCoordinator,
        scheduler: Scheduler,
    ) -> None:
        self._pump_repository = pump_repository
        self._schedule_repository = schedule_repository
        self._coordinator = coordinator
        self._scheduler = scheduler

    async def run(self) -> None:
        while True:
            self._print_menu()

            choice = (
                await asyncio.to_thread(
                    input,
                    "> ",
                )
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
                        self._list_schedules()

                    case "7":
                        await self._add_schedule()

                    case "8":
                        await self._toggle_schedule()

                    case "9":
                        await self._delete_schedule()

                    case "10":
                        self._show_status()

                    case "11":
                        await self._emergency_stop()

                    case "12":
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
        print()
        print("--- Schedules ---")
        print("6. List schedules")
        print("7. Add schedule")
        print("8. Enable/disable schedule")
        print("9. Delete schedule")
        print()
        print("--- System ---")
        print("10. System status")
        print("11. EMERGENCY STOP")
        print("12. Reset")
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

        if not 0.0 <= pwm_duty_cycle <= 1.0:
            raise ValueError(
                "PWM duty cycle must be between 0.0 and 1.0."
            )

        pump = Pump(
            id=None,
            name=name,
            gpio_pin=gpio_pin,
            pwm_duty_cycle=pwm_duty_cycle,
            calibration_ml_per_second=None,
            is_active=True,
        )

        saved_pump = self._pump_repository.save_pump(
            pump
        )

        print(
            f"Created pump {saved_pump.name} "
            f"with ID {saved_pump.id}."
        )

    async def _change_pump_pwm(self) -> None:
        pump_id = int(
            await asyncio.to_thread(
                input,
                "Pump ID: ",
            )
        )

        pump = self._pump_repository.get_by_id(
            pump_id
        )

        print(
            f"Current PWM duty cycle: "
            f"{pump.pwm_duty_cycle:.0%}"
        )

        pwm_duty_cycle = float(
            await asyncio.to_thread(
                input,
                "New PWM duty cycle (0.0-1.0): ",
            )
        )

        if not 0.0 <= pwm_duty_cycle <= 1.0:
            raise ValueError(
                "PWM duty cycle must be between 0.0 and 1.0."
            )

        pump.pwm_duty_cycle = pwm_duty_cycle

        updated_pump = self._pump_repository.update_pump(
            pump
        )

        print(
            f"PWM duty cycle for {updated_pump.name} "
            f"changed to "
            f"{updated_pump.pwm_duty_cycle:.0%}."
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
        print(
            "Press Enter when enough liquid "
            "has been dispensed."
        )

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

    def _list_schedules(self) -> None:
        schedules = self._schedule_repository.get_all()

        if not schedules:
            print("No schedules configured.")
            return

        for schedule in schedules:
            status = (
                "active"
                if schedule.is_active
                else "inactive"
            )

            dose_volume = (
                schedule.daily_volume_ml
                / schedule.doses_per_day
            )

            print(
                f"{schedule.id}: "
                f"Pump {schedule.pump_id} | "
                f"{schedule.daily_volume_ml:.2f} ml/day | "
                f"{schedule.doses_per_day} doses/day | "
                f"{dose_volume:.2f} ml/dose | "
                f"start {schedule.start_time.strftime('%H:%M')} UTC | "
                f"{status}"
            )

    async def _add_schedule(self) -> None:
        pump_id = int(
            await asyncio.to_thread(
                input,
                "Pump ID: ",
            )
        )

        # Verify that the pump exists.
        self._pump_repository.get_by_id(
            pump_id
        )

        daily_volume_ml = float(
            await asyncio.to_thread(
                input,
                "Daily volume (ml): ",
            )
        )

        doses_per_day = int(
            await asyncio.to_thread(
                input,
                "Doses per day: ",
            )
        )

        if daily_volume_ml <= 0:
            raise ValueError(
                "Daily volume must be greater than 0."
            )

        if doses_per_day <= 0:
            raise ValueError(
                "Doses per day must be greater than 0."
            )

        start_time_input = (
            await asyncio.to_thread(
                input,
                "Start time UTC (HH:MM): ",
            )
        ).strip()

        start_time = time.fromisoformat(
            start_time_input
        )

        schedule = DoseSchedule(
            id=None,
            pump_id=pump_id,
            daily_volume_ml=daily_volume_ml,
            doses_per_day=doses_per_day,
            start_time=start_time,
            is_active=True,
        )

        saved_schedule = self._schedule_repository.save(
            schedule
        )

        # Wake Scheduler so it reloads its execution plan immediately.
        self._scheduler.schedules_changed()

        print(
            f"Created schedule "
            f"{saved_schedule.id} for pump "
            f"{saved_schedule.pump_id}."
        )

    async def _toggle_schedule(self) -> None:
        schedule_id = int(
            await asyncio.to_thread(
                input,
                "Schedule ID: ",
            )
        )

        schedule = self._schedule_repository.get_by_id(
            schedule_id
        )

        schedule.is_active = not schedule.is_active

        updated_schedule = self._schedule_repository.update(
            schedule
        )

        # The current Scheduler plan is now stale.
        self._scheduler.schedules_changed()

        status = (
            "active"
            if updated_schedule.is_active
            else "inactive"
        )

        print(
            f"Schedule {updated_schedule.id} "
            f"is now {status}."
        )

    async def _delete_schedule(self) -> None:
        schedule_id = int(
            await asyncio.to_thread(
                input,
                "Schedule ID: ",
            )
        )

        self._schedule_repository.delete(
            schedule_id
        )

        # Remove deleted schedule from Scheduler's current plan.
        self._scheduler.schedules_changed()

        print(
            f"Schedule {schedule_id} deleted."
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