"""Contratto comune ai due algoritmi di cost-basis (weighted-average, FIFO)."""

from abc import ABC, abstractmethod
from decimal import Decimal
from typing import Optional

from domain.asset_position import AssetPosition


class CostBasisEngine(ABC):
    """Smista ogni chiamata allo stato del singolo asset coinvolto, che
    incapsula la propria logica di acquisizione/cessione."""

    @abstractmethod
    def acquire(self, asset: str, amount: Decimal, unit_cost: Optional[Decimal]) -> None:
        """Registra che `amount` di `asset` è stato acquisito, al costo
        unitario `unit_cost` (None se sconosciuto)."""
        ...

    @abstractmethod
    def dispose(self, asset: str, amount: Decimal, unit_proceeds: Optional[Decimal]) -> None:
        """Registra che `amount` di `asset` è stato ceduto, al ricavo
        unitario `unit_proceeds` (None se sconosciuto)."""
        ...

    @abstractmethod
    def positions(self) -> dict[str, AssetPosition]:
        """Posizione finale per ogni asset toccato, con il suo cost-basis."""
        ...
