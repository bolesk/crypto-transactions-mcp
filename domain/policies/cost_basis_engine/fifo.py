"""Implementazione FIFO del CostBasisEngine."""

from collections import deque
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Optional

from domain.asset_position import AssetPosition
from domain.policies.cost_basis_engine.base import CostBasisEngine


@dataclass
class Lot:
    """Un lotto acquisito in un preciso momento, con il suo costo unitario
    (None se la transazione non aveva fiat_value)."""

    amount: Decimal
    unit_cost: Optional[Decimal]


@dataclass
class FifoState:
    """Posizione di un singolo asset col metodo FIFO: sa da sola come
    acquisire (accoda un lotto), cedere (consuma i lotti più vecchi), ed
    esporsi come AssetPosition."""

    asset: str
    lots: deque[Lot] = field(default_factory=deque)
    realized_pnl: Decimal = Decimal(0)
    excluded_leg_count: int = 0

    def acquire(self, amount: Decimal, unit_cost: Optional[Decimal]) -> None:
        if unit_cost is None:
            self.excluded_leg_count += 1
        self.lots.append(Lot(amount=amount, unit_cost=unit_cost))

    def dispose(self, amount: Decimal, unit_proceeds: Optional[Decimal]) -> None:
        if unit_proceeds is None:
            self.excluded_leg_count += 1

        remaining: Decimal = amount
        while remaining > 0 and self.lots:
            oldest_lot: Lot = self.lots[0]
            consumed: Decimal = min(oldest_lot.amount, remaining)
            if oldest_lot.unit_cost is not None and unit_proceeds is not None:
                self.realized_pnl += consumed * (unit_proceeds - oldest_lot.unit_cost)
            if consumed == oldest_lot.amount:
                self.lots.popleft()
            else:
                oldest_lot.amount -= consumed
            remaining -= consumed

    def to_asset_position(self) -> AssetPosition:
        known_lots: list[Lot] = [lot for lot in self.lots if lot.unit_cost is not None]
        return AssetPosition(
            asset=self.asset,
            amount_held=sum((lot.amount for lot in self.lots), Decimal(0)),
            cost_basis_total=sum((lot.amount * lot.unit_cost for lot in known_lots), Decimal(0)),
            cost_basis_covered_amount=sum((lot.amount for lot in known_lots), Decimal(0)),
            realized_pnl=self.realized_pnl,
            excluded_leg_count=self.excluded_leg_count,
        )


class FifoEngine(CostBasisEngine):
    def __init__(self) -> None:
        self._state_by_asset: dict[str, FifoState] = {}

    def _state(self, asset: str) -> FifoState:
        return self._state_by_asset.setdefault(asset, FifoState(asset=asset))

    def acquire(self, asset: str, amount: Decimal, unit_cost: Optional[Decimal]) -> None:
        self._state(asset).acquire(amount, unit_cost)

    def dispose(self, asset: str, amount: Decimal, unit_proceeds: Optional[Decimal]) -> None:
        self._state(asset).dispose(amount, unit_proceeds)

    def positions(self) -> dict[str, AssetPosition]:
        return {asset: state.to_asset_position() for asset, state in self._state_by_asset.items()}
