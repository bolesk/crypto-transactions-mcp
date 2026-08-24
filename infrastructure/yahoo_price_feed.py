"""Adapter PriceFeed basato su Yahoo Finance (via yfinance, nessuna API key
richiesta). Ticker crypto nel formato "{ASSET}-{VS_CURRENCY}", es. BTC-EUR."""

import asyncio
from datetime import date, timedelta
from decimal import Decimal

import yfinance as yf

from interfaces.price_feed import PriceFeed, PriceNotFoundError


class YahooPriceFeed(PriceFeed):
    async def get_current_price(self, asset: str, vs_currency: str) -> Decimal:
        return await asyncio.to_thread(self._fetch_current_price, asset, vs_currency)

    async def get_historical_price(self, asset: str, vs_currency: str, on_date: date) -> Decimal:
        return await asyncio.to_thread(self._fetch_historical_price, asset, vs_currency, on_date)

    def _fetch_current_price(self, asset: str, vs_currency: str) -> Decimal:
        ticker = self._ticker(asset, vs_currency)
        try:
            price = yf.Ticker(ticker).fast_info.last_price
        except Exception as error:
            raise PriceNotFoundError(f"Nessuna quotazione corrente trovata per {ticker}") from error
        if price is None:
            raise PriceNotFoundError(f"Nessuna quotazione corrente trovata per {ticker}")
        return Decimal(str(price))

    def _fetch_historical_price(self, asset: str, vs_currency: str, on_date: date) -> Decimal:
        ticker = self._ticker(asset, vs_currency)
        try:
            history = yf.Ticker(ticker).history(start=on_date, end=on_date + timedelta(days=1))
        except Exception as error:
            raise PriceNotFoundError(
                f"Nessuna quotazione storica trovata per {ticker} in data {on_date}"
            ) from error
        if history.empty:
            raise PriceNotFoundError(f"Nessuna quotazione storica trovata per {ticker} in data {on_date}")
        return Decimal(str(history["Close"].iloc[-1]))

    @staticmethod
    def _ticker(asset: str, vs_currency: str) -> str:
        return f"{asset.upper()}-{vs_currency.upper()}"
