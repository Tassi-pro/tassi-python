"""API values, as constants."""

from __future__ import annotations


class Environment:
    SANDBOX = "sandbox"
    PRODUCTION = "production"


class Currency:
    """The only currency Tassi accepts."""

    EUR = "EUR"


class OptionType:
    """Delivery option types, as in `option_type` of rates and delivery options."""

    EXPRESS = "express"
    STANDARD = "standard"
    ECONOMY = "economy"
    ALL = [EXPRESS, STANDARD, ECONOMY]


class PackageStatus:
    """Package statuses, as sent in `status` and in `package.*` webhook events."""

    CREATED = "created"
    PENDING_CARRIER_CONFIRMATION = "pending_carrier_confirmation"
    CONFIRMED = "confirmed"
    LABEL_PRINTED = "label_printed"
    AWAITING_PICKUP = "awaiting_pickup"
    PICKED_UP = "picked_up"
    IN_TRANSIT = "in_transit"
    OUT_FOR_DELIVERY = "out_for_delivery"
    DELIVERY_ATTEMPTED = "delivery_attempted"
    #: Kept after the last failed attempt, before going back to the sender.
    ON_HOLD = "on_hold"
    #: Stopped at customs, waiting for an action.
    CUSTOMS_HOLD = "customs_hold"
    #: On its way back to the sender.
    RETURNING = "returning"
    DELIVERED = "delivered"
    CONFIRM_DELIVERED = "confirm_delivered"
    EXCEPTION = "exception"
    CANCELLED = "cancelled"
    ROUTE_REJECTED = "route_rejected"
    RETURNED = "returned"

    #: Statuses after which the package no longer changes.
    FINAL: list[str] = [DELIVERED, CONFIRM_DELIVERED, CANCELLED, ROUTE_REJECTED, RETURNED]


class LabelStatus:
    """Shipping label statuses."""

    GENERATED = "generated"
    PRINTED = "printed"
    FAILED = "failed"
    EXPIRED = "expired"

    #: Statuses of a label that can be printed.
    PRINTABLE: list[str] = [GENERATED, PRINTED]


class WalletMovementType:
    CREDIT = "credit"
    DEBIT = "debit"
    ALL = [CREDIT, DEBIT]


class WebhookEndpointStatus:
    ENABLED = "enabled"
    DISABLED = "disabled"


#: Subscribes a webhook endpoint to every event type.
ALL_EVENTS = ["*"]
