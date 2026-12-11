from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Optional

from .._types import Record
from .._validation import assert_positive_id, validate_shipment_params
from ._resource import Resource


class Shipments(Resource):
    """create() returns the delivery options; confirm() with the route.id of the chosen option holds the funds.

    Warning: in delivery_options, `cost` is the price WITHOUT the commission.
    The amount held is the `total_price` from rates.get() for the same option.
    """

    def create(
        self, params: Mapping[str, Any], *, idempotency_key: Optional[str] = None, international: bool = False
    ) -> Record:
        """Creates the shipment: {shipment, delivery_options}.

        international: True if destination and pickup are in different countries (an HS code is then required).
        """
        validate_shipment_params(params, international)
        return self._transport.request("POST", "/shipments", body=params, idempotency_key=self._key(idempotency_key))

    def confirm(self, route_id: int, *, idempotency_key: Optional[str] = None) -> Record:
        """Picks an option and holds its price on the wallet."""
        return self._transport.request(
            "POST",
            "/shipments/confirm",
            body={"route_id": assert_positive_id(route_id)},
            idempotency_key=self._key(idempotency_key),
        )

    def cancel(self, id: int, *, reason: Optional[str] = None, idempotency_key: Optional[str] = None) -> Record:
        """Cancels before the package departs; the held funds are released."""
        return self._transport.request(
            "POST",
            f"/shipments/{assert_positive_id(id)}/cancel",
            body={"reason": reason} if reason is not None else None,
            idempotency_key=self._key(idempotency_key),
        )

    def get(self, id: int) -> Record:
        """{package: {...}}"""
        return self._transport.request("GET", f"/packages/{assert_positive_id(id)}")

    def search(
        self, *, query: Optional[str] = None, page: Optional[int] = None, per_page: Optional[int] = None
    ) -> Record:
        """{data: [...], pagination: {...}}"""
        return self._transport.request(
            "GET", "/shipments/search", query={"q": query, "page": page, "per_page": per_page}
        )

    @staticmethod
    def find_option(response: Mapping[str, Any], option_type: str) -> Optional[Record]:
        """The delivery option of one type in a create() response. Never charge its `cost`."""
        for option in response.get("delivery_options") or []:
            if isinstance(option, dict) and option.get("option_type") == option_type:
                return option
        return None
