from __future__ import annotations

import copy
from collections.abc import Callable
from decimal import Decimal
from typing import Any

import httpx
import pytest

from tassi import Rates, Shipments, TassiInvalidParametersError

from .helpers import body_of, json_response, make_client

SHIPMENT: dict[str, Any] = {
    "pickup_point_id": 109,
    "customer": {
        "firstname": "Awa",
        "lastname": "Diallo",
        "email": "awa@example.com",
        "phone_prefix": "+229",
        "phone_number": "97000000",
        "address": "Carrefour Banikanni",
        "city": "Parakou",
        "country_code": "BJ",
    },
    "package": {
        "weight": 1.2,
        "currency": "EUR",
        "items": [{"description": "Fabric", "quantity": 2, "unit_value": 15}],
    },
}


def shipment(**package: Any) -> dict[str, Any]:
    params = copy.deepcopy(SHIPMENT)
    params["package"].update(package)
    return params


def problems(call: Callable[[], object]) -> list[str]:
    with pytest.raises(TassiInvalidParametersError) as info:
        call()
    return info.value.problems


class TestShipments:
    def test_keeps_the_same_idempotency_key_on_every_attempt(self) -> None:
        client, rec = make_client(
            [httpx.ConnectError("reset"), json_response(503, {}), json_response(201, {"shipment": {"id": 1}})]
        )

        client.shipments.create(SHIPMENT)

        keys = [call.headers.get("Idempotency-Key") for call in rec.calls]
        assert len(keys) == 3
        assert keys[0]
        assert len(set(keys)) == 1

    def test_sends_the_given_idempotency_key(self) -> None:
        client, rec = make_client([json_response(201, {"shipment": {"id": 1}})])

        client.shipments.create(SHIPMENT, idempotency_key="order-1001-create")

        assert rec.calls[0].headers["Idempotency-Key"] == "order-1001-create"

    def test_requires_at_least_one_item_without_a_network_call(self) -> None:
        client, rec = make_client([])

        assert "The package must contain at least one item." in problems(
            lambda: client.shipments.create(shipment(items=[]))
        )
        assert rec.calls == []

    def test_reports_every_problem_at_once(self) -> None:
        client, _ = make_client([])

        list_ = problems(lambda: client.shipments.create({"package": {"weight": 0, "items": [{}]}}))

        assert list_[:3] == [
            "The pickup point is required.",
            "The customer is required.",
            "The package weight must be greater than 0 kg.",
        ]
        assert "Item 1: description is required." in list_

    def test_requires_the_address_even_with_coordinates(self) -> None:
        client, _ = make_client([])
        params = copy.deepcopy(SHIPMENT)
        params["customer"].update(address="", latitude=9.35, longitude=2.63)

        assert "Customer: address is required, even with GPS coordinates." in problems(
            lambda: client.shipments.create(params)
        )

    def test_accepts_an_existing_customer_id(self) -> None:
        client, rec = make_client([json_response(201, {"shipment": {"id": 1}})])
        params = {"pickup_point_id": 1, "customer_id": 7, "package": SHIPMENT["package"]}

        client.shipments.create(params)

        assert len(rec.calls) == 1

    def test_requires_an_hs_code_for_international_shipments(self) -> None:
        client, _ = make_client([])

        assert problems(lambda: client.shipments.create(SHIPMENT, international=True)) == [
            "Item 1: HS code is required for an international shipment."
        ]

    def test_rejects_a_currency_other_than_the_euro(self) -> None:
        client, _ = make_client([])

        assert problems(lambda: client.shipments.create(shipment(currency="XOF"))) == [
            "Only the euro (EUR) is accepted."
        ]

    def test_rejects_a_bad_quantity_and_unit_value(self) -> None:
        client, _ = make_client([])
        items = [{"description": "x", "quantity": 0, "unit_value": -1}]

        assert problems(lambda: client.shipments.create(shipment(items=items))) == [
            "Item 1: quantity must be an integer of at least 1.",
            "Item 1: unit value is required.",
        ]

    @pytest.mark.parametrize("value", ["12.50", Decimal("12.50"), 12.5, 0, "0"])
    def test_accepts_numeric_strings_and_decimals(self, value: Any) -> None:
        client, rec = make_client([json_response(201, {"shipment": {"id": 1}})])
        items = [{"description": "x", "quantity": 1, "unit_value": value}]

        client.shipments.create(shipment(items=items, weight=Decimal("1.2")))

        assert len(rec.calls) == 1
        sent = body_of(rec.calls[0])["package"]
        assert sent["weight"] == "1.2"
        assert sent["items"][0]["unit_value"] == (str(value) if not isinstance(value, float | int) else value)

    @pytest.mark.parametrize("value", ["abc", "", "nan", "inf", None, True, [1]])
    def test_rejects_a_non_numeric_unit_value_and_weight(self, value: Any) -> None:
        client, _ = make_client([])
        items = [{"description": "x", "quantity": 1, "unit_value": value}]

        assert problems(lambda: client.shipments.create(shipment(items=items, weight=value))) == [
            "The package weight must be greater than 0 kg.",
            "Item 1: unit value is required.",
        ]

    def test_confirms_the_chosen_route(self) -> None:
        client, rec = make_client([json_response(200, {"package": {}})])

        client.shipments.confirm(611, idempotency_key="order-1001-confirm")

        assert str(rec.calls[0].url) == "https://sandbox-api.tassi.pro/shipments/confirm"
        assert body_of(rec.calls[0]) == {"route_id": 611}

    def test_cancels_without_a_body_when_no_reason_is_given(self) -> None:
        client, rec = make_client([json_response(200, {"message": "ok"})])

        client.shipments.cancel(329)

        assert str(rec.calls[0].url) == "https://sandbox-api.tassi.pro/shipments/329/cancel"
        assert rec.calls[0].content == b""
        assert rec.calls[0].headers["Idempotency-Key"]

    def test_cancels_with_a_reason(self) -> None:
        client, rec = make_client([json_response(200, {"message": "ok"})])

        client.shipments.cancel(329, reason="Order cancelled")

        assert body_of(rec.calls[0]) == {"reason": "Order cancelled"}

    def test_searches_with_snake_case_query_parameters(self) -> None:
        client, rec = make_client([json_response(200, {"data": [], "pagination": {}})])

        client.shipments.search(query="TRK", page=2, per_page=50)

        assert str(rec.calls[0].url) == "https://sandbox-api.tassi.pro/shipments/search?q=TRK&page=2&per_page=50"

    def test_gets_a_package(self) -> None:
        client, rec = make_client([json_response(200, {"package": {"id": 22}})])

        assert client.shipments.get(22) == {"package": {"id": 22}}
        assert str(rec.calls[0].url) == "https://sandbox-api.tassi.pro/packages/22"

    @pytest.mark.parametrize("bad_id", [0, -1, True, "5", 1.5])
    def test_rejects_an_invalid_id_without_a_network_call(self, bad_id: Any) -> None:
        client, rec = make_client([])

        with pytest.raises(TassiInvalidParametersError):
            client.shipments.get(bad_id)
        assert rec.calls == []

    def test_the_price_to_charge_is_total_price_not_cost(self) -> None:
        rates = {"rates": [{"option_type": "economy", "total_price": "11.35", "carrier_cost": "11.13"}]}
        created = {
            "shipment": {"id": 1, "tracking_number": "TRK", "status": "created"},
            "delivery_options": [{"option_type": "economy", "cost": "11.13", "route": {"id": 611}}],
        }

        found = Rates.find(rates, "economy")
        assert found is not None and found["total_price"] == "11.35"
        option = Shipments.find_option(created, "economy")
        assert option is not None and option["route"]["id"] == 611
        assert Shipments.find_option(created, "express") is None
        assert Rates.find({}, "economy") is None


