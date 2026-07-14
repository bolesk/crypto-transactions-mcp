from datetime import datetime, timezone
from decimal import Decimal

import pytest
from pydantic import ValidationError

from tests.unit.fake_transaction_repository import FakeTransactionRepository
from usecases.dto import TransferUpsertInput
from usecases.log_transfer_usecase import LogTransferUseCase


@pytest.fixture
def repository() -> FakeTransactionRepository:
    return FakeTransactionRepository()


@pytest.fixture
def usecase(repository: FakeTransactionRepository) -> LogTransferUseCase:
    return LogTransferUseCase(repository)


async def test_creates_transfer_with_generated_id_and_forced_side(
    usecase: LogTransferUseCase,
) -> None:
    result = await usecase.execute(
        TransferUpsertInput(
            exchange="Binance",
            to_exchange="Coinbase",
            symbol="BTC",
            timestamp=datetime(2026, 7, 1, tzinfo=timezone.utc),
            amount=Decimal("0.5"),
            fee_amount=Decimal("0.0001"),
            fee_asset="BTC",
        )
    )

    assert result.id
    assert result.side == "TRANSFER"
    assert result.to_exchange == "Coinbase"
    assert result.price is None
    assert result.value is None


async def test_creates_transfer_missing_to_exchange_fails(usecase: LogTransferUseCase) -> None:
    with pytest.raises(ValidationError):
        await usecase.execute(
            TransferUpsertInput(
                exchange="Binance",
                symbol="BTC",
                timestamp=datetime(2026, 7, 1, tzinfo=timezone.utc),
                amount=Decimal("0.5"),
                fee_amount=Decimal("0.0001"),
                fee_asset="BTC",
            )
        )


async def test_upsert_merges_partial_fields(usecase: LogTransferUseCase) -> None:
    await usecase.execute(
        TransferUpsertInput(
            id="transfer-1",
            exchange="Binance",
            to_exchange="Coinbase",
            symbol="BTC",
            timestamp=datetime(2026, 7, 1, tzinfo=timezone.utc),
            amount=Decimal("0.5"),
            fee_amount=Decimal("0.0001"),
            fee_asset="BTC",
        )
    )

    updated = await usecase.execute(
        TransferUpsertInput(id="transfer-1", tx_hash="0xabc", notes="confermato")
    )

    assert updated.id == "transfer-1"
    assert updated.tx_hash == "0xabc"
    assert updated.notes == "confermato"
    assert updated.to_exchange == "Coinbase"
    assert updated.side == "TRANSFER"
