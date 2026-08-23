import sqlite3

from auto_doser.domain.pump import Pump
from auto_doser.exceptions import (
    PumpAlreadyExistsError,
    PumpNotFoundError,
    RepositoryInitializationError,
)


class SQLitePumpRepository:
    _db_path: str

    def __init__(self, db_path: str) -> None:
        self._initialize_db(db_path)
        self._db_path = db_path

    def get_by_id(self, pump_id: int) -> Pump:
        """Retrieve a pump by its ID."""

        with sqlite3.connect(self._db_path) as connection:
            connection.row_factory = sqlite3.Row
            result = connection.execute(
                "SELECT id, name, gpio_pin, pwm_duty_cycle, calibration_ml_per_second, is_active FROM pumps WHERE id=?",
                (pump_id,),
            ).fetchone()
            if result is None:
                raise PumpNotFoundError(f"Could not find pump with id {pump_id}")
            pump = Pump(
                id=result["id"],
                name=result["name"],
                gpio_pin=result["gpio_pin"],
                pwm_duty_cycle=result["pwm_duty_cycle"],
                calibration_ml_per_second=result["calibration_ml_per_second"],
                is_active=result["is_active"] == 1,
            )
            return pump

    def save_pump(self, pump: Pump) -> Pump:
        """Save a pump in the repository."""
        try:
            with sqlite3.connect(self._db_path) as connection:
                cursor = connection.execute(
                    """
                    INSERT INTO pumps (
                        name,
                        gpio_pin,
                        pwm_duty_cycle,
                        calibration_ml_per_second,
                        is_active
                    )
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        pump.name,
                        pump.gpio_pin,
                        pump.pwm_duty_cycle,
                        pump.calibration_ml_per_second,
                        pump.is_active,
                    ),
                )
                return Pump(
                    id=cursor.lastrowid,
                    name=pump.name,
                    gpio_pin=pump.gpio_pin,
                    pwm_duty_cycle=pump.pwm_duty_cycle,
                    calibration_ml_per_second=pump.calibration_ml_per_second,
                    is_active=pump.is_active,
                )
        except sqlite3.IntegrityError as error:
            raise PumpAlreadyExistsError(f"Could not save pump {pump.name}") from error

    def update_pump(self, pump: Pump) -> Pump:
        """Update a pump in the repository."""
        if pump.id is None:
            raise ValueError("Pump must have an ID.")

        try:
            with sqlite3.connect(self._db_path) as connection:
                cursor = connection.execute(
                    """
                    UPDATE pumps
                    SET
                        name = ?,
                        gpio_pin = ?,
                        pwm_duty_cycle = ?,
                        calibration_ml_per_second = ?,
                        is_active = ?
                    WHERE ID = ?

                    """,
                    (
                        pump.name,
                        pump.gpio_pin,
                        pump.pwm_duty_cycle,
                        pump.calibration_ml_per_second,
                        pump.is_active,
                        pump.id,
                    ),
                )
                if cursor.rowcount == 0:
                    raise PumpNotFoundError(f"Pump with id {pump.id} was not found.")

            return self.get_by_id(pump.id)

        except sqlite3.IntegrityError as error:
            raise RuntimeError(f"Could not update pump {pump.name}") from error

    def delete(self, pump_id: int) -> None:
        """Delete a pump by its ID."""
        with sqlite3.connect(self._db_path) as connection:
            cursor = connection.execute(
                "DELETE FROM pumps WHERE id = ?",
                (pump_id,),
            )

            if cursor.rowcount == 0:
                raise PumpNotFoundError(f"Pump with id {pump_id} was not found.")

    def _initialize_db(self, db_path: str) -> None:
        try:
            with sqlite3.connect(db_path) as connection:
                connection.execute(
                    "CREATE TABLE IF NOT EXISTS pumps("
                    "id INTEGER PRIMARY KEY, "
                    "name TEXT NOT NULL, "
                    "gpio_pin INTEGER NOT NULL UNIQUE, "
                    "pwm_duty_cycle REAL NOT NULL, "
                    "calibration_ml_per_second REAL, "
                    "is_active INTEGER NOT NULL)"
                )
        except sqlite3.Error as error:
            raise RepositoryInitializationError("Failed to initialize pump repository") from error

    def get_all(self) -> list[Pump]:
        with sqlite3.connect(self._db_path) as connection:
            connection.row_factory = sqlite3.Row

            results = connection.execute(
                """
                SELECT
                    id,
                    name,
                    gpio_pin,
                    pwm_duty_cycle,
                    calibration_ml_per_second,
                    is_active
                FROM pumps
                ORDER BY id
                """
            ).fetchall()

        return [
            Pump(
                id=result["id"],
                name=result["name"],
                gpio_pin=result["gpio_pin"],
                pwm_duty_cycle=result["pwm_duty_cycle"],
                calibration_ml_per_second=result["calibration_ml_per_second"],
                is_active=bool(result["is_active"]),
            )
            for result in results
        ]
