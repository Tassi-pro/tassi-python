"""Amounts as decimal strings ("11.35"), never as floats.

The API returns most amounts as strings. The wallet balances it returns as numbers
are converted by the library with `Amount.normalize()`.
"""

from __future__ import annotations

import re
from decimal import ROUND_HALF_UP, Decimal
from typing import Any, Optional

_CENTS_PER_UNIT = 100
_MAX_DECIMALS = 2
_AMOUNT_PATTERN = re.compile(r"^(-?)(\d+)(?:\.(\d+))?$")


class Amount:
    @staticmethod
    def normalize(value: Any) -> Optional[str]:
        """Converts an amount received from the API to a string. Numbers are rounded to the cent."""
        if value is None:
            return None
        if isinstance(value, str):
            return value
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise TypeError(f"Unexpected amount: {type(value).__name__}")
        # str() keeps the shortest repr of a float, so 988.65 does not become 988.6499999...
        cents = int((Decimal(str(value)) * _CENTS_PER_UNIT).quantize(Decimal(1), rounding=ROUND_HALF_UP))
        return Amount.from_cents(cents)

    @staticmethod
    def to_cents(amount: str) -> int:
        """ "11.35" -> 1135. Compare or add amounts without floats."""
        match = _AMOUNT_PATTERN.match(amount.strip())
        if match is None:
            raise ValueError(f'Invalid amount: "{amount}"')
        sign, units, raw_decimals = match.group(1), match.group(2), match.group(3) or ""
        decimals = raw_decimals.rstrip("0")
        if len(decimals) > _MAX_DECIMALS:
            raise ValueError(f'Amount with more than 2 decimals: "{amount}"')
        cents = int(units) * _CENTS_PER_UNIT + int(decimals.ljust(_MAX_DECIMALS, "0"))
        return -cents if sign == "-" else cents

    @staticmethod
    def from_cents(cents: int) -> str:
        """1135 -> "11.35"."""
        sign = "-" if cents < 0 else ""
        units, rest = divmod(abs(cents), _CENTS_PER_UNIT)
        return f"{sign}{units}.{rest:02d}"

    @staticmethod
    def equals(a: str, b: str) -> bool:
        """ "11.3" equals "11.30"."""
        return Amount.to_cents(a) == Amount.to_cents(b)
