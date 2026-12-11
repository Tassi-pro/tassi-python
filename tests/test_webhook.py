from __future__ import annotations

import json

import pytest

from tassi import TassiInvalidParametersError, TassiSignatureVerificationError, Webhook

# Same test vector as the PHP library: signature computed independently with openssl.
SECRET = "whsec_5b0d6c0f2a7e4e1c9d8b3a2f6e7c1d0a9b8c7d6e5f4a3b2c"
NOW = 1762871525
PAYLOAD = (
    '{"id":4812,"type":"package.delivered","created_at":"2026-11-11T14:32:05Z","data":{"object":'
    '{"object":"package","id":22,"status":"delivered","updated_at":"2026-11-11T14:32:04.000Z"}}}'
)

# Test vector published at https://docs.tassi.pro/fr/webhooks/signatures ("Test your verification").
DOCS_TIMESTAMP = 1794407525
DOCS_BODY = (
    '{"id":4812,"type":"package.delivered","created_at":"2026-11-11T14:32:05Z","data":{"object":'
    '{"object":"package","id":22,"tracking_number":"TRK_0D71B5A9E0AAD29F","status":"delivered",'
    '"previous_status":"out_for_delivery"}}}'
)
DOCS_HEADER = f"t={DOCS_TIMESTAMP},v1=689412a880a8aaacdc601e0ee77bdb8cbc3500c6491489d6c085dc9a86c90b2c"


def header(secret: str = SECRET, t: int = NOW) -> str:
    return Webhook.signature_header(PAYLOAD, t, secret)


class TestDocsExample:
    def test_accepts_the_published_example(self) -> None:
        Webhook.verify(DOCS_BODY, DOCS_HEADER, SECRET, now=DOCS_TIMESTAMP)

    def test_rejects_the_same_body_modified_by_a_single_character(self) -> None:
        tampered = DOCS_BODY.replace('"id":22', '"id":23')
        with pytest.raises(TassiSignatureVerificationError):
            Webhook.verify(tampered, DOCS_HEADER, SECRET, now=DOCS_TIMESTAMP)


class TestWebhooks:
    def test_computes_the_same_signature_as_openssl_and_the_php_lib(self) -> None:
        assert Webhook.sign(PAYLOAD, NOW, SECRET) == "87265452db7b1de5e4f0610ebe5566ecd017ea4e596a824f3b1c79f29f1e41ef"

    def test_accepts_a_valid_webhook(self) -> None:
        event = Webhook.construct_event(PAYLOAD, header(), SECRET, now=NOW + 10)

        assert event["id"] == 4812
        assert event["type"] == "package.delivered"

    def test_accepts_a_raw_body_in_bytes(self) -> None:
        event = Webhook.construct_event(PAYLOAD.encode(), header(), SECRET, now=NOW)
        assert event["id"] == 4812

    def test_tolerates_spaces_and_uppercase(self) -> None:
        sig = Webhook.sign(PAYLOAD, NOW, SECRET).upper()
        Webhook.verify(PAYLOAD, f"t={NOW}, v1={sig}", SECRET, now=NOW)

    def test_rejects_a_wrong_secret(self) -> None:
        with pytest.raises(TassiSignatureVerificationError):
            Webhook.verify(PAYLOAD, header(), "whsec_other", now=NOW)

    def test_rejects_a_re_encoded_body(self) -> None:
        reencoded = json.dumps(json.loads(PAYLOAD), indent=2)
        with pytest.raises(TassiSignatureVerificationError):
            Webhook.verify(reencoded, header(), SECRET, now=NOW)

    def test_rejects_a_webhook_that_is_too_old(self) -> None:
        with pytest.raises(TassiSignatureVerificationError, match="Timestamp"):
            Webhook.verify(PAYLOAD, header(), SECRET, now=NOW + 301)

    def test_accepts_a_custom_tolerance(self) -> None:
        Webhook.verify(PAYLOAD, header(), SECRET, tolerance=600, now=NOW + 301)

    def test_accepts_the_old_and_the_new_secret_during_a_rotation(self) -> None:
        Webhook.verify(PAYLOAD, header("whsec_new"), [SECRET, "whsec_new"], now=NOW)

    def test_requires_a_secret(self) -> None:
        for secret in ("", []):
            with pytest.raises(TassiInvalidParametersError, match="No webhook secret"):
                Webhook.verify(PAYLOAD, header(), secret, now=NOW)

    def test_rejects_a_signed_body_that_is_not_an_event(self) -> None:
        body = '{"hello":"world"}'
        with pytest.raises(TassiSignatureVerificationError, match="not a Tassi event"):
            Webhook.construct_event(body, Webhook.signature_header(body, NOW, SECRET), SECRET, now=NOW)

    @pytest.mark.parametrize("bad", [None, "", "t=1762871525", "v1=abc", "t=abc,v1=abc"])
    def test_rejects_a_malformed_header(self, bad: str | None) -> None:
        with pytest.raises(TassiSignatureVerificationError):
            Webhook.verify(PAYLOAD, bad, SECRET, now=NOW)
