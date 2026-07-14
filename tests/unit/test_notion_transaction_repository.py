from datetime import datetime, timezone
from decimal import Decimal

import pytest

from domain.transaction import CryptoTransaction
from infrastructure.notion_transaction_repository import NotionTransactionRepository
from interfaces.transaction_repository import TransactionFilters
from tests.unit.fake_notion_client import FakeNotionClient


def _make_transaction(**overrides) -> CryptoTransaction:
    defaults = dict(
        id="order-1",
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
def repository() -> NotionTransactionRepository:
    return NotionTransactionRepository(FakeNotionClient(), database_id="fake-db")


async def test_save_then_get_by_id(repository: NotionTransactionRepository) -> None:
    transaction = _make_transaction()

    await repository.save(transaction)
    result = await repository.get_by_id("order-1")

    assert result is not None
    assert result.id == "order-1"
    assert result.exchange == "Binance"


async def test_get_by_id_returns_none_when_missing(repository: NotionTransactionRepository) -> None:
    assert await repository.get_by_id("missing") is None


async def test_save_with_existing_id_updates_same_page(repository: NotionTransactionRepository) -> None:
    await repository.save(_make_transaction(id="order-1", notes="prima"))
    await repository.save(_make_transaction(id="order-1", notes="seconda"))

    all_transactions = await repository.find_all(TransactionFilters())

    assert len(all_transactions) == 1
    assert all_transactions[0].notes == "seconda"


async def test_find_all_filters_by_symbol_exchange_and_side(
    repository: NotionTransactionRepository,
) -> None:
    await repository.save(_make_transaction(id="1", symbol="BTC/USDT", exchange="Binance", side="BUY"))
    await repository.save(_make_transaction(id="2", symbol="ETH/USDT", exchange="Binance", side="SELL"))
    await repository.save(_make_transaction(id="3", symbol="BTC/USDT", exchange="Coinbase", side="SELL"))

    result = await repository.find_all(TransactionFilters(symbol="BTC/USDT", exchange="Binance"))

    assert [t.id for t in result] == ["1"]


async def test_find_all_filters_by_date_range(repository: NotionTransactionRepository) -> None:
    await repository.save(_make_transaction(id="old", timestamp=datetime(2025, 1, 1, tzinfo=timezone.utc)))
    await repository.save(_make_transaction(id="new", timestamp=datetime(2026, 6, 1, tzinfo=timezone.utc)))

    result = await repository.find_all(
        TransactionFilters(date_from=datetime(2026, 1, 1, tzinfo=timezone.utc))
    )

    assert [t.id for t in result] == ["new"]


async def test_find_all_paginates_across_multiple_pages() -> None:
    repository = NotionTransactionRepository(FakeNotionClient(page_size=1), database_id="fake-db")
    await repository.save(_make_transaction(id="1"))
    await repository.save(_make_transaction(id="2"))
    await repository.save(_make_transaction(id="3"))

    result = await repository.find_all(TransactionFilters())

    assert {t.id for t in result} == {"1", "2", "3"}
