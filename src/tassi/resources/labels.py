from __future__ import annotations

from typing import Optional

from .._types import Record
from .._validation import assert_positive_id
from ..constants import LabelStatus
from ._resource import Resource


class Labels(Resource):
    """The download_url requires no key and expires after 2 hours: never store it."""

    def list(self, package_id: int) -> Record:
        """{shipping_labels: [...]}, most recent first."""
        return self._transport.request("GET", f"/packages/{assert_positive_id(package_id)}/shipping_labels")

    def get(self, package_id: int, label_id: int) -> Record:
        """{shipping_label: {...}}"""
        return self._transport.request(
            "GET", f"/packages/{assert_positive_id(package_id)}/shipping_labels/{assert_positive_id(label_id)}"
        )

    def latest(self, package_id: int) -> Optional[Record]:
        """Most recent label ready to print, or None."""
        for label in self.list(package_id).get("shipping_labels") or []:
            if isinstance(label, dict) and label.get("status") in LabelStatus.PRINTABLE:
                return label
        return None
