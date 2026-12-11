"""Checks done before calling the API, so you get every problem at once and in plain words."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, List, Optional, Tuple

from .constants import Currency
from .errors import TassiInvalidParametersError

_WEIGHT_PROBLEM = "The parcel weight must be greater than 0 kg."
_PICKUP_POINT_PROBLEM = "The pickup point is required."
_REQUIRED_CUSTOMER_FIELDS: List[Tuple[str, str]] = [
    ("firstname", "first name"),
    ("lastname", "last name"),
    ("email", "email"),
    ("phone_number", "phone number"),
    ("address", "address"),
]


def validate_rates_params(params: Mapping[str, Any]) -> None:
    problems: List[str] = []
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


def _pickup_point_problems(params: Mapping[str, Any]) -> List[str]:
    if params.get("pickup_point_id") is None and params.get("pickup_point") is None:
        return [_PICKUP_POINT_PROBLEM]
    return []


def _customer_problems(params: Mapping[str, Any]) -> List[str]:
    # An existing Tassi customer replaces the inline customer details.
    if params.get("customer_id") is not None:
        return []
    customer = params.get("customer")
    if not isinstance(customer, Mapping):
        return ["The recipient is required."]
    problems = []
    for field, label in _REQUIRED_CUSTOMER_FIELDS:
        if _is_blank(customer.get(field)):
            suffix = ", even with GPS coordinates" if field == "address" else ""
            problems.append(f"Recipient: {label} is required{suffix}.")
    return problems


def _package_problems(params: Mapping[str, Any], international: bool) -> List[str]:
    parcel = params.get("package")
    if not isinstance(parcel, Mapping):
        return ["The parcel is required."]
    problems: List[str] = []
    if not _is_positive_number(parcel.get("weight")):
        problems.append(_WEIGHT_PROBLEM)
    currency = parcel.get("currency")
    if currency is not None and str(currency).upper() != Currency.EUR:
        problems.append("Only the euro (EUR) is accepted.")
    items = parcel.get("items")
    if not isinstance(items, (list, tuple)) or len(items) == 0:
        problems.append("The parcel must contain at least one item.")
    else:
        for index, item in enumerate(items, start=1):
            problems.extend(_item_problems(item, index, international))
    return problems


def _item_problems(item: Any, position: int, international: bool) -> List[str]:
    if not isinstance(item, Mapping):
        return [f"Item {position}: invalid format."]
    problems: List[str] = []
    if _is_blank(item.get("description")):
        problems.append(f"Item {position}: the description is required.")
    quantity: Optional[Any] = item.get("quantity")
    if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity < 1:
        problems.append(f"Item {position}: the quantity must be an integer of at least 1.")
    unit_value = item.get("unit_value")
    if isinstance(unit_value, bool) or not isinstance(unit_value, (int, float)) or unit_value < 0:
        problems.append(f"Item {position}: the unit value is required.")
    # Customs need the HS code of every item crossing a border.
    if international and _is_blank(item.get("hs_code")):
        problems.append(f"Item {position}: the HS code is required for an international shipment.")
    return problems


def _is_positive_number(value: Any) -> bool:
    return not isinstance(value, bool) and isinstance(value, (int, float)) and value > 0


def _is_blank(value: Any) -> bool:
    return value is None or str(value).strip() == ""


def _throw_if_any(problems: List[str]) -> None:
    if problems:
        raise TassiInvalidParametersError(problems)
