from datetime import date, datetime, timezone
from decimal import Decimal

from domain.transaction import CryptoTransaction
from tests.unit.fake_price_feed import FakePriceFeed
from tests.unit.fake_transaction_repository import FakeTransactionRepository
from usecases.get_portfolio_summary_usecase import GetPortfolioSummaryUseCase


def _trade(**overrides) -> CryptoTransaction:
    defaults = dict(
        id="1",
        exchange="Test",
        symbol="BTC/EUR",
        side="BUY",
        timestamp=datetime(2025, 6, 1, tzinfo=timezone.utc),
        amount=Decimal("1"),
        price=Decimal("50000"),
        fee_amount=Decimal("0"),
        fee_asset="EUR",
        fiat_value=Decimal("50000"),
    )
    defaults.update(overrides)
    return CryptoTransaction.model_validate(defaults)


async def _repository_with(*transactions: CryptoTransaction) -> FakeTransactionRepository:
    repository = FakeTransactionRepository()
    for transaction in transactions:
        await repository.save(transaction)
    return repository


async def test_computes_market_value_and_unrealized_pnl() -> None:
    repository = await _repository_with(_trade(id="1", amount=Decimal("1"), price=Decimal("50000")))
    price_feed = FakePriceFeed(current_prices={"BTC-EUR": Decimal("60000")}, historical_prices={})
    usecase = GetPortfolioSummaryUseCase(repository, price_feed)

    entries = await usecase.execute(as_of_date=None, vs_currency="EUR", cost_basis_method="fifo")

    btc_entry = next(e for e in entries if e.asset == "BTC")
    assert btc_entry.amount_held == Decimal("1")
    assert btc_entry.cost_basis_total == Decimal("50000")
    assert btc_entry.cost_basis_per_unit == Decimal("50000")
    assert btc_entry.market_price == Decimal("60000")
    assert btc_entry.market_value == Decimal("60000")
    assert btc_entry.unrealized_pnl == Decimal("10000")
    assert btc_entry.price_unavailable is False


async def test_vs_currency_asset_is_excluded_from_results() -> None:
    repository = await _repository_with(_trade(id="1", amount=Decimal("1"), price=Decimal("50000")))
    price_feed = FakePriceFeed(current_prices={"BTC-EUR": Decimal("60000")}, historical_prices={})
    usecase = GetPortfolioSummaryUseCase(repository, price_feed)

    entries = await usecase.execute(as_of_date=None, vs_currency="EUR", cost_basis_method="fifo")

    assert all(e.asset != "EUR" for e in entries)
    assert any(e.asset == "BTC" for e in entries)


async def test_as_of_date_excludes_later_transactions_and_uses_historical_price() -> None:
    repository = await _repository_with(
        _trade(id="1", timestamp=datetime(2025, 6, 1, tzinfo=timezone.utc)),
        _trade(id="2", timestamp=datetime(2026, 1, 15, tzinfo=timezone.utc)),
    )
    cutoff = date(2025, 12, 31)
    price_feed = FakePriceFeed(
        current_prices={}, historical_prices={("BTC-EUR", cutoff): Decimal("70000")}
    )
    usecase = GetPortfolioSummaryUseCase(repository, price_feed)

    entries = await usecase.execute(as_of_date=cutoff, vs_currency="EUR", cost_basis_method="fifo")

    btc_entry = next(e for e in entries if e.asset == "BTC")
    assert btc_entry.amount_held == Decimal("1")
    assert btc_entry.market_price == Decimal("70000")


async def test_zero_position_has_no_market_price_but_zero_value() -> None:
    repository = await _repository_with(
        _trade(id="1", side="BUY", amount=Decimal("1"), price=Decimal("50000")),
        _trade(id="2", side="SELL", amount=Decimal("1"), price=Decimal("55000"), fiat_value=Decimal("55000")),
    )
    price_feed = FakePriceFeed(current_prices={"BTC-EUR": Decimal("60000")}, historical_prices={})
    usecase = GetPortfolioSummaryUseCase(repository, price_feed)

    entries = await usecase.execute(as_of_date=None, vs_currency="EUR", cost_basis_method="fifo")

    btc_entry = next(e for e in entries if e.asset == "BTC")
    assert btc_entry.amount_held == Decimal("0")
    assert btc_entry.market_price is None
    assert btc_entry.market_value == Decimal("0")
    assert btc_entry.price_unavailable is False
    assert btc_entry.realized_pnl == Decimal("5000")


async def test_missing_price_marks_entry_unavailable_without_failing_others() -> None:
    repository = await _repository_with(
        _trade(id="1", symbol="BTC/EUR"),
        _trade(id="2", symbol="ETH/EUR", amount=Decimal("2"), price=Decimal("2000"), fiat_value=Decimal("4000")),
    )
    price_feed = FakePriceFeed(current_prices={"BTC-EUR": Decimal("60000")}, historical_prices={})
    usecase = GetPortfolioSummaryUseCase(repository, price_feed)

    entries = await usecase.execute(as_of_date=None, vs_currency="EUR", cost_basis_method="fifo")

    btc_entry = next(e for e in entries if e.asset == "BTC")
    eth_entry = next(e for e in entries if e.asset == "ETH")
    assert btc_entry.price_unavailable is False
    assert eth_entry.price_unavailable is True
    assert eth_entry.market_value is None
