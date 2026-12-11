from __future__ import annotations

from .._transport import HttpTransport
from ..idempotency_key import IdempotencyKey


class Resource:
    def __init__(self, transport: HttpTransport) -> None:
        self._transport = transport

    @staticmethod
    def _key(idempotency_key: str | None) -> str:
        return IdempotencyKey.check(idempotency_key) if idempotency_key is not None else IdempotencyKey.random()
