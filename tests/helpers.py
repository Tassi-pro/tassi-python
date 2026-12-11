from __future__ import annotations

import json
from typing import Any, Dict, List, Optional, Union

import httpx

from tassi import TassiClient

Prepared = Union[httpx.Response, Exception]


class Recorder:
    def __init__(self) -> None:
        self.calls: List[httpx.Request] = []
        self.sleeps: List[float] = []


def make_client(prepared: Optional[List[Prepared]] = None, **options: Any) -> tuple[TassiClient, Recorder]:
    """Client whose HTTP layer returns the prepared responses and records the requests."""
    recorder = Recorder()
    queue = list(prepared or [])

    def handler(request: httpx.Request) -> httpx.Response:
        recorder.calls.append(request)
        if not queue:
            raise AssertionError("No response prepared")
        nxt = queue.pop(0)
        if isinstance(nxt, Exception):
            raise nxt
        return nxt

    http = httpx.Client(transport=httpx.MockTransport(handler))
    client = TassiClient(
        options.pop("api_key", "tassi_sec_mkp_test"),
        _http_client=http,
        _sleep=recorder.sleeps.append,
        **options,
    )
    return client, recorder


def json_response(status: int, body: Any, headers: Optional[Dict[str, str]] = None) -> httpx.Response:
    return httpx.Response(status, json=body, headers=headers)


def body_of(request: httpx.Request) -> Any:
    return json.loads(request.content)
