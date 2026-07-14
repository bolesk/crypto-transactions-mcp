"""Schemi di input per i use case dell'applicazione."""

from datetime import datetime
from decimal import Decimal
from typing import Literal, Optional

from pydantic import BaseModel


class TransactionUpsertInput(BaseModel):
    """Input di log_transaction (trade BUY/SELL, incluso lo swap crypto/crypto):
    tutti i campi sono opzionali per supportare l'update parziale di una
    transazione esistente (upsert per id)."""

    id: Optional[str] = None
    tx_hash: Optional[str] = None
    exchange: Optional[str] = None
    symbol: Optional[str] = None
    side: Optional[Literal["BUY", "SELL"]] = None
    timestamp: Optional[datetime] = None
    amount: Optional[Decimal] = None
    price: Optional[Decimal] = None
    value: Optional[Decimal] = None
    fee_amount: Optional[Decimal] = None
    fee_asset: Optional[str] = None
    fiat_value: Optional[Decimal] = None
    fiat_currency: Optional[str] = None
    notes: Optional[str] = None


class TransferUpsertInput(BaseModel):
    """Input di log_transfer (spostamento dello stesso asset tra due
    custodie, non un trade): tutti i campi sono opzionali per supportare
    l'update parziale di una transazione esistente (upsert per id). Non ha
    side/price/value: side è sempre TRANSFER, price/value non si applicano."""

    id: Optional[str] = None
    tx_hash: Optional[str] = None
    exchange: Optional[str] = None
    to_exchange: Optional[str] = None
    symbol: Optional[str] = None
    timestamp: Optional[datetime] = None
    amount: Optional[Decimal] = None
    fee_amount: Optional[Decimal] = None
    fee_asset: Optional[str] = None
    fiat_value: Optional[Decimal] = None
    fiat_currency: Optional[str] = None
    notes: Optional[str] = None