class TestRates:
    def test_requires_the_pickup_point_destination_and_weight(self) -> None:
        client, rec = make_client([])

        assert problems(lambda: client.rates.get({})) == [
            "The pickup point is required.",
            "The destination country is required.",
            "The package weight must be greater than 0 kg.",
        ]
        assert rec.calls == []

    def test_is_retried_without_a_key(self) -> None:
        client, rec = make_client([json_response(503, {}), json_response(200, {"rates": []})])
        params = {"pickup_point_id": 1, "destination": {"country_code": "BJ"}, "package": {"weight": 1}}

        client.rates.get(params)

        assert len(rec.calls) == 2
        assert "Idempotency-Key" not in rec.calls[0].headers


class TestLabels:
    def test_returns_the_latest_printable_label(self) -> None:
        client, _ = make_client(
            [
                json_response(
                    200,
                    {
                        "shipping_labels": [
                            {"id": 3, "status": "failed"},
                            {"id": 2, "status": "generated", "download_url": "https://x/2.pdf"},
                        ]
                    },
                )
            ]
        )

        label = client.labels.latest(22)
        assert label is not None and label["id"] == 2

    def test_returns_none_when_no_label_is_printable(self) -> None:
        client, _ = make_client([json_response(200, {"shipping_labels": [{"id": 3, "status": "expired"}]})])

        assert client.labels.latest(22) is None

    def test_lists_and_gets_labels(self) -> None:
        client, rec = make_client(
            [json_response(200, {"shipping_labels": []}), json_response(200, {"shipping_label": {}})]
        )

        client.labels.list(22)
        client.labels.get(22, 5)

        assert rec.calls[0].url.path == "/packages/22/shipping_labels"
        assert rec.calls[1].url.path == "/packages/22/shipping_labels/5"


class TestTracking:
    def test_is_public_no_key_is_sent(self) -> None:
        client, rec = make_client([json_response(200, {"shipment": {}})])

        client.tracking.get("TRK_D28A6BEF46281A67")

        assert "Authorization" not in rec.calls[0].headers
        assert str(rec.calls[0].url) == "https://sandbox-api.tassi.pro/tracking/TRK_D28A6BEF46281A67"

    def test_encodes_the_tracking_number(self) -> None:
        client, rec = make_client([json_response(200, {})])

        client.tracking.get("a/b c")

        assert rec.calls[0].url.raw_path == b"/tracking/a%2Fb%20c"

    def test_rejects_an_empty_tracking_number(self) -> None:
        client, _ = make_client([])

        with pytest.raises(TassiInvalidParametersError):
            client.tracking.get("  ")


