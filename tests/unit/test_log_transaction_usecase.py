from datetime import datetime, timezone
from decimal import Decimal

import pytest
from pydantic import ValidationError

from tests.unit.fake_transaction_repository import FakeTransactionRepository
from usecases.dto import TransactionUpsertInput
from usecases.log_transaction_usecase import LogTransactionUseCase


@pytest.fixture
def repository() -> FakeTransactionRepository:
    return FakeTransactionRepository()


@pytest.fixture
def usecase(repository: FakeTransactionRepository) -> LogTransactionUseCase:
    return LogTransactionUseCase(repository)


async def test_creates_new_transaction_with_generated_id(usecase: LogTransactionUseCase) -> None:
    result = await usecase.execute(
        TransactionUpsertInput(
            exchange="Binance",
            symbol="BTC/USDT",
            side="BUY",
            timestamp=datetime(2026, 7, 1, tzinfo=timezone.utc),
            amount=Decimal("0.5"),
            price=Decimal("60000.12345678"),
            fee_amount=Decimal("0.0005"),
            fee_asset="BNB",
        )
    )

    assert result.id
    assert result.value == Decimal("0.5") * Decimal("60000.12345678")


async def test_creates_new_transaction_missing_required_field_fails(
    usecase: LogTransactionUseCase,
) -> None:
    with pytest.raises(ValidationError):
        await usecase.execute(TransactionUpsertInput(exchange="Binance", symbol="BTC/USDT"))


async def test_upsert_merges_partial_fields_and_recomputes_value(
    usecase: LogTransactionUseCase,
) -> None:
    created = await usecase.execute(
        TransactionUpsertInput(
            id="order-1",
            exchange="Binance",
            symbol="BTC/USDT",
            side="BUY",
            timestamp=datetime(2026, 7, 1, tzinfo=timezone.utc),
            amount=Decimal("1"),
            price=Decimal("100"),
            fee_amount=Decimal("0"),
            fee_asset="USDT",
        )
    )
    assert created.value == Decimal("100")

    updated = await usecase.execute(TransactionUpsertInput(id="order-1", amount=Decimal("2")))

    assert updated.id == "order-1"
    assert updated.amount == Decimal("2")
    assert updated.price == Decimal("100")
    assert updated.value == Decimal("200")
    assert updated.exchange == "Binance"


async def test_upsert_without_amount_or_price_keeps_existing_value(
    usecase: LogTransactionUseCase,
) -> None:
    await usecase.execute(
        TransactionUpsertInput(
            id="order-2",
            exchange="Coinbase",
            symbol="ETH/USDT",
            side="SELL",
            timestamp=datetime(2026, 7, 1, tzinfo=timezone.utc),
            amount=Decimal("1"),
            price=Decimal("3000"),
            fee_amount=Decimal("1.5"),
            fee_asset="USDT",
        )
    )

    updated = await usecase.execute(TransactionUpsertInput(id="order-2", notes="rivisto"))

    assert updated.notes == "rivisto"
    assert updated.value == Decimal("3000")


async def test_creates_transaction_with_tx_hash_for_onchain_swap(
    usecase: LogTransactionUseCase,
) -> None:
    result = await usecase.execute(
        TransactionUpsertInput(
            exchange="Uniswap",
            tx_hash="0xabc123def456",
            symbol="ETH/SOL",
            side="SELL",
            timestamp=datetime(2026, 7, 1, tzinfo=timezone.utc),
            amount=Decimal("2"),
            price=Decimal("15.5"),
            fee_amount=Decimal("0.002"),
            fee_asset="ETH",
        )
    )

    assert result.tx_hash == "0xabc123def456"
    assert result.symbol == "ETH/SOL"


async def test_upsert_can_add_tx_hash_later(usecase: LogTransactionUseCase) -> None:
    await usecase.execute(
        TransactionUpsertInput(
            id="order-3",
            exchange="Uniswap",
            symbol="ETH/SOL",
            side="SELL",
            timestamp=datetime(2026, 7, 1, tzinfo=timezone.utc),
            amount=Decimal("2"),
            price=Decimal("15.5"),
            fee_amount=Decimal("0.002"),
            fee_asset="ETH",
        )
    )

    updated = await usecase.execute(TransactionUpsertInput(id="order-3", tx_hash="0xabc123def456"))

    assert updated.tx_hash == "0xabc123def456"
