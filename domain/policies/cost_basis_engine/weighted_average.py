"""Implementazione weighted-average del CostBasisEngine."""

from dataclasses import dataclass
from decimal import Decimal
from typing import Optional

from domain.asset_position import AssetPosition
from domain.policies.cost_basis_engine.base import CostBasisEngine


@dataclass
class WeightedAverageState:
    """Posizione di un singolo asset col metodo weighted-average: sa da
    sola come acquisire, cedere, ed esporsi come AssetPosition."""

    asset: str
    amount: Decimal = Decimal(0)
    known_cost: Decimal = Decimal(0)
    known_amount: Decimal = Decimal(0)
    realized_pnl: Decimal = Decimal(0)
    excluded_leg_count: int = 0

    @property
    def average_cost(self) -> Optional[Decimal]:
        return self.known_cost / self.known_amount if self.known_amount > 0 else None

    def acquire(self, amount: Decimal, unit_cost: Optional[Decimal]) -> None:
        if unit_cost is not None:
            self.known_cost += amount * unit_cost
            self.known_amount += amount
        else:
            self.excluded_leg_count += 1
        self.amount += amount

    def dispose(self, amount: Decimal, unit_proceeds: Optional[Decimal]) -> None:
        average_cost: Optional[Decimal] = self.average_cost
        known_fraction: Decimal = self.known_amount / self.amount if self.amount > 0 else Decimal(0)
        known_amount_disposed: Decimal = amount * known_fraction

        if average_cost is not None:
            self.known_cost -= known_amount_disposed * average_cost
            self.known_amount -= known_amount_disposed
            if unit_proceeds is not None:
                self.realized_pnl += known_amount_disposed * (unit_proceeds - average_cost)
            else:
                self.excluded_leg_count += 1
        else:
            self.excluded_leg_count += 1

        self.amount -= amount

    def to_asset_position(self) -> AssetPosition:
        return AssetPosition(
            asset=self.asset,
            amount_held=self.amount,
            cost_basis_total=self.known_cost,
            cost_basis_covered_amount=self.known_amount,
            realized_pnl=self.realized_pnl,
            excluded_leg_count=self.excluded_leg_count,
        )


class WeightedAverageEngine(CostBasisEngine):
    def __init__(self) -> None:
        self._state_by_asset: dict[str, WeightedAverageState] = {}

    def _state(self, asset: str) -> WeightedAverageState:
        return self._state_by_asset.setdefault(asset, WeightedAverageState(asset=asset))

    def acquire(self, asset: str, amount: Decimal, unit_cost: Optional[Decimal]) -> None:
        self._state(asset).acquire(amount, unit_cost)

    def dispose(self, asset: str, amount: Decimal, unit_proceeds: Optional[Decimal]) -> None:
        self._state(asset).dispose(amount, unit_proceeds)

    def positions(self) -> dict[str, AssetPosition]:
        return {asset: state.to_asset_position() for asset, state in self._state_by_asset.items()}
