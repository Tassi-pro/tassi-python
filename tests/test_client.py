from __future__ import annotations

import json
from decimal import Decimal

import httpx
import pytest

from tassi import (
    TassiApiError,
    TassiClient,
    TassiConflictError,
    TassiError,
    TassiInvalidParametersError,
    TassiNetworkError,
    TassiServerError,
    TassiUnprocessableEntityError,
    __version__,
)

from .helpers import body_of, json_response, make_client


def test_sends_the_key_the_user_agent_and_the_json() -> None:
    client, rec = make_client([json_response(200, {"rates": [], "international": False})])
    params = {"pickup_point_id": 109, "destination": {"country_code": "BJ"}, "package": {"weight": 1.2}}

    client.rates.get(params)

    request = rec.calls[0]
    assert str(request.url) == "https://sandbox-api.tassi.pro/rates"
    assert request.method == "POST"
    assert request.headers["Authorization"] == "Bearer tassi_sec_mkp_test"
    assert request.headers["User-Agent"].startswith(f"tassi-python/{__version__} Python/3.")
    assert request.headers["Content-Type"] == "application/json"
    assert body_of(request) == params


def test_appends_the_user_agent_suffix() -> None:
    client, rec = make_client([json_response(200, {"wallet": {}})], user_agent_suffix="my-plugin/1.2.0")
    client.wallet.get()
    assert rec.calls[0].headers["User-Agent"].endswith(" my-plugin/1.2.0")


def test_rejects_a_key_that_is_not_secret() -> None:
    with pytest.raises(TassiInvalidParametersError):
        TassiClient("tassi_pub_123")


def test_rejects_a_key_pasted_with_a_line_break_without_echoing_it() -> None:
    pasted = "tassi_sec_mkp_abc\ntassi_sec_mkp_def"

    with pytest.raises(TassiInvalidParametersError, match="secret key") as info:
        TassiClient(pasted)

    assert "abc" not in str(info.value)


def test_uses_the_sandbox_by_default() -> None:
    client, rec = make_client([json_response(200, {"wallet": {}})])
    client.wallet.get()
    assert rec.calls[0].url.host == "sandbox-api.tassi.pro"


def test_uses_the_production_api() -> None:
    client, rec = make_client([json_response(200, {"wallet": {}})], environment="production")
    client.wallet.get()
    assert str(rec.calls[0].url) == "https://api.tassi.pro/marketplace_module/wallet"


def test_rejects_an_unknown_environment() -> None:
    with pytest.raises(TassiInvalidParametersError):
        make_client(environment="live")


def test_rejects_a_negative_max_retries() -> None:
    with pytest.raises(TassiInvalidParametersError):
        make_client(max_retries=-1)


def test_rejects_a_non_positive_timeout() -> None:
    with pytest.raises(TassiInvalidParametersError):
        make_client(timeout=0)


def test_rejects_a_non_https_internal_base_url() -> None:
    with pytest.raises(TassiInvalidParametersError):
        TassiClient("tassi_sec_mkp_test", _base_url="http://localhost")


def test_calls_an_operation_the_library_does_not_expose_yet() -> None:
    client, rec = make_client([json_response(200, {"countries": []})])

    client.request("get", "countries", query={"page": 2})

    assert rec.calls[0].method == "GET"
    assert str(rec.calls[0].url) == "https://sandbox-api.tassi.pro/countries?page=2"


def test_works_as_a_context_manager() -> None:
    client, _ = make_client([json_response(200, {"wallet": {}})])
    with client as c:
        assert c.wallet.get() == {"wallet": {}}


class TestErrors:
    def test_turns_an_api_error_into_a_tassi_api_error(self) -> None:
        client, _ = make_client(
            [json_response(422, {"message": "No route available (no_carrier_for_segments)", "errors": {}})]
        )

        with pytest.raises(TassiApiError) as info:
            client.wallet.get()

        assert isinstance(info.value, TassiUnprocessableEntityError)
        assert str(info.value) == "No route available (no_carrier_for_segments)"
        assert info.value.status == 422

    def test_reads_a_message_given_as_a_list(self) -> None:
        client, _ = make_client([json_response(422, {"message": ["Name must be filled in", "City must be filled in"]})])

        with pytest.raises(TassiApiError) as info:
            client.pickup_points.create({})

        assert info.value.messages == ["Name must be filled in", "City must be filled in"]
        assert str(info.value) == "Name must be filled in; City must be filled in"

    def test_handles_a_non_json_error_body(self) -> None:
        client, _ = make_client([httpx.Response(502, text="<html>Bad gateway</html>")], max_retries=0)

        with pytest.raises(TassiApiError) as info:
            client.wallet.get()

        assert isinstance(info.value, TassiServerError)
        assert str(info.value) == "HTTP error 502 returned by the Tassi API"


