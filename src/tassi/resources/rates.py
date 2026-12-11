from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Optional

from .._types import Record
from .._validation import validate_rates_params
from ._resource import Resource


class Rates(Resource):
    def get(self, params: Mapping[str, Any]) -> Record:
        """Rates of every option: {rates, weights, international}.

        The total_price of each option is the amount to charge: it is held on the wallet at confirmation.
        """
        validate_rates_params(params)
        # Creates nothing: safe to retry without an idempotency key.
        return self._transport.request("POST", "/rates", body=params, retryable=True)

    @staticmethod
    def find(response: Mapping[str, Any], option_type: str) -> Optional[Record]:
        """The rate of one option type in a get() response."""
        for rate in response.get("rates") or []:
            if isinstance(rate, dict) and rate.get("option_type") == option_type:
                return rate
        return None
