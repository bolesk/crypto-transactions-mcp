"""Entry point pubblico del motore di cost-basis: calcola la posizione
netta e il costo medio di ogni asset a partire dallo storico delle
transazioni, con il metodo scelto.

Ogni trade BUY/SELL tocca simmetricamente due asset (base e quote): uno
viene acquisito, l'altro ceduto. fiat_value rappresenta il controvalore
fiat dell'intero trade, applicato a entrambe le gambe. I TRANSFER vengono
ignorati (spostano custodia, non cambiano la posizione totale)."""

from decimal import Decimal
from typing import Literal, Optional

from domain.asset_position import AssetPosition
from domain.policies.cost_basis_engine.base import CostBasisEngine
from domain.policies.cost_basis_engine.fifo import FifoEngine
from domain.policies.cost_basis_engine.weighted_average import WeightedAverageEngine
from domain.transaction import CryptoTransaction

CostBasisMethod = Literal["weighted_average", "fifo"]


def compute_positions(
    transactions: list[CryptoTransaction], method: CostBasisMethod
) -> dict[str, AssetPosition]:
    trades: list[CryptoTransaction] = sorted(
        (t for t in transactions if t.side in ("BUY", "SELL")), key=lambda t: t.timestamp
    )
    engine: CostBasisEngine = (
        WeightedAverageEngine() if method == "weighted_average" else FifoEngine()
    )

    for trade in trades:
        parts: list[str] = trade.symbol.split("/", 1)
        if len(parts) != 2 or not parts[0] or not parts[1]:
            continue
        base: str = parts[0]
        quote: str = parts[1]

        acquired_asset: str
        acquired_amount: Optional[Decimal]
        disposed_asset: str
        disposed_amount: Optional[Decimal]
        if trade.side == "BUY":
            acquired_asset, acquired_amount = base, trade.amount
            disposed_asset, disposed_amount = quote, trade.value
        else:
            acquired_asset, acquired_amount = quote, trade.value
            disposed_asset, disposed_amount = base, trade.amount

        if acquired_amount is None or disposed_amount is None:
            continue

        unit_cost: Optional[Decimal] = (
            trade.fiat_value / acquired_amount if trade.fiat_value is not None else None
        )
        unit_proceeds: Optional[Decimal] = (
            trade.fiat_value / disposed_amount if trade.fiat_value is not None else None
        )

        engine.acquire(acquired_asset, acquired_amount, unit_cost)
        engine.dispose(disposed_asset, disposed_amount, unit_proceeds)

    return engine.positions()
