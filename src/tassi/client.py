"""Entry point. One client per Tassi account, no global state. Server-side only: it needs your secret key."""

from __future__ import annotations

import platform
import re
from types import TracebackType
from typing import Any, Callable, Dict, Optional, Type

import httpx

from ._transport import HttpTransport
from ._types import Record
from ._version import __version__
from .constants import Environment
from .errors import TassiInvalidParametersError
from .resources import Labels, PickupPoints, Rates, Shipments, Tracking, Wallet, WebhookEndpoints

SECRET_KEY_PREFIX = "tassi_sec_"
SANDBOX_URL = "https://sandbox-api.tassi.pro"
PRODUCTION_URL = "https://api.tassi.pro"
DEFAULT_TIMEOUT = 10.0
DEFAULT_MAX_RETRIES = 2

_BASE_URLS = {Environment.SANDBOX: SANDBOX_URL, Environment.PRODUCTION: PRODUCTION_URL}
_KEY_PATTERN = re.compile(r"^[A-Za-z0-9_-]+$")


def is_secret_api_key(api_key: str) -> bool:
    """A secret key, with no inner space or line break (it would end up, in clear, in a header error)."""
    key = api_key.strip()
    return key.startswith(SECRET_KEY_PREFIX) and _KEY_PATTERN.match(key) is not None


class TassiClient:
    rates: Rates
    shipments: Shipments
    labels: Labels
    tracking: Tracking
    pickup_points: PickupPoints
    webhook_endpoints: WebhookEndpoints
    wallet: Wallet

    def __init__(
        self,
        api_key: str,
        *,
        environment: str = Environment.SANDBOX,
        timeout: float = DEFAULT_TIMEOUT,
        max_retries: int = DEFAULT_MAX_RETRIES,
        user_agent_suffix: Optional[str] = None,
        # Internal, not part of the public API: Tassi staging and tests only.
        _base_url: Optional[str] = None,
        _http_client: Optional[httpx.Client] = None,
        _sleep: Optional[Callable[[float], None]] = None,
    ) -> None:
        """
        api_key: your secret key (tassi_sec_...). Read it from the environment.
        environment: "sandbox" (default) or "production".
        timeout: seconds per request.
        max_retries: retries on network errors, 429 and 5xx. Writes are retried only with an idempotency key.
        user_agent_suffix: appended to the User-Agent, e.g. "my-plugin/1.2.0".
        """
        api_key = api_key.strip() if isinstance(api_key, str) else ""
        if not is_secret_api_key(api_key):
            raise TassiInvalidParametersError(['Invalid API key: only a secret key "tassi_sec_..." is accepted.'])
        if environment not in _BASE_URLS:
            raise TassiInvalidParametersError(['environment must be "sandbox" or "production".'])
        base_url = (_base_url or _BASE_URLS[environment]).rstrip("/")
        if not base_url.startswith("https://"):
            raise TassiInvalidParametersError(["The API URL must be an https URL."])
        if not timeout > 0:
            raise TassiInvalidParametersError(["timeout must be positive."])
        if isinstance(max_retries, bool) or not isinstance(max_retries, int) or max_retries < 0:
            raise TassiInvalidParametersError(["max_retries must be a non-negative integer."])

        user_agent = " ".join(
            part
            for part in (f"tassi-python/{__version__}", f"Python/{platform.python_version()}", user_agent_suffix)
            if part
        )
        kwargs: Dict[str, Any] = {} if _sleep is None else {"sleep": _sleep}
        self._transport = HttpTransport(
            api_key=api_key,
            base_url=base_url,
            user_agent=user_agent,
            timeout=timeout,
            max_retries=max_retries,
            http_client=_http_client,
            **kwargs,
        )
        self.rates = Rates(self._transport)
        self.shipments = Shipments(self._transport)
        self.labels = Labels(self._transport)
        self.tracking = Tracking(self._transport)
        self.pickup_points = PickupPoints(self._transport)
        self.webhook_endpoints = WebhookEndpoints(self._transport)
        self.wallet = Wallet(self._transport)

    def request(
        self,
        method: str,
        path: str,
        *,
        query: Optional[Dict[str, Any]] = None,
        body: Any = None,
        idempotency_key: Optional[str] = None,
        retryable: Optional[bool] = None,
    ) -> Record:
        """Direct call to an operation the library does not expose yet."""
        return self._transport.request(
            method.upper(),
            "/" + path.lstrip("/"),
            query=query,
            body=body,
            idempotency_key=idempotency_key,
            retryable=retryable,
        )

    def close(self) -> None:
        """Releases the HTTP connections."""
        self._transport.close()

    def __enter__(self) -> TassiClient:
        return self

    def __exit__(
        self,
        exc_type: Optional[Type[BaseException]],
        exc: Optional[BaseException],
        traceback: Optional[TracebackType],
    ) -> None:
        self.close()
