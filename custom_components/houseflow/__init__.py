"""The HouseFlow integration."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_API_KEY, CONF_URL
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryError, ConfigEntryNotReady
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import HouseFlowAuthError, HouseFlowClient, HouseFlowConnectionError

type HouseFlowConfigEntry = ConfigEntry[HouseFlowClient]


async def async_setup_entry(hass: HomeAssistant, entry: HouseFlowConfigEntry) -> bool:
    """Set up HouseFlow from a config entry."""
    client = HouseFlowClient(
        async_get_clientsession(hass), entry.data[CONF_URL], entry.data[CONF_API_KEY]
    )
    try:
        await client.async_get_houses()
    except HouseFlowAuthError:
        raise ConfigEntryError(
            "The HouseFlow API key was refused: remove and re-add the integration"
        ) from None
    except HouseFlowConnectionError:
        raise ConfigEntryNotReady("Cannot reach the HouseFlow API") from None

    entry.runtime_data = client
    return True


async def async_unload_entry(hass: HomeAssistant, entry: HouseFlowConfigEntry) -> bool:
    """Unload a config entry."""
    return True
