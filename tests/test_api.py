"""Tests for the HouseFlow API client."""

import aiohttp
import pytest

from custom_components.houseflow.api import (
    HouseFlowAuthError,
    HouseFlowClient,
    HouseFlowConnectionError,
)
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import API_KEY, HOUSES_OK, HOUSES_URL, URL


async def test_sends_api_key_header_without_redirects(hass, aioclient_mock) -> None:
    """The key goes in X-API-Key and redirects are not followed."""
    aioclient_mock.get(HOUSES_URL, json=HOUSES_OK)
    client = HouseFlowClient(async_get_clientsession(hass), URL, API_KEY)
    assert await client.async_get_houses() == HOUSES_OK
    method, url, data, headers = aioclient_mock.mock_calls[0]
    assert headers["X-API-Key"] == API_KEY


async def test_redirect_is_connection_error(hass, aioclient_mock) -> None:
    """A 3xx is not followed and is reported as a connection error."""
    aioclient_mock.get(
        HOUSES_URL, status=302, headers={"Location": "https://evil.example/"}
    )
    client = HouseFlowClient(async_get_clientsession(hass), URL, API_KEY)
    with pytest.raises(HouseFlowConnectionError):
        await client.async_get_houses()
    assert len(aioclient_mock.mock_calls) == 1


@pytest.mark.parametrize("status", [401, 403])
async def test_auth_error(hass, aioclient_mock, status) -> None:
    """401 and 403 are auth errors."""
    aioclient_mock.get(HOUSES_URL, status=status)
    client = HouseFlowClient(async_get_clientsession(hass), URL, API_KEY)
    with pytest.raises(HouseFlowAuthError):
        await client.async_get_houses()


@pytest.mark.parametrize("status", [404, 429, 500, 503])
async def test_other_status_is_connection_error(hass, aioclient_mock, status) -> None:
    """Any other status is a connection error."""
    aioclient_mock.get(HOUSES_URL, status=status)
    client = HouseFlowClient(async_get_clientsession(hass), URL, API_KEY)
    with pytest.raises(HouseFlowConnectionError):
        await client.async_get_houses()


@pytest.mark.parametrize(
    "kwargs",
    [
        {"text": "<html>nope</html>", "headers": {"Content-Type": "text/html"}},
        {"json": {"houses": "nope"}},
        {"json": {"other": []}},
        {"json": []},
    ],
)
async def test_not_houseflow_answer(hass, aioclient_mock, kwargs) -> None:
    """A 200 that is not a HouseFlow answer is a connection error."""
    aioclient_mock.get(HOUSES_URL, **kwargs)
    client = HouseFlowClient(async_get_clientsession(hass), URL, API_KEY)
    with pytest.raises(HouseFlowConnectionError) as err:
        await client.async_get_houses()
    assert API_KEY not in repr(err.value)
    assert err.value.__cause__ is None
    assert err.value.__suppress_context__


@pytest.mark.parametrize("exc", [aiohttp.ClientError, TimeoutError])
async def test_network_errors(hass, aioclient_mock, exc) -> None:
    """Network errors and timeouts are connection errors."""
    aioclient_mock.get(HOUSES_URL, exc=exc)
    client = HouseFlowClient(async_get_clientsession(hass), URL, API_KEY)
    with pytest.raises(HouseFlowConnectionError):
        await client.async_get_houses()
