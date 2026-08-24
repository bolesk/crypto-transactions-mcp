from datetime import date
from decimal import Decimal

import pytest

from interfaces.price_feed import PriceNotFoundError
from tests.unit.fake_price_feed import FakePriceFeed
from usecases.get_asset_price_usecase import GetAssetPriceUseCase


async def test_returns_current_price_when_no_date_given() -> None:
    feed = FakePriceFeed(current_prices={"BTC-EUR": Decimal("66000")}, historical_prices={})
    usecase = GetAssetPriceUseCase(feed)

    result = await usecase.execute("btc", "eur", as_of_date=None)

    assert result.asset == "BTC"
    assert result.vs_currency == "EUR"
    assert result.price == Decimal("66000")
    assert result.as_of_date is None


async def test_returns_historical_price_for_past_date() -> None:
    target_date = date(2025, 12, 31)
    feed = FakePriceFeed(
        current_prices={}, historical_prices={("BTC-EUR", target_date): Decimal("70000")}
    )
    usecase = GetAssetPriceUseCase(feed)

    result = await usecase.execute("BTC", "EUR", as_of_date=target_date)

    assert result.price == Decimal("70000")
    assert result.as_of_date == target_date


async def test_same_asset_and_vs_currency_returns_one_without_calling_feed() -> None:
    feed = FakePriceFeed(current_prices={}, historical_prices={})
    usecase = GetAssetPriceUseCase(feed)

    result = await usecase.execute("EUR", "EUR", as_of_date=None)

    assert result.price == Decimal(1)


async def test_propagates_price_not_found() -> None:
    feed = FakePriceFeed(current_prices={}, historical_prices={})
    usecase = GetAssetPriceUseCase(feed)

    with pytest.raises(PriceNotFoundError):
        await usecase.execute("DOESNOTEXIST", "EUR", as_of_date=None)