class TestRetries:
    def test_retries_a_read_after_a_5xx(self) -> None:
        client, rec = make_client([json_response(503, {}), json_response(500, {}), json_response(200, {"wallet": {}})])

        client.wallet.get()

        assert len(rec.calls) == 3
        assert len(rec.sleeps) == 2

    def test_backoff_is_exponential_with_jitter_and_capped(self) -> None:
        client, rec = make_client([json_response(500, {})] * 6 + [json_response(200, {})], max_retries=6)

        client.request("GET", "/x")

        for attempt, wait in enumerate(rec.sleeps, start=1):
            expected = min(8.0, 0.5 * 2 ** (attempt - 1))
            assert expected * 0.8 <= wait <= expected * 1.2

    def test_gives_up_after_max_retries(self) -> None:
        client, rec = make_client([json_response(500, {}), json_response(500, {}), json_response(500, {})])

        with pytest.raises(TassiApiError):
            client.wallet.get()

        assert len(rec.calls) == 3

    def test_turns_a_network_failure_into_a_network_error(self) -> None:
        client, _ = make_client([httpx.ConnectError("connection refused")], max_retries=0)

        with pytest.raises(TassiNetworkError):
            client.wallet.get()

    def test_turns_a_timeout_into_a_network_error(self) -> None:
        client, rec = make_client([httpx.ReadTimeout("timed out")] * 3)

        with pytest.raises(TassiNetworkError):
            client.wallet.get()

        assert len(rec.calls) == 3

    @pytest.mark.parametrize(
        "error",
        [httpx.UnsupportedProtocol("bad scheme"), httpx.ProxyError("proxy"), httpx.LocalProtocolError("bad header")],
    )
    def test_does_not_retry_errors_that_are_not_network_failures(self, error: Exception) -> None:
        client, rec = make_client([error, json_response(200, {"wallet": {}})])

        with pytest.raises(TassiError) as info:
            client.wallet.get()

        assert not isinstance(info.value, TassiNetworkError)
        assert len(rec.calls) == 1

    @pytest.mark.parametrize("error", [httpx.ReadTimeout("t"), httpx.ConnectError("c"), httpx.RemoteProtocolError("r")])
    def test_retries_real_network_failures(self, error: Exception) -> None:
        client, rec = make_client([error, json_response(200, {"wallet": {}})])

        client.wallet.get()

        assert len(rec.calls) == 2

    def test_never_retries_a_4xx(self) -> None:
        client, rec = make_client([json_response(422, {"message": "Insufficient funds"})])

        with pytest.raises(TassiApiError):
            client.shipments.confirm(614, idempotency_key="order-1042-confirm")

        assert len(rec.calls) == 1

    def test_honors_retry_after(self) -> None:
        client, rec = make_client([json_response(429, {}, {"Retry-After": "3"}), json_response(200, {"wallet": {}})])

        client.wallet.get()

        assert rec.sleeps == [3.0]

    def test_caps_a_long_retry_after(self) -> None:
        client, rec = make_client([json_response(429, {}, {"Retry-After": "3600"}), json_response(200, {})])

        client.wallet.get()

        assert rec.sleeps == [30.0]

    def test_retries_a_409_sent_with_an_idempotency_key(self) -> None:
        client, rec = make_client([json_response(409, {"message": "In progress"}), json_response(200, {"package": {}})])

        client.shipments.confirm(12, idempotency_key="order-1-confirm")

        assert len(rec.calls) == 2

    def test_never_retries_a_plain_409_conflict(self) -> None:
        client, rec = make_client([json_response(409, {"message": "Endpoint disabled", "errors": {}})])

        with pytest.raises(TassiApiError) as info:
            client.webhook_endpoints.test(3)

        assert isinstance(info.value, TassiConflictError)
        assert info.value.is_temporary is False
        assert len(rec.calls) == 1

    def test_does_not_retry_a_write_without_idempotency_key(self) -> None:
        client, rec = make_client([json_response(503, {"message": "down"})])

        with pytest.raises(TassiApiError):
            client.request("POST", "/things", body={"a": 1})

        assert len(rec.calls) == 1

    def test_retries_a_put_and_a_patch(self) -> None:
        client, rec = make_client(
            [json_response(503, {}), json_response(200, {"pickup_point": {}}),
             json_response(503, {}), json_response(200, {"webhook_endpoint": {}})]
        )  # fmt: skip

        client.pickup_points.update(1, {"name": "A"})
        client.webhook_endpoints.update(1, {"description": "B"})

        assert len(rec.calls) == 4

    def test_never_retries_the_webhook_test_ping(self) -> None:
        client, rec = make_client([json_response(503, {"message": "down"})])

        with pytest.raises(TassiApiError):
            client.webhook_endpoints.test(3)

        assert len(rec.calls) == 1

    def test_treats_a_404_on_a_replayed_delete_as_already_deleted(self) -> None:
        client, rec = make_client([httpx.ConnectError("reset"), json_response(404, {"message": "Not found"})])

        client.webhook_endpoints.delete(3)

        assert len(rec.calls) == 2

    def test_still_fails_on_a_first_404(self) -> None:
        client, _ = make_client([json_response(404, {"message": "Not found"})])

        with pytest.raises(TassiApiError):
            client.webhook_endpoints.delete(3)

    def test_rejects_an_unreadable_success_body(self) -> None:
        client, _ = make_client([httpx.Response(200, text="not json")])

        with pytest.raises(Exception, match="invalid JSON"):
            client.wallet.get()

    def test_returns_an_empty_dict_for_an_empty_body(self) -> None:
        client, _ = make_client([httpx.Response(204)])
        assert client.pickup_points.delete(1) == {}


def test_sends_a_decimal_as_a_string() -> None:
    client, rec = make_client([json_response(200, {})])
    client.request("POST", "/x", body={"unit_value": Decimal("12.50")})
    assert body_of(rec.calls[0]) == {"unit_value": "12.50"}


def test_rejects_a_body_that_cannot_be_encoded() -> None:
    client, _ = make_client([])
    with pytest.raises(TassiError, match="could not be encoded"):
        client.request("POST", "/x", body={"when": object()})


def test_does_not_send_the_key_in_json() -> None:
    client, rec = make_client([json_response(200, {})])
    client.request("POST", "/x", body={"naïve": "é"}, idempotency_key="k")
    assert json.loads(rec.calls[0].content) == {"naïve": "é"}
    assert "é".encode() in rec.calls[0].content
