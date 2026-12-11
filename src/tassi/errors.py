"""Error classes, named like the PHP and Node.js libraries.

TassiError
+-- TassiApiError (the API answered with an error status)
|   +-- TassiInvalidRequestError 400        +-- TassiUnprocessableEntityError 422
|   +-- TassiAuthenticationError 401        +-- TassiRateLimitError 429
|   +-- TassiPermissionError 403            +-- TassiServerError 5xx
|   +-- TassiNotFoundError 404
|   +-- TassiConflictError 409
|       +-- TassiIdempotencyError 409, request sent with an Idempotency-Key
+-- TassiNetworkError (no answer after the retries)
+-- TassiInvalidParametersError (rejected before the call)
+-- TassiSignatureVerificationError (webhook)
"""

from __future__ import annotations

import json
from typing import Any, ClassVar, Dict, List, Optional, Tuple, Type


class TassiError(Exception):
    """Parent of every error raised by the library."""


class TassiApiError(TassiError):
    """The API answered with an error status. API format: {message, errors, model}."""

    kind: ClassVar[str] = "other"

    def __init__(
        self,
        message: str,
        status: int,
        messages: Optional[List[str]] = None,
        errors: Optional[Dict[str, Any]] = None,
        model: Optional[str] = None,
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
        details = _error_details(errors)
        message = f"{summary}: {'; '.join(details)}" if details else summary
        error_class = _error_class_for(status, with_idempotency_key)
        return error_class(message, status, messages, errors, model, body)


class TassiInvalidRequestError(TassiApiError):
    kind = "invalid_request"


class TassiAuthenticationError(TassiApiError):
    kind = "authentication"


class TassiPermissionError(TassiApiError):
    kind = "permission"


class TassiNotFoundError(TassiApiError):
    kind = "not_found"


class TassiConflictError(TassiApiError):
    """The current state forbids the operation (e.g. a disabled webhook endpoint)."""

    kind = "conflict"


class TassiIdempotencyError(TassiConflictError):
    """The same Idempotency-Key is still being processed: retry later with the same key."""

    kind = "idempotency"

    @property
    def is_temporary(self) -> bool:
        return True


class TassiUnprocessableEntityError(TassiApiError):
    """Business rule: no route, insufficient funds..."""

    kind = "unprocessable"


class TassiRateLimitError(TassiApiError):
    kind = "rate_limit"

    @property
    def is_temporary(self) -> bool:
        return True


class TassiServerError(TassiApiError):
    kind = "server"

    @property
    def is_temporary(self) -> bool:
        return True


class TassiNetworkError(TassiError):
    """No answer: network down or timeout, after the retries.

    A creation may have succeeded: retry with the same idempotency key.
    """


class TassiInvalidParametersError(TassiError):
    """Parameters rejected before the call. `problems` lists them all, in plain words."""

    def __init__(self, problems: List[str]) -> None:
        super().__init__(" ".join(problems))
        self.problems = problems


class TassiSignatureVerificationError(TassiError):
    """Webhook signature missing, invalid or too old."""


_CLASS_BY_STATUS: Dict[int, Type[TassiApiError]] = {
    400: TassiInvalidRequestError,
    401: TassiAuthenticationError,
    403: TassiPermissionError,
    404: TassiNotFoundError,
    422: TassiUnprocessableEntityError,
    429: TassiRateLimitError,
}


def _error_class_for(status: int, with_idempotency_key: bool) -> Type[TassiApiError]:
    if status == 409:
        return TassiIdempotencyError if with_idempotency_key else TassiConflictError
    if status >= 500:
        return TassiServerError
    return _CLASS_BY_STATUS.get(status, TassiApiError)


def _parse_error_body(body: str) -> Tuple[List[str], Dict[str, Any], Optional[str]]:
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


def _error_details(errors: Dict[str, Any]) -> List[str]:
    """{base: ["..."], weight: ["..."]} -> ["...", "weight: ..."]."""
    details: List[str] = []
    for field, raw in errors.items():
        for detail in _read_messages(raw):
            details.append(detail if field == "base" else f"{field}: {detail}")
    return details


def _read_messages(raw: Any) -> List[str]:
    if isinstance(raw, str):
        return [raw]
    if not isinstance(raw, list):
        return []
    return [_scalar_to_str(item) for item in raw if isinstance(item, (str, int, float, bool))]


def _scalar_to_str(value: Any) -> str:
    # Same text as JSON: "true", not "True".
    return json.dumps(value) if isinstance(value, bool) else str(value)
