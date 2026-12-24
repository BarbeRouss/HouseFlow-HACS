"""Config flow for the HouseFlow integration."""

from __future__ import annotations

from typing import Any
from urllib.parse import urlsplit

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_API_KEY, CONF_URL
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api import HouseFlowAuthError, HouseFlowClient, HouseFlowConnectionError
from .const import DEFAULT_URL, DOMAIN

API_SUFFIX = "/api/v1"


def _normalize_url(url: str) -> str | None:
    """Normalize the API base URL; return None if it is not usable."""
    url = url.strip().rstrip("/")
    if url.endswith(API_SUFFIX):
        url = url[: -len(API_SUFFIX)].rstrip("/")
    try:
        parts = urlsplit(url)
        host = parts.hostname
    except ValueError:
        return None
    if parts.scheme not in ("http", "https") or not host:
        return None
    return url


def _schema(url: str) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(CONF_URL, default=url): str,
            vol.Required(CONF_API_KEY): TextSelector(
                TextSelectorConfig(type=TextSelectorType.PASSWORD)
            ),
        }
    )


class HouseFlowConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for HouseFlow."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the user step."""
        errors: dict[str, str] = {}
        url = DEFAULT_URL

        if user_input is not None:
            url = user_input[CONF_URL].strip()
            api_key = user_input[CONF_API_KEY].strip()
            normalized = _normalize_url(url)

            if normalized is None:
                errors["base"] = "cannot_connect"
            else:
                url = normalized
                self._async_abort_entries_match(
                    {CONF_URL: normalized, CONF_API_KEY: api_key}
                )
                client = HouseFlowClient(
                    async_get_clientsession(self.hass), normalized, api_key
                )
                try:
                    await client.async_get_houses()
                except HouseFlowAuthError:
                    errors["base"] = "invalid_auth"
                except HouseFlowConnectionError:
                    errors["base"] = "cannot_connect"
                else:
                    return self.async_create_entry(
                        title="HouseFlow",
                        data={CONF_URL: normalized, CONF_API_KEY: api_key},
                    )

        return self.async_show_form(
            step_id="user", data_schema=_schema(url), errors=errors
        )
