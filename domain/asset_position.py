"""Risultato del motore di cost-basis per un singolo asset."""

from dataclasses import dataclass
from decimal import Decimal
from typing import Optional


@dataclass(frozen=True)
class AssetPosition:
    """Posizione netta di un asset e il suo cost-basis, calcolati dallo
    storico delle transazioni fino a una certa data (i TRANSFER non
    influiscono, sono spostamenti di custodia, non cessioni).

    cost_basis_covered_amount può essere minore di amount_held se alcune
    transazioni non avevano fiat_value: in quel caso il costo di quella
    quota è sconosciuto e non viene stimato, non azzerato o inventato.
    """

    asset: str
    amount_held: Decimal
    cost_basis_total: Decimal
    cost_basis_covered_amount: Decimal
    realized_pnl: Decimal
    excluded_leg_count: int

    @property
    def cost_basis_per_unit(self) -> Optional[Decimal]:
        """Costo medio per unità, solo sulla quota con costo noto. None se
        non c'è nessuna quota con costo noto (cost_basis_covered_amount è 0)."""
        if self.cost_basis_covered_amount == 0:
            return None
        return self.cost_basis_total / self.cost_basis_covered_amount
