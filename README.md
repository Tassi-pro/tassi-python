# Tassi for Python

Official Python library for the [Tassi](https://tassi.pro) logistics API. Server-side only: it uses your secret key.

```bash
pip install tassi
```

Python 3.10 or later. The only dependency is `httpx`.

## Quick start

```python
import os

from tassi import IdempotencyKey, OptionType, Rates, Shipments, TassiClient

tassi = TassiClient(
    os.environ["TASSI_API_KEY"],  # tassi_sec_...
    environment="sandbox",  # or "production"
)

quote = tassi.rates.get(
    {
        "pickup_point_id": 109,
        "destination": {"city": "Cotonou", "country_code": "BJ", "latitude": 6.3654, "longitude": 2.4183},
        "package": {"weight": 1.2},
    }
)
price = Rates.find(quote, OptionType.STANDARD)["total_price"]  # what you charge your customer

created = tassi.shipments.create(
    params, idempotency_key=IdempotencyKey.for_order("1001", "create"), international=quote["international"]
)
option = Shipments.find_option(created, OptionType.STANDARD)
tassi.shipments.confirm(option["route"]["id"], idempotency_key=IdempotencyKey.for_order("1001", "confirm"))
```

Charge your customer the rate's `total_price`, never the delivery option's `cost` (it excludes the Tassi commission).

Resources: `rates`, `shipments`, `labels`, `tracking`, `pickup_points`, `webhook_endpoints`, `wallet`. Payloads and responses are plain dicts with the API's field names. For an endpoint not covered yet: `tassi.request(method, path, ...)`.

Defaults: `timeout=10.0` seconds, `max_retries=2`. Amounts are decimal strings (`"11.35"`), never floats: `Amount` converts and compares them.

Constants for API values: `OptionType`, `PackageStatus`, `LabelStatus`, `WalletMovementType`, `WebhookEndpointStatus`, `Currency`, `ALL_EVENTS`.

## Errors

Every error extends `TassiError`:

| Error | When |
| --- | --- |
| `TassiInvalidParametersError` | Rejected before the call. `problems` lists every problem. |
| `TassiApiError` | The API answered with an error (`TassiNotFoundError`, `TassiConflictError`…). See `status` and `is_temporary`. |
| `TassiNetworkError` | No answer after the retries. Retry later with the same idempotency key. |

## Idempotency

Every create, confirm, cancel, `roll_secret`, pickup point and webhook endpoint creation sends an `Idempotency-Key`, random unless you pass `idempotency_key=`. Reads and writes sent with a key are retried on network errors, 429 and 5xx.

## Webhooks

```python
from tassi import Webhook

event = Webhook.construct_event(
    raw_body,  # the raw request body, before any JSON parsing
    request.headers.get("Tassi-Signature"),
    os.environ["TASSI_WEBHOOK_SECRET"],  # or [old, new] while you rotate the secret
)
```

A bad or old signature raises `TassiSignatureVerificationError`.

## Documentation

API reference and guides: [docs.tassi.pro](https://docs.tassi.pro).

## License

MIT
