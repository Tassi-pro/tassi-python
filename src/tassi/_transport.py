"""HTTP transport: authentication, timeouts, retries with backoff and error mapping."""

from __future__ import annotations

import json
import random
import time
from collections.abc import Callable
from decimal import Decimal
from typing import Any

import httpx

from ._types import Record
from .errors import TassiApiError, TassiError, TassiNetworkError

#: Statuses worth an automatic retry. 409 too, but only for a request sent with an Idempotency-Key.
_RETRYABLE_STATUSES = frozenset({429, 500, 502, 503, 504})
_BACKOFF_BASE_SECONDS = 0.5
_BACKOFF_MAX_SECONDS = 8.0
_BACKOFF_JITTER = 0.2
#: Upper bound for any wait, including a server-sent Retry-After.
_MAX_WAIT_SECONDS = 30.0
_NETWORK_ERRORS = (httpx.TimeoutException, httpx.NetworkError, httpx.RemoteProtocolError)


class HttpTransport:
    def __init__(
        self,
        *,
        api_key: str,
        base_url: str,
        user_agent: str,
        timeout: float,
        max_retries: int,
        http_client: httpx.Client | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._api_key = api_key
        self._base_url = base_url
        self._user_agent = user_agent
        self._max_retries = max_retries
        self._http = http_client or httpx.Client(timeout=timeout)
        self._sleep = sleep

    def close(self) -> None:
        self._http.close()

    def request(
        self,
        method: str,
        path: str,
        *,
        query: dict[str, Any] | None = None,
        body: Any = None,
        idempotency_key: str | None = None,
        authenticated: bool = True,
        retryable: bool | None = None,
    ) -> Record:
        """Sends a request and returns the decoded JSON.

        retryable: True if the call can be safely replayed. Default: GET, or a write with an Idempotency-Key.
        """
        with_key = idempotency_key is not None
        if retryable is None:
            retryable = method == "GET" or with_key
        params = {name: value for name, value in (query or {}).items() if value is not None}
        headers = self._build_headers(body is not None, idempotency_key, authenticated)
        content = _encode_body(body)

        attempt = 0
        while True:
            attempt += 1
            can_retry = retryable and attempt <= self._max_retries
            try:
                response = self._http.request(
                    method, self._base_url + path, params=params or None, headers=headers, content=content
                )
            except _NETWORK_ERRORS as error:
                # Only real network failures (timeout, DNS, connection reset) are worth retrying.
                if not can_retry:
                    raise TassiNetworkError(f"Cannot reach the Tassi API: {error}") from error
                self._wait(attempt, None)
                continue
            except httpx.HTTPError as error:
                # Malformed request, invalid URL...: sending it again would fail the same way.
                raise TassiError(f"Request rejected by the HTTP client: {error}") from error

            status = response.status_code
            if 200 <= status < 300:
                return _decode(response.text)
            # A replayed DELETE answering 404: an earlier attempt deleted it, only its response was lost.
            if status == 404 and method == "DELETE" and attempt > 1:
                return {}
            # 409 = same Idempotency-Key still in progress: worth waiting for, but only then.
            retryable_status = status in _RETRYABLE_STATUSES or (status == 409 and with_key)
            if not (can_retry and retryable_status):
                raise TassiApiError.from_response(status, response.text, with_key)
            self._wait(attempt, response)

    def _build_headers(self, has_body: bool, idempotency_key: str | None, authenticated: bool) -> dict[str, str]:
        headers = {"Accept": "application/json", "User-Agent": self._user_agent}
        if authenticated:
            headers["Authorization"] = f"Bearer {self._api_key}"
        if idempotency_key is not None:
            headers["Idempotency-Key"] = idempotency_key
        if has_body:
            headers["Content-Type"] = "application/json"
        return headers

    def _wait(self, attempt: int, response: httpx.Response | None) -> None:
        """0.5 s, 1 s, 2 s... capped at 8 s, +-20 % jitter; or the Retry-After delay when given."""
        retry_after = response.headers.get("Retry-After", "") if response is not None else ""
        if retry_after.isascii() and retry_after.isdigit():
            delay = float(retry_after)
        else:
            backoff = min(_BACKOFF_MAX_SECONDS, _BACKOFF_BASE_SECONDS * 2 ** (attempt - 1))
            delay = backoff * (1 - _BACKOFF_JITTER + random.random() * 2 * _BACKOFF_JITTER)
        self._sleep(min(delay, _MAX_WAIT_SECONDS))


def _encode_body(body: Any) -> bytes | None:
    if body is None:
        return None
    try:
        return json.dumps(body, ensure_ascii=False, separators=(",", ":"), default=_json_default).encode("utf-8")
    except (TypeError, ValueError) as error:
        raise TassiError(f"Request body could not be encoded as JSON: {error}") from error


def _json_default(value: Any) -> str:
    # The API returns decimals as strings, and a JSON number would lose Decimal precision.
    if isinstance(value, Decimal):
        return str(value)
    raise TypeError(f"Object of type {type(value).__name__} is not JSON serializable")


def _decode(text: str) -> Record:
    if text.strip() == "":
        return {}
    try:
        data = json.loads(text)
    except ValueError as error:
        raise TassiError("Unreadable API response (invalid JSON).") from error
    return data if isinstance(data, dict) else {"value": data}
