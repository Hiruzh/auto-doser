import lgpio

from auto_doser.domain.pump import Pump


class LgpioPumpHardware:
    PWM_FREQUENCY_HZ = 10_000
    def __init__(self) -> None:
        self._chip = lgpio.gpiochip_open(0)
        self._claimed_pins: set[int] = set()

    def _ensure_claimed(self, pump: Pump) -> None:
        if pump.gpio_pin not in self._claimed_pins:
            lgpio.gpio_claim_output(
                self._chip,
                pump.gpio_pin,
                0,
            )
            self._claimed_pins.add(pump.gpio_pin)

    def start(self, pump: Pump) -> None:
        self._ensure_claimed(pump)

        duty_cycle = pump.pwm_duty_cycle * 100

        lgpio.tx_pwm(
            self._chip,
            pump.gpio_pin,
            self.PWM_FREQUENCY_HZ,
            duty_cycle,
        )

    def stop(self, pump: Pump) -> None:
        self._ensure_claimed(pump)

        lgpio.tx_pwm(
            self._chip,
            pump.gpio_pin,
            self.PWM_FREQUENCY_HZ,
            0,
        )

    def close(self) -> None:
        for gpio_pin in self._claimed_pins:
            lgpio.tx_pwm(self._chip, gpio_pin, self.PWM_FREQUENCY_HZ, 0)
            lgpio.gpio_write(self._chip, gpio_pin, 0)

        lgpio.gpiochip_close(self._chip)