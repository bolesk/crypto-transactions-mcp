from datetime import datetime, timezone
from decimal import Decimal

import pytest
from pydantic import ValidationError

from domain.transaction import CryptoTransaction

_BASE_FIELDS = dict(
    id="1",
    exchange="Binance",
    symbol="BTC/USDT",
    timestamp=datetime(2026, 1, 1, tzinfo=timezone.utc),
    amount=Decimal("1"),
    fee_amount=Decimal("0"),
    fee_asset="USDT",
)


def test_buy_requires_price_and_value() -> None:
    with pytest.raises(ValidationError):
        CryptoTransaction.model_validate({**_BASE_FIELDS, "side": "BUY"})


def test_buy_with_price_computes_value() -> None:
    transaction = CryptoTransaction.model_validate(
        {**_BASE_FIELDS, "side": "BUY", "price": Decimal("100")}
    )

    assert transaction.value == Decimal("100")


def test_transfer_requires_to_exchange() -> None:
    with pytest.raises(ValidationError):
        CryptoTransaction.model_validate({**_BASE_FIELDS, "side": "TRANSFER"})


def test_transfer_without_price_is_valid() -> None:
    transaction = CryptoTransaction.model_validate(
        {**_BASE_FIELDS, "side": "TRANSFER", "to_exchange": "Coinbase", "symbol": "BTC"}
    )

    assert transaction.price is None
    assert transaction.value is None
    assert transaction.to_exchange == "Coinbase"


def test_transfer_can_carry_fiat_value() -> None:
    transaction = CryptoTransaction.model_validate(
        {
            **_BASE_FIELDS,
            "side": "TRANSFER",
            "to_exchange": "Coinbase",
            "symbol": "BTC",
            "fiat_value": Decimal("500.50"),
            "fiat_currency": "EUR",
        }
    )

    assert transaction.fiat_value == Decimal("500.50")
    assert transaction.fiat_currency == "EUR"
