"""Checks done before calling the API, so you get every problem at once and in plain words."""

from __future__ import annotations

import math
from collections.abc import Mapping
from decimal import Decimal
from typing import Any

from .constants import Currency
from .errors import TassiInvalidParametersError

_REQUIRED_CUSTOMER_FIELDS: list[tuple[str, str]] = [
    ("firstname", "first name"),
    ("lastname", "last name"),
    ("email", "email"),
    ("phone_number", "phone number"),
    ("address", "address"),
]


def validate_shipment_params(params: Mapping[str, Any], international: bool) -> None:
    problems: list[str] = []
    if params.get("pickup_point_id") is None and params.get("pickup_point") is None:
        problems.append("The pickup point is required.")
    problems.extend(_customer_problems(params))
    problems.extend(_package_problems(params, international))
    if problems:
        raise TassiInvalidParametersError(problems)


def assert_positive_id(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise TassiInvalidParametersError(["An ID must be a positive integer."])
    return int(value)


def _customer_problems(params: Mapping[str, Any]) -> list[str]:
    # An existing Tassi customer replaces the inline customer details.
    if params.get("customer_id") is not None:
        return []
    customer = params.get("customer")
    if not isinstance(customer, Mapping):
        return ["The customer is required."]
    problems = []
    for field, label in _REQUIRED_CUSTOMER_FIELDS:
        if _is_blank(customer.get(field)):
            suffix = ", even with GPS coordinates" if field == "address" else ""
            problems.append(f"Customer: {label} is required{suffix}.")
    return problems


def _package_problems(params: Mapping[str, Any], international: bool) -> list[str]:
    parcel = params.get("package")
    if not isinstance(parcel, Mapping):
        return ["The package is required."]
    problems: list[str] = []
    if not is_positive_number(parcel.get("weight")):
        problems.append("The package weight must be greater than 0 kg.")
    currency = parcel.get("currency")
    if currency is not None and str(currency).upper() != Currency.EUR:
        problems.append("Only the euro (EUR) is accepted.")
    items = parcel.get("items")
    if not isinstance(items, (list, tuple)) or len(items) == 0:
        problems.append("The package must contain at least one item.")
    else:
        for index, item in enumerate(items, start=1):
            problems.extend(_item_problems(item, index, international))
    return problems


def _item_problems(item: Any, position: int, international: bool) -> list[str]:
    if not isinstance(item, Mapping):
        return [f"Item {position}: invalid format."]
    problems: list[str] = []
    if _is_blank(item.get("description")):
        problems.append(f"Item {position}: description is required.")
    quantity = item.get("quantity")
    if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity < 1:
        problems.append(f"Item {position}: quantity must be an integer of at least 1.")
    unit_value = item.get("unit_value")
    number = _as_number(unit_value)
    if number is None or number < 0:
        problems.append(f"Item {position}: unit value is required.")
    # Customs need the HS code of every item crossing a border.
    if international and _is_blank(item.get("hs_code")):
        problems.append(f"Item {position}: HS code is required for an international shipment.")
    return problems


def _as_number(value: Any) -> float | None:
    """The value as a finite number, or None. Accepts int, float, Decimal and numeric strings, like PHP's is_numeric."""
    if isinstance(value, bool) or not isinstance(value, (int, float, Decimal, str)):
        return None
    try:
        number = float(value)
    except ValueError:
        return None
    return number if math.isfinite(number) else None


def is_positive_number(value: Any) -> bool:
    number = _as_number(value)
    return number is not None and number > 0


def _is_blank(value: Any) -> bool:
    return value is None or str(value).strip() == ""
