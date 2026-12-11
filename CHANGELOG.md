# Changelog

## 0.1.0

First release.

- `TassiClient` with `environment="sandbox"` or `"production"`.
- Resources: `rates`, `shipments`, `labels`, `tracking`, `pickup_points`, `webhook_endpoints`, `wallet`.
- Timeouts, retries with backoff and `Retry-After`; writes are retried only with an idempotency key.
- One error class per API status, named like the PHP and Node.js libraries.
- `Webhook.construct_event()` verifies the `Tassi-Signature` header.
