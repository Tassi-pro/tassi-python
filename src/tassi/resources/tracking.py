from __future__ import annotations

from urllib.parse import quote

from .._types import Record
from ..errors import TassiInvalidParametersError
from ._resource import Resource


class Tracking(Resource):
    def get(self, tracking_number: str) -> Record:
        """Public tracking by tracking number. No API key is sent."""
        trimmed = tracking_number.strip()
        if trimmed == "":
            raise TassiInvalidParametersError(["The tracking number is empty."])
        return self._transport.request("GET", f"/tracking/{quote(trimmed, safe='')}", authenticated=False)
