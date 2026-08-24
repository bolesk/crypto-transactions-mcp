"""Use case: quotazione di un asset, corrente o a una data specifica."""

from datetime import date
from decimal import Decimal
from typing import Optional

from domain.dto.asset_price import AssetPriceResult
from interfaces.price_feed import PriceFeed


class GetAssetPriceUseCase:
    def __init__(self, price_feed: PriceFeed) -> None:
        self._price_feed = price_feed

    async def execute(
        self, asset: str, vs_currency: str, as_of_date: Optional[date]
    ) -> AssetPriceResult:
        price: Decimal
        if asset.upper() == vs_currency.upper():
            price = Decimal(1)
        elif as_of_date is None or as_of_date >= date.today():
            price = await self._price_feed.get_current_price(asset, vs_currency)
        else:
            price = await self._price_feed.get_historical_price(asset, vs_currency, as_of_date)

        return AssetPriceResult(
            asset=asset.upper(), vs_currency=vs_currency.upper(), price=price, as_of_date=as_of_date
        )
