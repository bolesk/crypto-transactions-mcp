from datetime import datetime, timezone
from decimal import Decimal

import pytest

from domain.transaction import CryptoTransaction
from domain.transaction_page import TransactionPage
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

    page: TransactionPage = await usecase.execute(TransactionFilters(symbol="BTC/USDT"))

    assert {t.id for t in page.items} == {"1", "3"}


async def test_filters_by_exchange_and_side(repository_with_data: FakeTransactionRepository) -> None:
    usecase = GetTransactionHistoryUseCase(repository_with_data)

    page: TransactionPage = await usecase.execute(TransactionFilters(exchange="Binance", side="SELL"))

    assert [t.id for t in page.items] == ["2"]


async def test_no_filters_returns_everything(repository_with_data: FakeTransactionRepository) -> None:
    usecase = GetTransactionHistoryUseCase(repository_with_data)

    page: TransactionPage = await usecase.execute(TransactionFilters())

    assert len(page.items) == 3
    assert page.has_more is False


async def test_sorted_by_timestamp_descending() -> None:
    repository = FakeTransactionRepository()
    await repository.save(_make_transaction(id="old", timestamp=datetime(2026, 1, 1, tzinfo=timezone.utc)))
    await repository.save(_make_transaction(id="new", timestamp=datetime(2026, 6, 1, tzinfo=timezone.utc)))
    await repository.save(_make_transaction(id="mid", timestamp=datetime(2026, 3, 1, tzinfo=timezone.utc)))
    usecase = GetTransactionHistoryUseCase(repository)

    page: TransactionPage = await usecase.execute(TransactionFilters())

    assert [t.id for t in page.items] == ["new", "mid", "old"]


async def test_limit_and_offset_paginate_with_has_more(repository_with_data: FakeTransactionRepository) -> None:
    usecase = GetTransactionHistoryUseCase(repository_with_data)

    first_page: TransactionPage = await usecase.execute(TransactionFilters(), limit=2, offset=0)
    second_page: TransactionPage = await usecase.execute(TransactionFilters(), limit=2, offset=2)

    assert len(first_page.items) == 2
    assert first_page.has_more is True
    assert len(second_page.items) == 1
    assert second_page.has_more is False
