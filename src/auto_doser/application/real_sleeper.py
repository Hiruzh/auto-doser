import time


class RealSleeper:
    def sleep(self, seconds: float) -> None:
        """Sleep for the specified number of seconds."""
        time.sleep(seconds)