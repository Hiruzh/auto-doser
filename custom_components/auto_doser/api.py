"""Client for the Auto Doser HTTP API."""

import asyncio
from base64 import b64encode
from dataclasses import asdict, dataclass
from typing import Any

from aiohttp import ClientError, ClientSession, ClientTimeout


class ApiError(Exception):
    """The device could not fulfill a request."""


class AuthError(ApiError):
    """The device refused authentication."""


@dataclass(frozen=True)
class Pump:
    """The pump settings exposed by the API."""

    id: int
    name: str
    gpio_pin: int
    pwm_duty_cycle: float
    calibration_ml_per_second: float | None
    is_active: bool


@dataclass(frozen=True)
class Schedule:
    """The device's full schedule for a pump."""

    daily_volume_ml: float
    doses_per_day: int
    start_time: str
    is_active: bool


@dataclass(frozen=True)
class Snapshot:
    """The state available from one poll of the device."""

    state: str
    pumps: dict[int, Pump]
    schedules: dict[int, Schedule | None]


class AutoDoserApi:
    """Access the same endpoints as the Auto Doser web UI."""

    def __init__(self, session: ClientSession, url: str, password: str) -> None:
        self._session = session
        self._url = f"{url}/api/v1"
        credentials = b64encode(f"doser:{password}".encode()).decode("ascii")
        self._headers = {"Authorization": f"Basic {credentials}"}

    async def _request(
        self, method: str, path: str, *, payload: dict | None = None, missing_ok: bool = False
    ) -> Any:
        try:
            async with self._session.request(
                method,
                f"{self._url}{path}",
                headers=self._headers,
                allow_redirects=False,
                timeout=ClientTimeout(total=5),
                json=payload,
            ) as response:
                if response.status == 401:
                    raise AuthError("The doser rejected the password.")
                if missing_ok and response.status == 404:
                    return None
                if not 200 <= response.status < 300:
                    raise ApiError(f"The doser returned HTTP {response.status}.")
                return await response.json()
        except (ClientError, TimeoutError, ValueError) as err:
            raise ApiError("Could not get a valid response from the doser.") from err

    async def status(self) -> str:
        result = await self._request("GET", "/status")
        if not isinstance(result, dict) or not isinstance(state := result.get("state"), str):
            raise ApiError("The doser returned an invalid system status.")
        return state

    async def snapshot(self) -> Snapshot:
        state, raw_pumps = await asyncio.gather(self.status(), self._request("GET", "/pumps"))
        try:
            pumps = {pump.id: pump for pump in (Pump(**item) for item in raw_pumps)}
        except TypeError as err:
            raise ApiError("The doser returned an invalid pump list.") from err
        schedules = await asyncio.gather(*(self.schedule(pump_id) for pump_id in pumps))
        return Snapshot(state, pumps, dict(zip(pumps, schedules, strict=True)))

    async def pump(self, pump_id: int) -> Pump:
        """Read current pump settings before sending a command."""
        result = await self._request("GET", f"/pumps/{pump_id}")
        try:
            return Pump(**result)
        except TypeError as err:
            raise ApiError("The doser returned an invalid pump.") from err

    async def schedule(self, pump_id: int) -> Schedule | None:
        result = await self._request("GET", f"/pumps/{pump_id}/schedule", missing_ok=True)
        if result is None:
            return None
        try:
            return Schedule(**result)
        except TypeError as err:
            raise ApiError("The doser returned an invalid schedule.") from err

    async def set_schedule(self, pump_id: int, schedule: Schedule) -> None:
        await self._request("PUT", f"/pumps/{pump_id}/schedule", payload=asdict(schedule))

    async def remove_schedule(self, pump_id: int) -> None:
        await self._request("DELETE", f"/pumps/{pump_id}/schedule", missing_ok=True)

    async def dose(self, pump_id: int, volume_ml: float) -> None:
        result = await self._request(
            "POST", f"/pumps/{pump_id}/dose", payload={"volume_ml": volume_ml}
        )
        if not isinstance(result, dict) or result.get("status") != "queued":
            raise ApiError("The doser did not confirm that it queued the dose.")

    async def stop(self) -> None:
        result = await self._request("POST", "/emergency-stop")
        if not isinstance(result, dict) or result.get("state") != "EMERGENCY_STOPPED":
            raise ApiError("The doser did not confirm the stop.")
