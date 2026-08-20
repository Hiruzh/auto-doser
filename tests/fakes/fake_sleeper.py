class FakeSleeper:
    def __init__(self, error: Exception | None = None) -> None:
        self.sleep_calls: list[float] = []
        self._error = error

    def sleep(self, seconds: float) -> None:
        self.sleep_calls.append(seconds)

        if self._error is not None:
            raise self._error