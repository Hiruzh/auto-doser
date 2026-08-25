from datetime import datetime
from typing import Protocol


class DateTimeClock(Protocol):
    def now(self) -> datetime:
        ...