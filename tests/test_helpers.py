from __future__ import annotations

import pytest

from tassi import Amount, IdempotencyKey, TassiInvalidParametersError


class TestAmount:
    def test_converts_without_floating_point_errors(self) -> None:
        assert Amount.to_cents("11.35") == 1135
        assert Amount.from_cents(1135) == "11.35"
        assert Amount.normalize(988.65) == "988.65"
        assert Amount.normalize(1000) == "1000.00"
        assert Amount.normalize(1000.0) == "1000.00"
        assert Amount.normalize(None) is None
        assert Amount.normalize("11.3") == "11.3"

    def test_handles_negative_amounts(self) -> None:
        assert Amount.to_cents("-1.05") == -105
        assert Amount.from_cents(-105) == "-1.05"

    def test_rejects_an_unexpected_type(self) -> None:
        with pytest.raises(TypeError):
            Amount.normalize([1])

    def test_compares_amounts(self) -> None:
        assert Amount.equals("11.3", "11.30") is True
        assert Amount.equals("11.3", "11.31") is False

    def test_rejects_more_than_two_decimals(self) -> None:
        with pytest.raises(ValueError, match="2 decimals"):
            Amount.to_cents("1.005")

    def test_rejects_garbage(self) -> None:
        with pytest.raises(ValueError, match="Invalid amount"):
            Amount.to_cents("abc")


class TestIdempotencyKey:
    def test_derives_stable_keys_for_an_order(self) -> None:
        assert IdempotencyKey.for_order("1042", "confirm") == "order-1042-confirm"
        assert IdempotencyKey.for_order("#1042", "create", 2) == "order-1042-create-2"

    def test_generates_a_random_key(self) -> None:
        assert IdempotencyKey.random() != IdempotencyKey.random()

    def test_rejects_a_key_too_long_for_the_api(self) -> None:
        with pytest.raises(TassiInvalidParametersError):
            IdempotencyKey.check("x" * 256)

    def test_rejects_an_empty_key(self) -> None:
        with pytest.raises(TassiInvalidParametersError):
            IdempotencyKey.check("")
