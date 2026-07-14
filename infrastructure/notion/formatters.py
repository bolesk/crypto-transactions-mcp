"""Mapping tra CryptoTransaction (domain) e lo schema di properties Notion.

Schema atteso del database Notion (nomi e tipi delle property):
  - "Transaction ID" : title
  - "Tx Hash"         : rich_text
  - "Exchange"        : select
  - "To Exchange"     : select
  - "Symbol"          : select
  - "Side"            : select ("BUY" | "SELL" | "TRANSFER")
  - "Timestamp"       : date (con orario, UTC)
  - "Amount"          : number
  - "Price"           : number
  - "Value"           : number
  - "Fee Amount"      : number
  - "Fee Asset"       : select
  - "Fiat Value"      : number
  - "Fiat Currency"   : select
  - "Notes"           : rich_text
"""

from decimal import Decimal
from typing import Any, Optional

from domain.transaction import CryptoTransaction

TRANSACTION_ID_PROPERTY = "Transaction ID"
TX_HASH_PROPERTY = "Tx Hash"
EXCHANGE_PROPERTY = "Exchange"
TO_EXCHANGE_PROPERTY = "To Exchange"
SYMBOL_PROPERTY = "Symbol"
SIDE_PROPERTY = "Side"
TIMESTAMP_PROPERTY = "Timestamp"
AMOUNT_PROPERTY = "Amount"
PRICE_PROPERTY = "Price"
VALUE_PROPERTY = "Value"
FEE_AMOUNT_PROPERTY = "Fee Amount"
FEE_ASSET_PROPERTY = "Fee Asset"
FIAT_VALUE_PROPERTY = "Fiat Value"
FIAT_CURRENCY_PROPERTY = "Fiat Currency"
NOTES_PROPERTY = "Notes"


def to_notion_properties(transaction: CryptoTransaction) -> dict[str, Any]:
    return {
        TRANSACTION_ID_PROPERTY: {"title": [{"text": {"content": transaction.id}}]},
        TX_HASH_PROPERTY: {
            "rich_text": [{"text": {"content": transaction.tx_hash}}] if transaction.tx_hash else []
        },
        EXCHANGE_PROPERTY: {"select": {"name": transaction.exchange}},
        TO_EXCHANGE_PROPERTY: _optional_select(transaction.to_exchange),
        SYMBOL_PROPERTY: {"select": {"name": transaction.symbol}},
        SIDE_PROPERTY: {"select": {"name": transaction.side}},
        TIMESTAMP_PROPERTY: {"date": {"start": transaction.timestamp.isoformat()}},
        AMOUNT_PROPERTY: {"number": float(transaction.amount)},
        PRICE_PROPERTY: _optional_number(transaction.price),
        VALUE_PROPERTY: _optional_number(transaction.value),
        FEE_AMOUNT_PROPERTY: {"number": float(transaction.fee_amount)},
        FEE_ASSET_PROPERTY: {"select": {"name": transaction.fee_asset}},
        FIAT_VALUE_PROPERTY: _optional_number(transaction.fiat_value),
        FIAT_CURRENCY_PROPERTY: _optional_select(transaction.fiat_currency),
        NOTES_PROPERTY: {
            "rich_text": [{"text": {"content": transaction.notes}}] if transaction.notes else []
        },
    }


def to_transaction(page: dict[str, Any]) -> CryptoTransaction:
    properties = page["properties"]
    return CryptoTransaction.model_validate(
        {
            "id": _title(properties, TRANSACTION_ID_PROPERTY),
            "tx_hash": _rich_text(properties, TX_HASH_PROPERTY),
            "exchange": _select(properties, EXCHANGE_PROPERTY),
            "to_exchange": _select(properties, TO_EXCHANGE_PROPERTY),
            "symbol": _select(properties, SYMBOL_PROPERTY),
            "side": _select(properties, SIDE_PROPERTY),
            "timestamp": properties[TIMESTAMP_PROPERTY]["date"]["start"],
            "amount": properties[AMOUNT_PROPERTY]["number"],
            "price": properties[PRICE_PROPERTY]["number"],
            "value": properties[VALUE_PROPERTY]["number"],
            "fee_amount": properties[FEE_AMOUNT_PROPERTY]["number"],
            "fee_asset": _select(properties, FEE_ASSET_PROPERTY),
            "fiat_value": properties[FIAT_VALUE_PROPERTY]["number"],
            "fiat_currency": _select(properties, FIAT_CURRENCY_PROPERTY),
            "notes": _rich_text(properties, NOTES_PROPERTY),
        }
    )


def _optional_number(value: Optional[Decimal]) -> dict[str, Any]:
    return {"number": float(value) if value is not None else None}


def _optional_select(value: Optional[str]) -> dict[str, Any]:
    return {"select": {"name": value} if value else None}


def _title(properties: dict[str, Any], name: str) -> Optional[str]:
    segments = properties[name]["title"]
    return segments[0]["plain_text"] if segments else None


def _select(properties: dict[str, Any], name: str) -> Optional[str]:
    value = properties[name]["select"]
    return value["name"] if value else None


def _rich_text(properties: dict[str, Any], name: str) -> Optional[str]:
    segments = properties[name]["rich_text"]
    return segments[0]["plain_text"] if segments else None
