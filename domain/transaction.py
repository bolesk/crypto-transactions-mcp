"""Entità di dominio per il tracciamento di transazioni crypto."""

from datetime import datetime
from decimal import Decimal
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, model_validator


class CryptoTransaction(BaseModel):
    """Una transazione crypto: un trade (BUY/SELL, incluso uno swap
    crypto/crypto) oppure un transfer dello stesso asset tra due custodie.

    Per BUY/SELL sono obbligatori price e value. Per TRANSFER è obbligatorio
    to_exchange e price/value non si applicano (non c'è un prezzo di scambio)."""

    model_config = ConfigDict(frozen=True)

    id: str
    tx_hash: Optional[str] = None
    exchange: str
    to_exchange: Optional[str] = None
    symbol: str
    side: Literal["BUY", "SELL", "TRANSFER"]
    timestamp: datetime
    amount: Decimal
    price: Optional[Decimal] = None
    value: Optional[Decimal] = None
    fee_amount: Decimal
    fee_asset: str
    fiat_value: Optional[Decimal] = None
    fiat_currency: Optional[str] = None
    notes: Optional[str] = None

    @model_validator(mode="before")
    @classmethod
    def _compute_value_if_missing(cls, data: object) -> object:
        if isinstance(data, dict) and data.get("value") is None:
            amount = data.get("amount")
            price = data.get("price")
            if amount is not None and price is not None:
                data = {**data, "value": Decimal(str(amount)) * Decimal(str(price))}
        return data

    @model_validator(mode="after")
    def _validate_side_specific_requirements(self) -> "CryptoTransaction":
        if self.side in ("BUY", "SELL") and (self.price is None or self.value is None):
            raise ValueError("price e value sono obbligatori per una transazione BUY/SELL")
        if self.side == "TRANSFER" and self.to_exchange is None:
            raise ValueError("to_exchange è obbligatorio per una transazione TRANSFER")
        return self
