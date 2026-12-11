"""Checks done before calling the API, so you get every problem at once and in plain words."""

from __future__ import annotations

import math
from collections.abc import Mapping
from decimal import Decimal
from typing import Any

from .constants import Currency
from .errors import TassiInvalidParametersError

_WEIGHT_PROBLEM = "The package weight must be greater than 0 kg."
_PICKUP_POINT_PROBLEM = "The pickup point is required."
_REQUIRED_CUSTOMER_FIELDS: list[tuple[str, str]] = [
    ("firstname", "first name"),
    ("lastname", "last name"),
    ("email", "email"),
    ("phone_number", "phone number"),
    ("address", "address"),
]


def validate_rates_params(params: Mapping[str, Any]) -> None:
    problems: list[str] = []
    if not params.get("pickup_point_id"):
        problems.append(_PICKUP_POINT_PROBLEM)
    destination = params.get("destination")
    if not isinstance(destination, Mapping) or not destination.get("country_code"):
        problems.append("The destination country is required.")
    parcel = params.get("package")
    if not _is_positive_number(parcel.get("weight") if isinstance(parcel, Mapping) else None):
        problems.append(_WEIGHT_PROBLEM)
    _throw_if_any(problems)


def validate_shipment_params(params: Mapping[str, Any], international: bool) -> None:
    _throw_if_any(
        [
            *_pickup_point_problems(params),
            *_customer_problems(params),
            *_package_problems(params, international),
        ]
    )


def assert_positive_id(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise TassiInvalidParametersError(["An ID must be a positive integer."])
    return int(value)


def _pickup_point_problems(params: Mapping[str, Any]) -> list[str]:
    if params.get("pickup_point_id") is None and params.get("pickup_point") is None:
        return [_PICKUP_POINT_PROBLEM]
    return []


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
    if not _is_positive_number(parcel.get("weight")):
        problems.append(_WEIGHT_PROBLEM)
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
    quantity: Any | None = item.get("quantity")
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


def _is_positive_number(value: Any) -> bool:
    number = _as_number(value)
    return number is not None and number > 0


def _is_blank(value: Any) -> bool:
    return value is None or str(value).strip() == ""


def _throw_if_any(problems: list[str]) -> None:
    if problems:
        raise TassiInvalidParametersError(problems)
