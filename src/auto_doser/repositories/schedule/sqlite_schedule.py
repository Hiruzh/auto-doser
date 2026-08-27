import sqlite3
from datetime import time

from auto_doser.domain.schedule import DoseSchedule
from auto_doser.exceptions import (
    RepositoryInitializationError,
    ScheduleAlreadyExistsError,
    ScheduleNotFoundError,
)


class SQLiteScheduleRepository:
    def __init__(self, db_path: str) -> None:
        self._initialize_db(db_path)
        self._db_path = db_path

    def get_by_id(self, schedule_id: int) -> DoseSchedule:
        """Retrieve a schedule by its ID."""
        with sqlite3.connect(self._db_path) as connection:
            connection.row_factory = sqlite3.Row
            result = connection.execute(
                """
                SELECT id, pump_id, daily_volume_ml, doses_per_day, start_time, is_active
                FROM schedules
                WHERE id = ?
                """,
                (schedule_id,),
            ).fetchone()

        if result is None:
            raise ScheduleNotFoundError(f"Could not find schedule with id {schedule_id}")

        return self._to_schedule(result)

    def get_by_pump_id(self, pump_id: int) -> DoseSchedule | None:
        """Retrieve a schedule by pump ID."""
        with sqlite3.connect(self._db_path) as connection:
            connection.row_factory = sqlite3.Row
            result = connection.execute(
                """
                SELECT id, pump_id, daily_volume_ml, doses_per_day, start_time, is_active
                FROM schedules
                WHERE pump_id = ?
                """,
                (pump_id,),
            ).fetchone()

        if result is None:
            return None

        return self._to_schedule(result)


    def get_all(self) -> list[DoseSchedule]:
        with sqlite3.connect(self._db_path) as connection:
            connection.row_factory = sqlite3.Row
            results = connection.execute(
                """
                SELECT id, pump_id, daily_volume_ml, doses_per_day, start_time, is_active
                FROM schedules
                ORDER BY id
                """
            ).fetchall()

        return [self._to_schedule(result) for result in results]

    def get_active(self) -> list[DoseSchedule]:
        with sqlite3.connect(self._db_path) as connection:
            connection.row_factory = sqlite3.Row
            results = connection.execute(
                """
                SELECT id, pump_id, daily_volume_ml, doses_per_day, start_time, is_active
                FROM schedules
                WHERE is_active = 1
                ORDER BY id
                """
            ).fetchall()

        return [self._to_schedule(result) for result in results]

    def save(self, schedule: DoseSchedule) -> DoseSchedule:
        """Save a new schedule and return it with its generated ID."""
        try:
            with sqlite3.connect(self._db_path) as connection:
                cursor = connection.execute(
                    """
                    INSERT INTO schedules (
                        pump_id,
                        daily_volume_ml,
                        doses_per_day,
                        start_time,
                        is_active
                    )
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        schedule.pump_id,
                        schedule.daily_volume_ml,
                        schedule.doses_per_day,
                        schedule.start_time.isoformat(),
                        schedule.is_active,
                    ),
                )
        except sqlite3.IntegrityError as error:
            raise ScheduleAlreadyExistsError(
                f"Could not save schedule for pump {schedule.pump_id}"
            ) from error

        return DoseSchedule(
            id=cursor.lastrowid,
            pump_id=schedule.pump_id,
            daily_volume_ml=schedule.daily_volume_ml,
            doses_per_day=schedule.doses_per_day,
            start_time=schedule.start_time,
            is_active=schedule.is_active,
        )

    def update(self, schedule: DoseSchedule) -> DoseSchedule:
        """Replace the persisted values of an existing schedule."""
        if schedule.id is None:
            raise ValueError("Schedule must have an ID.")

        try:
            with sqlite3.connect(self._db_path) as connection:
                cursor = connection.execute(
                    """
                    UPDATE schedules
                    SET
                        pump_id = ?,
                        daily_volume_ml = ?,
                        doses_per_day = ?,
                        start_time = ?,
                        is_active = ?
                    WHERE id = ?
                    """,
                    (
                        schedule.pump_id,
                        schedule.daily_volume_ml,
                        schedule.doses_per_day,
                        schedule.start_time.isoformat(),
                        schedule.is_active,
                        schedule.id,
                    ),
                )

                if cursor.rowcount == 0:
                    raise ScheduleNotFoundError(f"Schedule with id {schedule.id} was not found.")
        except sqlite3.IntegrityError as error:
            raise ScheduleAlreadyExistsError(f"Could not update schedule {schedule.id}") from error

        return self.get_by_id(schedule.id)

    def delete(self, schedule_id: int) -> None:
        """Delete a schedule by ID."""
        with sqlite3.connect(self._db_path) as connection:
            cursor = connection.execute(
                "DELETE FROM schedules WHERE id = ?",
                (schedule_id,),
            )

            if cursor.rowcount == 0:
                raise ScheduleNotFoundError(f"Schedule with id {schedule_id} was not found.")

    @staticmethod
    def _to_schedule(row: sqlite3.Row) -> DoseSchedule:
        return DoseSchedule(
            id=row["id"],
            pump_id=row["pump_id"],
            daily_volume_ml=row["daily_volume_ml"],
            doses_per_day=row["doses_per_day"],
            start_time=time.fromisoformat(row["start_time"]),
            is_active=bool(row["is_active"]),
        )

    def _initialize_db(self, db_path: str) -> None:
        try:
            with sqlite3.connect(db_path) as connection:
                connection.execute(
                    """
                    CREATE TABLE IF NOT EXISTS schedules (
                        id INTEGER PRIMARY KEY,
                        pump_id INTEGER NOT NULL UNIQUE,
                        daily_volume_ml REAL NOT NULL,
                        doses_per_day INTEGER NOT NULL,
                        start_time TEXT NOT NULL,
                        is_active INTEGER NOT NULL,
                        FOREIGN KEY (pump_id) REFERENCES pumps(id)
                    )
                    """
                )
        except sqlite3.Error as error:
            raise RepositoryInitializationError(
                "Failed to initialize schedule repository"
            ) from error