class TestPickupPoints:
    def test_lists_only_the_serviceable_points(self) -> None:
        client, rec = make_client([json_response(200, {"pickup_points": []})])

        client.pickup_points.list(serviceable_only=True)

        assert str(rec.calls[0].url) == "https://sandbox-api.tassi.pro/marketplace_module/pickup_points?serviceable=1"

    def test_wraps_the_fields_in_pickup_point(self) -> None:
        client, rec = make_client([json_response(201, {"pickup_point": {"id": 1}})])

        client.pickup_points.create({"name": "Store", "city": "Cotonou"})

        assert body_of(rec.calls[0]) == {"pickup_point": {"name": "Store", "city": "Cotonou"}}
        assert rec.calls[0].headers["Idempotency-Key"]

    def test_updates_with_put_and_deletes(self) -> None:
        client, rec = make_client([json_response(200, {"pickup_point": {}}), json_response(200, {})])

        client.pickup_points.update(4, {"name": "New"})
        client.pickup_points.delete(4)

        assert [c.method for c in rec.calls] == ["PUT", "DELETE"]
        assert body_of(rec.calls[0]) == {"pickup_point": {"name": "New"}}


class TestWebhookEndpoints:
    def test_subscribes_to_every_event_by_default(self) -> None:
        client, rec = make_client([json_response(201, {"webhook_endpoint": {"id": 1, "secret": "whsec_x"}})])

        client.webhook_endpoints.create("https://shop.example/webhooks/tassi")

        assert body_of(rec.calls[0]) == {"url": "https://shop.example/webhooks/tassi", "enabled_events": ["*"]}

    def test_sends_the_events_and_description(self) -> None:
        client, rec = make_client([json_response(201, {})])

        client.webhook_endpoints.create(
            "https://shop.example/w", enabled_events=["package.delivered"], description="Shop"
        )

        assert body_of(rec.calls[0])["enabled_events"] == ["package.delivered"]
        assert body_of(rec.calls[0])["description"] == "Shop"

    def test_rejects_a_non_https_url(self) -> None:
        client, rec = make_client([])

        with pytest.raises(TassiInvalidParametersError):
            client.webhook_endpoints.create("http://shop.example/w")
        assert rec.calls == []

    @pytest.mark.parametrize("events", ["package.delivered", "*"])
    def test_rejects_enabled_events_given_as_a_string(self, events: str) -> None:
        client, rec = make_client([])

        with pytest.raises(TassiInvalidParametersError, match="enabled_events"):
            client.webhook_endpoints.create("https://shop.example/w", enabled_events=events)  # type: ignore[arg-type]
        assert rec.calls == []

    def test_re_enables_an_endpoint(self) -> None:
        client, rec = make_client([json_response(200, {"webhook_endpoint": {"id": 4}})])

        client.webhook_endpoints.enable(4)

        assert rec.calls[0].method == "PATCH"
        assert body_of(rec.calls[0]) == {"status": "enabled"}

    def test_rolls_the_secret_with_an_idempotency_key(self) -> None:
        client, rec = make_client([json_response(200, {"webhook_endpoint": {}})])

        client.webhook_endpoints.roll_secret(4)

        assert rec.calls[0].url.path == "/webhook_endpoints/4/roll_secret"
        assert rec.calls[0].headers["Idempotency-Key"]

    def test_lists_and_gets(self) -> None:
        client, rec = make_client([json_response(200, {"webhook_endpoints": []}), json_response(200, {})])

        client.webhook_endpoints.list()
        client.webhook_endpoints.get(2)

        assert [c.url.path for c in rec.calls] == ["/webhook_endpoints", "/webhook_endpoints/2"]


class TestWallet:
    def test_converts_wallet_amounts_to_strings(self) -> None:
        # Raw body, exactly as the sandbox returned it.
        raw = '{"wallet":{"balance":1000.0,"held_amount":11.35,"available_balance":988.65,"currency":"EUR"}}'
        client, rec = make_client([httpx.Response(200, text=raw)])

        wallet = client.wallet.get()["wallet"]

        assert wallet["balance"] == "1000.00"
        assert wallet["held_amount"] == "11.35"
        assert wallet["available_balance"] == "988.65"
        assert wallet["currency"] == "EUR"
        assert str(rec.calls[0].url) == "https://sandbox-api.tassi.pro/marketplace_module/wallet"

    def test_filters_the_history_by_movement_type(self) -> None:
        client, rec = make_client([json_response(200, {"wallet_movements": [], "meta": {}})])

        client.wallet.history(type="debit", per_page=20)

        assert (
            str(rec.calls[0].url)
            == "https://sandbox-api.tassi.pro/marketplace_module/wallet/history?type=debit&per_page=20"
        )

    def test_rejects_an_unknown_movement_type(self) -> None:
        client, _ = make_client([])

        with pytest.raises(TassiInvalidParametersError):
            client.wallet.history(type="refund")
