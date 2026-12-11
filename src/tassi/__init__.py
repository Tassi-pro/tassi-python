"""Official Python library for the Tassi logistics API."""

from ._version import __version__
from .amount import Amount
from .client import TassiClient
from .constants import (
    ALL_EVENTS,
    Currency,
    Environment,
    LabelStatus,
    OptionType,
    PackageStatus,
    WalletMovementType,
    WebhookEndpointStatus,
)
from .errors import (
    TassiApiError,
    TassiAuthenticationError,
    TassiConflictError,
    TassiError,
    TassiIdempotencyError,
    TassiInvalidParametersError,
    TassiInvalidRequestError,
    TassiNetworkError,
    TassiNotFoundError,
    TassiPermissionError,
    TassiRateLimitError,
    TassiServerError,
    TassiSignatureVerificationError,
    TassiUnprocessableEntityError,
)
from .idempotency_key import IdempotencyKey
from .resources import Labels, PickupPoints, Rates, Shipments, Tracking, Wallet, WebhookEndpoints
from .webhook import Webhook

__all__ = [
    "ALL_EVENTS",
    "Amount",
    "Currency",
    "Environment",
    "IdempotencyKey",
    "LabelStatus",
    "Labels",
    "OptionType",
    "PackageStatus",
    "PickupPoints",
    "Rates",
    "Shipments",
    "TassiApiError",
    "TassiAuthenticationError",
    "TassiClient",
    "TassiConflictError",
    "TassiError",
    "TassiIdempotencyError",
    "TassiInvalidParametersError",
    "TassiInvalidRequestError",
    "TassiNetworkError",
    "TassiNotFoundError",
    "TassiPermissionError",
    "TassiRateLimitError",
    "TassiServerError",
    "TassiSignatureVerificationError",
    "TassiUnprocessableEntityError",
    "Tracking",
    "Wallet",
    "WalletMovementType",
    "Webhook",
    "WebhookEndpointStatus",
    "WebhookEndpoints",
    "__version__",
]
