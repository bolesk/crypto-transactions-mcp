from datetime import datetime, timezone
from decimal import Decimal

import pytest

from domain.transaction import CryptoTransaction
from interfaces.transaction_repository import TransactionFilters
from tests.unit.fake_transaction_repository import FakeTransactionRepository
from usecases.get_transaction_history_usecase import GetTransactionHistoryUseCase


def _make_transaction(**overrides) -> CryptoTransaction:
    defaults = dict(
        id="1",
        exchange="Binance",
        symbol="BTC/USDT",
        side="BUY",
        timestamp=datetime(2026, 1, 1, tzinfo=timezone.utc),
        amount=Decimal("1"),
        price=Decimal("100"),
        value=Decimal("100"),
        fee_amount=Decimal("0"),
        fee_asset="USDT",
    )
    defaults.update(overrides)
    return CryptoTransaction.model_validate(defaults)


@pytest.fixture
async def repository_with_data() -> FakeTransactionRepository:
    repository = FakeTransactionRepository()
    await repository.save(_make_transaction(id="1", symbol="BTC/USDT", exchange="Binance", side="BUY"))
    await repository.save(_make_transaction(id="2", symbol="ETH/USDT", exchange="Binance", side="SELL"))
    await repository.save(_make_transaction(id="3", symbol="BTC/USDT", exchange="Coinbase", side="SELL"))
    return repository


async def test_filters_by_symbol(repository_with_data: FakeTransactionRepository) -> None:
    usecase = GetTransactionHistoryUseCase(repository_with_data)

    result = await usecase.execute(TransactionFilters(symbol="BTC/USDT"))

    assert {t.id for t in result} == {"1", "3"}


async def test_filters_by_exchange_and_side(repository_with_data: FakeTransactionRepository) -> None:
    usecase = GetTransactionHistoryUseCase(repository_with_data)

    result = await usecase.execute(TransactionFilters(exchange="Binance", side="SELL"))

    assert [t.id for t in result] == ["2"]


async def test_no_filters_returns_everything(repository_with_data: FakeTransactionRepository) -> None:
    usecase = GetTransactionHistoryUseCase(repository_with_data)

    result = await usecase.execute(TransactionFilters())

    assert len(result) == 3
