from __future__ import annotations

import json

import pytest

from tassi import (
    TassiApiError,
    TassiAuthenticationError,
    TassiConflictError,
    TassiIdempotencyError,
    TassiInvalidRequestError,
    TassiNotFoundError,
    TassiPermissionError,
    TassiRateLimitError,
    TassiServerError,
    TassiUnprocessableEntityError,
)


def test_reads_a_simple_message() -> None:
    e = TassiApiError.from_response(404, '{"message":"Shipment not found","errors":{}}')

    assert isinstance(e, TassiNotFoundError)
    assert e.messages == ["Shipment not found"]
    assert str(e) == "Shipment not found"


def test_reads_a_list_of_messages() -> None:
    e = TassiApiError.from_response(422, '{"message":["Name missing",null,42,["nested"]]}')

    assert isinstance(e, TassiUnprocessableEntityError)
    assert e.messages == ["Name missing", "42"]
    assert str(e) == "Name missing; 42"


def test_adds_the_error_details_which_carry_the_real_reason() -> None:
    # Real sandbox answer for an international parcel without HS code.
    e = TassiApiError.from_response(
        400,
        json.dumps(
            {
                "message": "Package invalid",
                "errors": {
                    "base": ["every item must carry an HS code for international shipments"],
                    "weight": ["must be positive"],
                },
                "model": "Package",
            }
        ),
    )

    assert (
        str(e)
        == "Package invalid: every item must carry an HS code for international shipments; weight: must be positive"
    )
    assert e.model == "Package"
    assert e.errors["weight"] == ["must be positive"]


def test_handles_a_body_that_is_not_json() -> None:
    e = TassiApiError.from_response(502, "<html>Bad gateway</html>")

    assert isinstance(e, TassiServerError)
    assert str(e) == "HTTP error 502 returned by the Tassi API"
    assert e.response_body == "<html>Bad gateway</html>"


@pytest.mark.parametrize(
    ("status", "with_key", "error_class"),
    [
        (404, False, TassiNotFoundError),
        (422, False, TassiUnprocessableEntityError),
        (409, False, TassiConflictError),
        (409, True, TassiIdempotencyError),
        (503, False, TassiServerError),
    ],
)
def test_maps_a_status_to_its_class(status: int, with_key: bool, error_class: type[TassiApiError]) -> None:
    e = TassiApiError.from_response(status, "{}", with_key)

    assert type(e) is error_class
    assert isinstance(e, TassiApiError)


@pytest.mark.parametrize(
    ("status", "error_class"),
    [
        (400, TassiInvalidRequestError),
        (401, TassiAuthenticationError),
        (403, TassiPermissionError),
        (429, TassiRateLimitError),
    ],
)
def test_maps_the_other_statuses(status: int, error_class: type[TassiApiError]) -> None:
    assert isinstance(TassiApiError.from_response(status, "{}"), error_class)


def test_an_unlisted_status_is_a_plain_api_error() -> None:
    assert type(TassiApiError.from_response(418, "{}")) is TassiApiError


def test_an_idempotency_error_is_a_temporary_conflict() -> None:
    e = TassiApiError.from_response(409, "{}", True)

    assert isinstance(e, TassiConflictError)
    assert e.is_temporary is True
    assert TassiApiError.from_response(409, "{}").is_temporary is False
