"""Risultato di get_asset_price: quotazione di un asset, corrente o a una
data specifica."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Optional


@dataclass(frozen=True)
class AssetPriceResult:
    asset: str
    vs_currency: str
    price: Decimal
    as_of_date: Optional[date]
