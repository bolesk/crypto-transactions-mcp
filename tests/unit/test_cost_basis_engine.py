from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

from domain.transaction import CryptoTransaction
from domain.policies.cost_basis_engine.compute_positions import compute_positions

_START = datetime(2025, 1, 1, tzinfo=timezone.utc)


def _trade(offset_days: int, **overrides) -> CryptoTransaction:
    defaults = dict(
        id=str(uuid4()),
        exchange="Test",
        symbol="BTC/EUR",
        side="BUY",
        timestamp=_START + timedelta(days=offset_days),
        amount=Decimal("1"),
        price=Decimal("20000"),
        fee_amount=Decimal("0"),
        fee_asset="EUR",
    )
    defaults.update(overrides)
    if "fiat_value" not in overrides:
        defaults["fiat_value"] = defaults["amount"] * defaults["price"]
    return CryptoTransaction.model_validate(defaults)


def _transfer(offset_days: int, **overrides) -> CryptoTransaction:
    defaults = dict(
        id=str(uuid4()),
        exchange="Binance",
        to_exchange="Coinbase",
        symbol="BTC",
        side="TRANSFER",
        timestamp=_START + timedelta(days=offset_days),
        amount=Decimal("1"),
        fee_amount=Decimal("0"),
        fee_asset="BTC",
    )
    defaults.update(overrides)
    return CryptoTransaction.model_validate(defaults)


def test_weighted_average_and_fifo_diverge_on_realized_pnl() -> None:
    trades = [
        _trade(0, price=Decimal("20000")),
        _trade(1, price=Decimal("40000")),
        _trade(2, side="SELL", price=Decimal("50000")),
    ]

    weighted = compute_positions(trades, "weighted_average")["BTC"]
    fifo = compute_positions(trades, "fifo")["BTC"]

    assert weighted.amount_held == Decimal("1")
    assert weighted.cost_basis_total == Decimal("30000")
    assert weighted.realized_pnl == Decimal("20000")

    assert fifo.amount_held == Decimal("1")
    assert fifo.cost_basis_total == Decimal("40000")
    assert fifo.realized_pnl == Decimal("30000")


def test_transfer_does_not_affect_position() -> None:
    trades = [_trade(0), _transfer(1)]

    positions = compute_positions(trades, "fifo")

    assert positions["BTC"].amount_held == Decimal("1")
    assert "TRANSFER" not in positions


def test_swap_disposes_base_asset_and_acquires_quote_asset() -> None:
    trades = [
        _trade(0, symbol="ETH/EUR", price=Decimal("2000"), amount=Decimal("2")),
        _trade(
            1,
            symbol="ETH/BTC",
            side="SELL",
            amount=Decimal("1"),
            price=Decimal("0.05"),
            fiat_value=Decimal("2200"),
        ),
    ]

    positions = compute_positions(trades, "fifo")

    assert positions["ETH"].amount_held == Decimal("1")
    assert positions["BTC"].amount_held == Decimal("0.05")
    assert positions["BTC"].cost_basis_total == Decimal("2200")
    assert positions["ETH"].realized_pnl == Decimal("2200") - Decimal("2000")


def test_missing_fiat_value_excludes_from_cost_basis_but_keeps_position() -> None:
    trades = [_trade(0, fiat_value=None)]

    position = compute_positions(trades, "weighted_average")["BTC"]

    assert position.amount_held == Decimal("1")
    assert position.cost_basis_total == Decimal("0")
    assert position.cost_basis_covered_amount == Decimal("0")
    assert position.excluded_leg_count == 1


def test_malformed_symbol_is_skipped_without_crashing() -> None:
    trades = [_trade(0, symbol="BTC")]

    positions = compute_positions(trades, "fifo")

    assert positions == {}


def test_fifo_partial_lot_consumption() -> None:
    trades = [
        _trade(0, amount=Decimal("2"), price=Decimal("10000")),
        _trade(1, side="SELL", amount=Decimal("0.5"), price=Decimal("15000")),
    ]

    position = compute_positions(trades, "fifo")["BTC"]

    assert position.amount_held == Decimal("1.5")
    assert position.cost_basis_total == Decimal("1.5") * Decimal("10000")
    assert position.realized_pnl == Decimal("0.5") * (Decimal("15000") - Decimal("10000"))
