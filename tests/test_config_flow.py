"""Tests for the HouseFlow config flow."""

import logging

import aiohttp
import pytest
import voluptuous as vol

from custom_components.houseflow.const import DOMAIN
from homeassistant import config_entries
from homeassistant.const import CONF_API_KEY, CONF_URL
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from .const import API_KEY, HOUSES_OK, HOUSES_URL, URL


async def _start(hass):
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    return result


async def _submit(hass, flow_id, url=URL, key=API_KEY):
    return await hass.config_entries.flow.async_configure(
        flow_id, {CONF_URL: url, CONF_API_KEY: key}
    )


async def test_form_default_url_and_masked_key(hass) -> None:
    """The URL is prefilled and the key is a password field."""
    result = await _start(hass)
    schema = result["data_schema"].schema
    url_key = next(k for k in schema if k == CONF_URL)
    assert url_key.default() == URL
    key_selector = next(v for k, v in schema.items() if k == CONF_API_KEY)
    assert key_selector.config["type"] == "password"


async def test_success(hass, aioclient_mock) -> None:
    """A valid key creates the entry."""
    aioclient_mock.get(HOUSES_URL, json=HOUSES_OK)
    result = await _start(hass)
    result = await _submit(hass, result["flow_id"])
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "HouseFlow"
    assert result["data"] == {CONF_URL: URL, CONF_API_KEY: API_KEY}
    assert aioclient_mock.mock_calls[0][3]["X-API-Key"] == API_KEY


@pytest.mark.parametrize("status", [401, 403])
async def test_invalid_auth(hass, aioclient_mock, status) -> None:
    """A refused key keeps the form open with invalid_auth."""
    aioclient_mock.get(HOUSES_URL, status=status)
    result = await _start(hass)
    result = await _submit(hass, result["flow_id"])
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "invalid_auth"}


@pytest.mark.parametrize(
    "mock_kwargs",
    [
        {"exc": aiohttp.ClientError},
        {"exc": TimeoutError},
        {"status": 500},
        {"text": "<html></html>", "headers": {"Content-Type": "text/html"}},
        {"json": {"unexpected": True}},
    ],
)
async def test_cannot_connect(hass, aioclient_mock, caplog, mock_kwargs) -> None:
    """Network, 5xx and non-HouseFlow answers give cannot_connect, no key leak."""
    caplog.set_level(logging.DEBUG)
    aioclient_mock.get(HOUSES_URL, **mock_kwargs)
    result = await _start(hass)
    result = await _submit(hass, result["flow_id"])
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}
    assert API_KEY not in caplog.text


async def test_invalid_auth_does_not_leak_key(hass, aioclient_mock, caplog) -> None:
    """The key is absent from the logs on auth error."""
    caplog.set_level(logging.DEBUG)
    aioclient_mock.get(HOUSES_URL, status=401)
    result = await _start(hass)
    await _submit(hass, result["flow_id"])
    assert API_KEY not in caplog.text


async def test_form_keeps_url_not_key_after_error(hass, aioclient_mock) -> None:
    """After an error, the typed URL is kept and the key is not sent back."""
    aioclient_mock.get("http://ha.local:8080/api/v1/houses", status=401)
    result = await _start(hass)
    result = await _submit(hass, result["flow_id"], url="http://ha.local:8080/")
    schema = result["data_schema"].schema
    url_key = next(k for k in schema if k == CONF_URL)
    assert url_key.default() == "http://ha.local:8080"
    key_marker = next(k for k in schema if k == CONF_API_KEY)
    assert key_marker.default is vol.UNDEFINED


async def test_retry_until_success(hass, aioclient_mock) -> None:
    """The user can fix the key and succeed in the same flow."""
    aioclient_mock.get(HOUSES_URL, status=401)
    result = await _start(hass)
    result = await _submit(hass, result["flow_id"], key="wrong")
    assert result["errors"] == {"base": "invalid_auth"}
    aioclient_mock.clear_requests()
    aioclient_mock.get(HOUSES_URL, json=HOUSES_OK)
    result = await _submit(hass, result["flow_id"])
    assert result["type"] is FlowResultType.CREATE_ENTRY


@pytest.mark.parametrize("url", ["", "   ", "ftp://x.example", "api.houseflow.cloud", "https://"])
async def test_bad_url(hass, aioclient_mock, url) -> None:
    """Unusable URLs give cannot_connect without any network call."""
    result = await _start(hass)
    result = await _submit(hass, result["flow_id"], url=url)
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}
    assert aioclient_mock.call_count == 0


@pytest.mark.parametrize(
    "second_url",
    [URL, f"{URL}/", f"{URL}/api/v1", f"  {URL}/api/v1/  "],
)
async def test_duplicate(hass, aioclient_mock, second_url) -> None:
    """The same URL and key (however written) cannot be added twice."""
    MockConfigEntry(
        domain=DOMAIN, data={CONF_URL: URL, CONF_API_KEY: API_KEY}
    ).add_to_hass(hass)
    result = await _start(hass)
    result = await _submit(hass, result["flow_id"], url=second_url, key=f" {API_KEY} ")
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
    assert aioclient_mock.call_count == 0


async def test_same_url_other_key_is_allowed(hass, aioclient_mock) -> None:
    """Same URL with another key is a different connection."""
    MockConfigEntry(
        domain=DOMAIN, data={CONF_URL: URL, CONF_API_KEY: "other"}
    ).add_to_hass(hass)
    aioclient_mock.get(HOUSES_URL, json=HOUSES_OK)
    result = await _start(hass)
    result = await _submit(hass, result["flow_id"])
    assert result["type"] is FlowResultType.CREATE_ENTRY
