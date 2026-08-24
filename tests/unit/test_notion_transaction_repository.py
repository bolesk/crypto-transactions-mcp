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

    page = await repository.find_all(TransactionFilters())

    assert len(page.items) == 1
    assert page.items[0].notes == "seconda"


async def test_find_all_filters_by_symbol_exchange_and_side(
    repository: NotionTransactionRepository,
) -> None:
    await repository.save(_make_transaction(id="1", symbol="BTC/USDT", exchange="Binance", side="BUY"))
    await repository.save(_make_transaction(id="2", symbol="ETH/USDT", exchange="Binance", side="SELL"))
    await repository.save(_make_transaction(id="3", symbol="BTC/USDT", exchange="Coinbase", side="SELL"))

    page = await repository.find_all(TransactionFilters(symbol="BTC/USDT", exchange="Binance"))

    assert [t.id for t in page.items] == ["1"]


async def test_find_all_filters_by_date_range(repository: NotionTransactionRepository) -> None:
    await repository.save(_make_transaction(id="old", timestamp=datetime(2025, 1, 1, tzinfo=timezone.utc)))
    await repository.save(_make_transaction(id="new", timestamp=datetime(2026, 6, 1, tzinfo=timezone.utc)))

    page = await repository.find_all(
        TransactionFilters(date_from=datetime(2026, 1, 1, tzinfo=timezone.utc))
    )

    assert [t.id for t in page.items] == ["new"]


async def test_find_all_walks_multiple_notion_api_pages() -> None:
    """FakeNotionClient(page_size=1) forza più round-trip di query verso
    l'API Notion (cursor interno), non va confuso con limit/offset del
    port: qui verifichiamo solo che il repository li ricomponga tutti."""
    repository = NotionTransactionRepository(FakeNotionClient(page_size=1), database_id="fake-db")
    await repository.save(_make_transaction(id="1"))
    await repository.save(_make_transaction(id="2"))
    await repository.save(_make_transaction(id="3"))

    page = await repository.find_all(TransactionFilters())

    assert {t.id for t in page.items} == {"1", "2", "3"}


async def test_find_all_applies_limit_and_offset(repository: NotionTransactionRepository) -> None:
    await repository.save(_make_transaction(id="1", timestamp=datetime(2026, 1, 1, tzinfo=timezone.utc)))
    await repository.save(_make_transaction(id="2", timestamp=datetime(2026, 2, 1, tzinfo=timezone.utc)))
    await repository.save(_make_transaction(id="3", timestamp=datetime(2026, 3, 1, tzinfo=timezone.utc)))

    page = await repository.find_all(TransactionFilters(), limit=2, offset=1)

    assert [t.id for t in page.items] == ["2", "1"]
    assert page.has_more is False
