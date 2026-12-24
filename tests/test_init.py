"""Tests for the HouseFlow setup, reload, unload and removal."""

import logging

import aiohttp
import pytest

from custom_components.houseflow.api import HouseFlowClient
from custom_components.houseflow.const import DOMAIN
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_API_KEY, CONF_URL
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from .const import API_KEY, HOUSES_OK, HOUSES_URL, URL


@pytest.fixture
def entry(hass) -> MockConfigEntry:
    """Return a config entry added to hass."""
    entry = MockConfigEntry(
        domain=DOMAIN, title="HouseFlow", data={CONF_URL: URL, CONF_API_KEY: API_KEY}
    )
    entry.add_to_hass(hass)
    return entry


async def test_setup_reload_unload_remove(hass, aioclient_mock, entry) -> None:
    """The entry loads, reloads, unloads and is removed without error."""
    aioclient_mock.get(HOUSES_URL, json=HOUSES_OK)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
    assert isinstance(entry.runtime_data, HouseFlowClient)

    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.NOT_LOADED

    assert await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.config_entries.async_entries(DOMAIN) == []


async def test_no_entity_created(hass, aioclient_mock, entry) -> None:
    """The integration creates no entity yet."""
    aioclient_mock.get(HOUSES_URL, json=HOUSES_OK)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert not er.async_entries_for_config_entry(
        er.async_get(hass), entry.entry_id
    )
    assert hass.states.async_entity_ids() == []


@pytest.mark.parametrize(
    "mock_kwargs",
    [{"exc": aiohttp.ClientError}, {"exc": TimeoutError}, {"status": 503}],
)
async def test_unreachable_api_retries(hass, aioclient_mock, entry, mock_kwargs) -> None:
    """An unreachable API at startup leads to SETUP_RETRY."""
    aioclient_mock.get(HOUSES_URL, **mock_kwargs)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.SETUP_RETRY


async def test_refused_key_is_setup_error(hass, aioclient_mock, entry, caplog) -> None:
    """A refused key gives SETUP_ERROR (no retry loop) and no key in the logs."""
    caplog.set_level(logging.DEBUG)
    aioclient_mock.get(HOUSES_URL, status=401)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.SETUP_ERROR
    assert API_KEY not in caplog.text
