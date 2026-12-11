"""Every error extends TassiError; API errors extend TassiApiError, one subclass per status."""

from __future__ import annotations

import json
from typing import Any


class TassiError(Exception):
    """Parent of every error raised by the library."""


class TassiApiError(TassiError):
    """The API answered with an error status. API format: {message, errors, model}."""

    def __init__(
        self,
        message: str,
        status: int,
        messages: list[str] | None = None,
        errors: dict[str, Any] | None = None,
        model: str | None = None,
        response_body: str = "",
    ) -> None:
        super().__init__(message)
        self.status = status
        self.messages = messages or []
        self.errors = errors or {}
        self.model = model
        self.response_body = response_body

    @property
    def is_temporary(self) -> bool:
        """True when the same request may succeed later."""
        return False

    @staticmethod
    def from_response(status: int, body: str, with_idempotency_key: bool = False) -> TassiApiError:
        messages, errors, model = _parse_error_body(body)
        summary = "; ".join(messages) if messages else f"HTTP error {status} returned by the Tassi API"
        # The details carry the real reason: "Package invalid" alone says nothing.
        # {base: ["..."], weight: ["..."]} -> ["...", "weight: ..."]
        details = [
            detail if field == "base" else f"{field}: {detail}"
            for field, raw in errors.items()
            for detail in _read_messages(raw)
        ]
        message = f"{summary}: {'; '.join(details)}" if details else summary
        error_class: type[TassiApiError]
        if status == 409:
            error_class = TassiIdempotencyError if with_idempotency_key else TassiConflictError
        elif status >= 500:
            error_class = TassiServerError
        else:
            error_class = _CLASS_BY_STATUS.get(status, TassiApiError)
        return error_class(message, status, messages, errors, model, body)


class TassiInvalidRequestError(TassiApiError):
    """The request is invalid (400)."""


class TassiAuthenticationError(TassiApiError):
    """Missing or invalid API key (401)."""


class TassiPermissionError(TassiApiError):
    """The key may not do this (403)."""


class TassiNotFoundError(TassiApiError):
    """The resource does not exist (404)."""


class TassiConflictError(TassiApiError):
    """The current state forbids the operation (e.g. a disabled webhook endpoint)."""


class TassiIdempotencyError(TassiConflictError):
    """The same Idempotency-Key is still being processed: retry later with the same key."""

    @property
    def is_temporary(self) -> bool:
        return True


class TassiUnprocessableEntityError(TassiApiError):
    """Business rule: no route, insufficient funds..."""


class TassiRateLimitError(TassiApiError):
    """Too many requests (429)."""

    @property
    def is_temporary(self) -> bool:
        return True


class TassiServerError(TassiApiError):
    """The Tassi API failed (5xx)."""

    @property
    def is_temporary(self) -> bool:
        return True


class TassiNetworkError(TassiError):
    """No answer: network down or timeout, after the retries.

    A creation may have succeeded: retry with the same idempotency key.
    """


class TassiInvalidParametersError(TassiError):
    """Parameters rejected before the call. `problems` lists them all, in plain words."""

    def __init__(self, problems: list[str]) -> None:
        super().__init__(" ".join(problems))
        self.problems = problems


class TassiSignatureVerificationError(TassiError):
    """Webhook signature missing, invalid or too old."""


_CLASS_BY_STATUS: dict[int, type[TassiApiError]] = {
    400: TassiInvalidRequestError,
    401: TassiAuthenticationError,
    403: TassiPermissionError,
    404: TassiNotFoundError,
    422: TassiUnprocessableEntityError,
    429: TassiRateLimitError,
}


def _parse_error_body(body: str) -> tuple[list[str], dict[str, Any], str | None]:
    try:
        data = json.loads(body)
    except ValueError:
        # Non-JSON body (an HTML error page, for instance): the default message is used.
        return [], {}, None
    if not isinstance(data, dict):
        return [], {}, None
    errors = data.get("errors")
    model = data.get("model")
    return (
        _read_messages(data.get("message")),
        errors if isinstance(errors, dict) else {},
        model if isinstance(model, str) else None,
    )


def _read_messages(raw: Any) -> list[str]:
    if isinstance(raw, str):
        return [raw]
    if not isinstance(raw, list):
        return []
    # Booleans read as JSON ("true"), not as Python ("True").
    return [
        json.dumps(item) if isinstance(item, bool) else str(item)
        for item in raw
        if isinstance(item, (str, int, float, bool))
    ]
