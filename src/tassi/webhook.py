"""Verification of Tassi webhooks.

Header format: "Tassi-Signature: t=<unix seconds>,v1=<hex HMAC-SHA256>".
The HMAC covers "<t>.<raw body>", so the RAW body must be verified, before any json.loads.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import time
from typing import Any

from .errors import TassiInvalidParametersError, TassiSignatureVerificationError

DEFAULT_TOLERANCE = 300  # seconds, 5 minutes

Payload = str | bytes
Secrets = str | list[str] | tuple[str, ...]


class Webhook:
    DEFAULT_TOLERANCE = DEFAULT_TOLERANCE

    @staticmethod
    def construct_event(
        payload: Payload,
        signature_header: str | None,
        secrets: Secrets,
        *,
        tolerance: int = DEFAULT_TOLERANCE,
        now: int | None = None,
    ) -> dict[str, Any]:
        """Verifies, then decodes the event. Pass one secret, or [old, new] during a rotation."""
        Webhook.verify(payload, signature_header, secrets, tolerance=tolerance, now=now)
        try:
            event = json.loads(payload)
        except ValueError as error:
            raise TassiSignatureVerificationError("Unreadable webhook body.") from error
        if not isinstance(event, dict) or "id" not in event or "type" not in event:
            raise TassiSignatureVerificationError("The webhook body is not a Tassi event.")
        return event

    @staticmethod
    def verify(
        payload: Payload,
        signature_header: str | None,
        secrets: Secrets,
        *,
        tolerance: int = DEFAULT_TOLERANCE,
        now: int | None = None,
    ) -> None:
        """Verifies a webhook signature. Pass the RAW body, before any JSON parsing.

        Raises TassiInvalidParametersError when no secret is given (a configuration error).
        """
        candidates = [secrets] if isinstance(secrets, str) else list(secrets)
        candidates = [secret for secret in candidates if secret != ""]
        if not candidates:
            raise TassiInvalidParametersError(["No webhook secret provided."])
        timestamp, signatures = _parse_header(signature_header or "")
        current = int(time.time()) if now is None else now
        if abs(current - timestamp) > tolerance:
            raise TassiSignatureVerificationError(
                "Timestamp out of tolerance: webhook too old, replayed, or server clock skewed."
            )
        for secret in candidates:
            expected = Webhook.sign(payload, timestamp, secret)
            if any(hmac.compare_digest(expected, signature) for signature in signatures):
                return
        raise TassiSignatureVerificationError(
            "Invalid signature: wrong secret, or body modified before verification (the raw body is required)."
        )

    @staticmethod
    def sign(payload: Payload, timestamp: int, secret: str) -> str:
        """Computes the expected signature. Also useful for writing tests."""
        raw = payload.encode("utf-8") if isinstance(payload, str) else payload
        message = f"{timestamp}.".encode() + raw
        return hmac.new(secret.encode("utf-8"), message, hashlib.sha256).hexdigest()

    @staticmethod
    def signature_header(payload: Payload, timestamp: int, secret: str) -> str:
        """Builds a Tassi-Signature header value, to test your own webhook handler."""
        return f"t={timestamp},v1={Webhook.sign(payload, timestamp, secret)}"


def _parse_header(header: str) -> tuple[int, list[str]]:
    timestamp: int | None = None
    signatures: list[str] = []
    for part in header.split(","):
        key, separator, value = part.partition("=")
        if not separator:
            continue
        key, value = key.strip(), value.strip()
        if key == "t" and value.isascii() and value.isdigit():
            timestamp = int(value)
        elif key == "v1" and value != "":
            signatures.append(value.lower())
    if timestamp is None or not signatures:
        raise TassiSignatureVerificationError("Tassi-Signature header missing or malformed.")
    return timestamp, signatures
