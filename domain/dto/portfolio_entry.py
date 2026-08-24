"""Riga di output di get_portfolio_summary: la posizione di un asset
(calcolata da AssetPosition) combinata col suo valore di mercato."""

from dataclasses import dataclass
from decimal import Decimal
from typing import Optional


@dataclass(frozen=True)
class PortfolioEntry:
    asset: str
    amount_held: Decimal
    cost_basis_total: Decimal
    cost_basis_covered_amount: Decimal
    cost_basis_per_unit: Optional[Decimal]
    realized_pnl: Decimal
    excluded_leg_count: int
    market_price: Optional[Decimal]
    market_value: Optional[Decimal]
    unrealized_pnl: Optional[Decimal]
    price_unavailable: bool
