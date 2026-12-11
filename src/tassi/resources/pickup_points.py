from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Optional

from .._types import Record
from .._validation import assert_positive_id
from ._resource import Resource

_PATH = "/marketplace_module/pickup_points"


class PickupPoints(Resource):
    def list(self, *, page: Optional[int] = None, serviceable_only: bool = False) -> Record:
        """{pickup_points: [...], meta: {...}}. serviceable_only: only the points a carrier currently serves."""
        return self._transport.request(
            "GET", _PATH, query={"page": page, "serviceable": "1" if serviceable_only else None}
        )

    def get(self, id: int) -> Record:
        """{pickup_point: {...}}"""
        return self._transport.request("GET", f"{_PATH}/{assert_positive_id(id)}")

    def create(self, pickup_point: Mapping[str, Any], *, idempotency_key: Optional[str] = None) -> Record:
        """name, address, city and country_id are required. Give latitude and longitude."""
        return self._transport.request(
            "POST", _PATH, body={"pickup_point": pickup_point}, idempotency_key=self._key(idempotency_key)
        )

    def update(self, id: int, pickup_point: Mapping[str, Any]) -> Record:
        # A PUT sets the same values again: safe to replay.
        return self._transport.request(
            "PUT", f"{_PATH}/{assert_positive_id(id)}", body={"pickup_point": pickup_point}, retryable=True
        )

    def delete(self, id: int) -> Record:
        return self._transport.request("DELETE", f"{_PATH}/{assert_positive_id(id)}", retryable=True)
