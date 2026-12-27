"""A small JSON client with a timeout and a few retries."""

import time
from typing import Any

import httpx

from solarsight.errors import SourceError

RETRY_STATUS = {429, 500, 502, 503, 504}


class JsonClient:
    def __init__(
        self,
        user_agent: str,
        timeout: float,
        attempts: int = 3,
        transport: httpx.BaseTransport | None = None,
        pause: float = 1.0,
    ) -> None:
        self._attempts = attempts
        self._pause = pause
        self._client = httpx.Client(
            headers={"User-Agent": user_agent, "Accept": "application/json"},
            timeout=timeout,
            transport=transport,
        )

    def get(self, source: str, url: str, params: dict[str, Any] | None = None) -> Any:
        return self._send(source, "GET", url, params=params)

    def post_form(self, source: str, url: str, data: dict[str, str]) -> Any:
        return self._send(source, "POST", url, data=data)

    def close(self) -> None:
        self._client.close()

    def _send(self, source: str, method: str, url: str, **options: Any) -> Any:
        reason = "no answer"
        for attempt in range(self._attempts):
            if attempt:
                time.sleep(self._pause * 2 ** (attempt - 1))
            try:
                response = self._client.request(method, url, **options)
            except httpx.TransportError as error:
                reason = f"no answer ({type(error).__name__})"
                continue
            if response.status_code in RETRY_STATUS:
                reason = f"HTTP {response.status_code}"
                continue
            if response.is_error:
                raise SourceError(source, f"HTTP {response.status_code}")
            try:
                return response.json()
            except ValueError as error:
                raise SourceError(source, "the answer is not JSON") from error
        raise SourceError(source, reason)
