from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

import pytest

from domain.transaction import CryptoTransaction
from infrastructure.json_transaction_repository import JsonTransactionRepository
from interfaces.transaction_repository import TransactionFilters


def _make_transaction(**overrides) -> CryptoTransaction:
    defaults = dict(
        id="1",
        exchange="Binance",
        symbol="BTC/USDT",
        side="BUY",
        timestamp=datetime(2026, 1, 1, tzinfo=timezone.utc),
        amount=Decimal("0.12345678"),
        price=Decimal("60000.87654321"),
        value=Decimal("0.12345678") * Decimal("60000.87654321"),
        fee_amount=Decimal("0.0001"),
        fee_asset="BNB",
    )
    defaults.update(overrides)
    return CryptoTransaction.model_validate(defaults)


@pytest.fixture
def repository(tmp_path: Path) -> JsonTransactionRepository:
    return JsonTransactionRepository(storage_path=tmp_path / "crypto_transactions.json")


async def test_save_and_get_by_id_round_trips_decimal_precisely(
    repository: JsonTransactionRepository,
) -> None:
    transaction = _make_transaction()

    await repository.save(transaction)
    loaded = await repository.get_by_id(transaction.id)

    assert loaded == transaction
    assert loaded.amount == Decimal("0.12345678")
    assert loaded.price == Decimal("60000.87654321")


async def test_save_with_existing_id_overwrites(repository: JsonTransactionRepository) -> None:
    await repository.save(_make_transaction(id="1", notes="prima versione"))
    await repository.save(_make_transaction(id="1", notes="seconda versione"))

    all_transactions = await repository.find_all(TransactionFilters())

    assert len(all_transactions) == 1
    assert all_transactions[0].notes == "seconda versione"


async def test_get_by_id_returns_none_when_missing(repository: JsonTransactionRepository) -> None:
    assert await repository.get_by_id("missing") is None


async def test_find_all_applies_filters(repository: JsonTransactionRepository) -> None:
    await repository.save(_make_transaction(id="1", symbol="BTC/USDT", exchange="Binance"))
    await repository.save(_make_transaction(id="2", symbol="ETH/USDT", exchange="Binance"))

    result = await repository.find_all(TransactionFilters(symbol="ETH/USDT"))

    assert [t.id for t in result] == ["2"]


async def test_transfer_round_trips_with_null_price_and_value(
    repository: JsonTransactionRepository,
) -> None:
    transfer = _make_transaction(
        id="transfer-1",
        symbol="BTC",
        side="TRANSFER",
        to_exchange="Coinbase",
        price=None,
        value=None,
    )

    await repository.save(transfer)
    loaded = await repository.get_by_id("transfer-1")

    assert loaded == transfer
    assert loaded.price is None
    assert loaded.value is None
    assert loaded.to_exchange == "Coinbase"
