"""Fake in-memory di PriceFeed per i test degli use case di portafoglio."""

from datetime import date
from decimal import Decimal

from interfaces.price_feed import PriceFeed, PriceNotFoundError


class FakePriceFeed(PriceFeed):
    def __init__(
        self,
        current_prices: dict[str, Decimal],
        historical_prices: dict[tuple[str, date], Decimal],
    ) -> None:
        self._current_prices = current_prices
        self._historical_prices = historical_prices

    async def get_current_price(self, asset: str, vs_currency: str) -> Decimal:
        key = f"{asset.upper()}-{vs_currency.upper()}"
        if key not in self._current_prices:
            raise PriceNotFoundError(f"Nessuna quotazione corrente fake per {key}")
        return self._current_prices[key]

    async def get_historical_price(self, asset: str, vs_currency: str, on_date: date) -> Decimal:
        key = f"{asset.upper()}-{vs_currency.upper()}"
        if (key, on_date) not in self._historical_prices:
            raise PriceNotFoundError(f"Nessuna quotazione storica fake per {key} in data {on_date}")
        return self._historical_prices[(key, on_date)]
