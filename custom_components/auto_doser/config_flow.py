"""Set up or reauthenticate an Auto Doser connection in the UI."""

import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_PASSWORD, CONF_URL
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import TextSelector, TextSelectorConfig, TextSelectorType
from yarl import URL

from .api import ApiError, AuthError, AutoDoserApi
from .const import DOMAIN

PASSWORD = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))


def normalize_url(value: str) -> str:
    """Require the HTTP(S) origin of the device, without embedded credentials."""
    url = URL(value.strip())
    if (
        url.scheme not in {"http", "https"}
        or not url.host
        or url.user is not None
        or url.path != "/"
        or url.query_string
        or url.fragment
    ):
        raise ValueError("Enter the HTTP or HTTPS address of the device.")
    return str(url.origin())


class AutoDoserConfigFlow(ConfigFlow, domain=DOMAIN):
    """Configure the network address and Basic authentication password."""

    VERSION = 1

    async def _check_connection(self, url: str, password: str) -> dict[str, str]:
        if not password:
            return {"base": "invalid_auth"}
        api = AutoDoserApi(async_get_clientsession(self.hass), url, password)
        try:
            await api.snapshot()
        except AuthError:
            return {"base": "invalid_auth"}
        except ApiError:
            return {"base": "cannot_connect"}
        return {}

    async def async_step_user(self, user_input: dict | None = None) -> ConfigFlowResult:
        """Connect to an Auto Doser."""
        errors = {}
        if user_input is not None:
            try:
                url = normalize_url(user_input[CONF_URL])
            except ValueError:
                errors[CONF_URL] = "invalid_url"
            else:
                await self.async_set_unique_id(url)
                self._abort_if_unique_id_configured()
                password = user_input[CONF_PASSWORD]
                errors = await self._check_connection(url, password)
                if not errors:
                    return self.async_create_entry(
                        title=f"Auto Doser ({URL(url).host})",
                        data={CONF_URL: url, CONF_PASSWORD: password},
                    )

        schema = vol.Schema(
            {
                vol.Required(CONF_URL, default="http://raspberrypi.local:8000"): str,
                vol.Required(CONF_PASSWORD): PASSWORD,
            }
        )
        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(
                schema, {CONF_URL: user_input[CONF_URL]} if user_input else {}
            ),
            errors=errors,
        )

    async def async_step_reauth(self, entry_data: dict) -> ConfigFlowResult:
        """Start reauthentication after the server rejects credentials."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input: dict | None = None) -> ConfigFlowResult:
        """Validate and save a replacement password."""
        errors = {}
        if user_input is not None:
            entry = self._get_reauth_entry()
            password = user_input[CONF_PASSWORD]
            errors = await self._check_connection(entry.data[CONF_URL], password)
            if not errors:
                return self.async_update_reload_and_abort(
                    entry, data_updates={CONF_PASSWORD: password}
                )

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema({vol.Required(CONF_PASSWORD): PASSWORD}),
            errors=errors,
        )
