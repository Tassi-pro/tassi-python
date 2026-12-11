"""Idempotency keys: sending the same key again returns the first result instead of a duplicate."""

from __future__ import annotations

import re
import uuid

from .errors import TassiInvalidParametersError


class IdempotencyKey:
    MAX_LENGTH = 255

    @staticmethod
    def random() -> str:
        return str(uuid.uuid4())

    @staticmethod
    def for_order(order_reference: str, step: str, attempt: int = 1) -> str:
        """Stable key for one step of an order: "order-1042-confirm".

        After a 4xx error has been fixed, pass attempt=2: the old key would replay the error for 24 h.
        """
        safe = re.sub(r"[^A-Za-z0-9._-]+", "-", order_reference).strip("-")
        suffix = f"-{attempt}" if attempt > 1 else ""
        return IdempotencyKey.check(f"order-{safe}-{step}{suffix}")

    @staticmethod
    def check(key: str) -> str:
        if key == "" or len(key) > IdempotencyKey.MAX_LENGTH:
            raise TassiInvalidParametersError(["An Idempotency-Key must be between 1 and 255 characters long."])
        return key
