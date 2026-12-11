from __future__ import annotations

from .._types import Record
from ..amount import Amount
from ..constants import WalletMovementType
from ..errors import TassiInvalidParametersError
from ._resource import Resource

_AMOUNT_FIELDS = ("balance", "held_amount", "available_balance")


class Wallet(Resource):
    def get(self) -> Record:
        """{wallet: {balance, held_amount, available_balance, currency, last_move_date}}.

        The API sends the amounts as numbers: they come back as strings ("988.65").
        """
        data = self._transport.request("GET", "/marketplace_module/wallet")
        wallet = data.get("wallet")
        if isinstance(wallet, dict):
            data["wallet"] = {
                **wallet,
                **{field: Amount.normalize(wallet[field]) for field in _AMOUNT_FIELDS if field in wallet},
            }
        return data

    def history(self, *, type: str | None = None, page: int | None = None, per_page: int | None = None) -> Record:
        """{wallet_movements: [...], meta: {...}}. type: "credit" or "debit"."""
        if type is not None and type not in WalletMovementType.ALL:
            raise TassiInvalidParametersError(['type must be "credit" or "debit".'])
        return self._transport.request(
            "GET", "/marketplace_module/wallet/history", query={"type": type, "page": page, "per_page": per_page}
        )
