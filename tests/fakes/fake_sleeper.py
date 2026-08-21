class FakeSleeper:
    def __init__(self, error: Exception | None = None) -> None:
        self.sleep_calls: list[float] = []
        self.error = error

    async def sleep(self, seconds: float) -> None:
        self.sleep_calls.append(seconds)

        if self.error is not None:
            raise self.error