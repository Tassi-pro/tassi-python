from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from .._types import Record
from .._validation import is_positive_number
from ..errors import TassiInvalidParametersError
from ._resource import Resource


class Rates(Resource):
    def get(self, params: Mapping[str, Any]) -> Record:
        """Rates of every option: {rates, weights, international}.

        The total_price of each option is the amount to charge: it is held on the wallet at confirmation.
        """
        problems: list[str] = []
        if not params.get("pickup_point_id"):
            problems.append("The pickup point is required.")
        destination = params.get("destination")
        if not isinstance(destination, Mapping) or not destination.get("country_code"):
            problems.append("The destination country is required.")
        package = params.get("package")
        if not is_positive_number(package.get("weight") if isinstance(package, Mapping) else None):
            problems.append("The package weight must be greater than 0 kg.")
        if problems:
            raise TassiInvalidParametersError(problems)
        # Creates nothing: safe to retry without an idempotency key.
        return self._transport.request("POST", "/rates", body=params, retryable=True)

    @staticmethod
    def find(response: Mapping[str, Any], option_type: str) -> Record | None:
        """The rate of one option type in a get() response."""
        for rate in response.get("rates") or []:
            if isinstance(rate, dict) and rate.get("option_type") == option_type:
                return rate
        return None
