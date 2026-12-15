# Changelog

## Unreleased

### Added
- `PackageStatus`: `on_hold`, `customs_hold` and `returning`.

## 0.2.0 - 2026-12-11

Breaking:

- The `kind` attribute of the API errors is removed: use `isinstance` with the error classes.
- `Webhook.verify()` and `construct_event()` raise `TassiInvalidParametersError` (not `TassiSignatureVerificationError`) when no secret is given.
- `webhook_endpoints.create()` raises `TassiInvalidParametersError` when `enabled_events` is a string.
- `SANDBOX_URL` and `PRODUCTION_URL` are no longer importable from `tassi.client`.
- Validation messages now read like tassi-php ("The package is required.", "Customer: first name is required.", "Item 1: description is required."). Match on `problems` text at your own risk.

Fixed:

- `unit_value` and `weight` accept numeric strings and `Decimal`; a `Decimal` is sent as a string.
- Only timeouts, network errors and remote protocol errors are retried (not proxy, unsupported protocol or local protocol errors).

## 0.1.0

First release.

- `TassiClient` with `environment="sandbox"` or `"production"`.
- Resources: `rates`, `shipments`, `labels`, `tracking`, `pickup_points`, `webhook_endpoints`, `wallet`.
- Timeouts, retries with backoff and `Retry-After`; writes are retried only with an idempotency key.
- One error class per API status, named like the PHP and Node.js libraries.
- `Webhook.construct_event()` verifies the `Tassi-Signature` header.
