from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from .._types import Record
from .._validation import assert_positive_id
from ..constants import ALL_EVENTS, WebhookEndpointStatus
from ..errors import TassiInvalidParametersError
from ._resource import Resource

_PATH = "/webhook_endpoints"


class WebhookEndpoints(Resource):
    def list(self) -> Record:
        """{webhook_endpoints: [...]}"""
        return self._transport.request("GET", _PATH)

    def create(
        self,
        url: str,
        *,
        enabled_events: Sequence[str] | None = None,
        description: str | None = None,
        idempotency_key: str | None = None,
    ) -> Record:
        """{webhook_endpoint: {..., secret}}. Subscribes to every event unless enabled_events is given.

        Only this response holds the full secret.
        """
        if not url.startswith("https://"):
            raise TassiInvalidParametersError(["A webhook URL must start with https://"])
        if isinstance(enabled_events, str):
            raise TassiInvalidParametersError(["enabled_events must be a list of event names, not a string."])
        body: Record = {
            "url": url,
            "enabled_events": list(enabled_events if enabled_events is not None else ALL_EVENTS),
        }
        if description is not None:
            body["description"] = description
        return self._transport.request("POST", _PATH, body=body, idempotency_key=self._key(idempotency_key))

    def get(self, id: int) -> Record:
        """{webhook_endpoint: {...}}"""
        return self._transport.request("GET", f"{_PATH}/{assert_positive_id(id)}")

    def update(self, id: int, changes: Mapping[str, Any]) -> Record:
        """Changes the url, enabled_events, description or status."""
        return self._transport.request("PATCH", f"{_PATH}/{assert_positive_id(id)}", body=changes, retryable=True)

    def enable(self, id: int) -> Record:
        """Re-enables an endpoint disabled after 3 days of failures."""
        return self.update(id, {"status": WebhookEndpointStatus.ENABLED})

    def delete(self, id: int) -> None:
        self._transport.request("DELETE", f"{_PATH}/{assert_positive_id(id)}", retryable=True)

    def roll_secret(self, id: int, *, idempotency_key: str | None = None) -> Record:
        """New secret, active at once: verify with both the old and the new one during the switch."""
        return self._transport.request(
            "POST", f"{_PATH}/{assert_positive_id(id)}/roll_secret", idempotency_key=self._key(idempotency_key)
        )

    def test(self, id: int) -> Record:
        """Sends a signed "ping" event right away, without retries."""
        return self._transport.request("POST", f"{_PATH}/{assert_positive_id(id)}/test", retryable=False)
