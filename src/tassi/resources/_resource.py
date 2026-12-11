from __future__ import annotations

from typing import Optional

from .._transport import HttpTransport
from ..idempotency_key import IdempotencyKey


class Resource:
    """Parent of the API resources, like AbstractService in the PHP library."""

    def __init__(self, transport: HttpTransport) -> None:
        self._transport = transport

    @staticmethod
    def _key(idempotency_key: Optional[str]) -> str:
        """The given key, checked, or a random one."""
        return IdempotencyKey.check(idempotency_key) if idempotency_key is not None else IdempotencyKey.random()
