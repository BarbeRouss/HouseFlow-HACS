"""HTTP client for the HouseFlow API. The only module that talks to the API."""

from __future__ import annotations

import aiohttp

from .const import REQUEST_TIMEOUT


class HouseFlowError(Exception):
    """Base error of the HouseFlow client."""


class HouseFlowAuthError(HouseFlowError):
    """The API key was refused (401 or 403)."""


class HouseFlowConnectionError(HouseFlowError):
    """The API is unreachable or did not answer like HouseFlow."""


class HouseFlowClient:
    """Minimal client for the HouseFlow API (X-API-Key authentication)."""

    def __init__(
        self, session: aiohttp.ClientSession, base_url: str, api_key: str
    ) -> None:
        """Initialize the client."""
        self._session = session
        self._base_url = base_url
        self._api_key = api_key

    async def async_get_houses(self) -> dict:
        """Call GET /api/v1/houses and return the decoded payload.

        Exceptions raised here carry a fixed message and are raised with
        `from None`: the repr of aiohttp errors contains the request headers,
        hence the API key.
        """
        try:
            async with self._session.get(
                f"{self._base_url}/api/v1/houses",
                headers={"X-API-Key": self._api_key},
                timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT),
                allow_redirects=False,  # never forward the key to another host
            ) as response:
                if response.status in (401, 403):
                    raise HouseFlowAuthError("API key refused") from None
                if response.status != 200:
                    raise HouseFlowConnectionError(
                        f"Unexpected HTTP status {response.status}"
                    ) from None
                payload = await response.json()
        except HouseFlowError:
            raise
        except (aiohttp.ClientError, TimeoutError, ValueError):
            raise HouseFlowConnectionError("Cannot reach the HouseFlow API") from None

        if not isinstance(payload, dict) or not isinstance(
            payload.get("houses"), list
        ):
            raise HouseFlowConnectionError("Not a HouseFlow response") from None
        return payload
