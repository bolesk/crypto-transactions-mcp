"""Port astratto per la persistenza delle transazioni crypto."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import Literal, Optional

from domain.transaction import CryptoTransaction
from domain.transaction_page import TransactionPage


@dataclass(frozen=True)
class TransactionFilters:
    """Filtri opzionali applicabili a una ricerca di transazioni."""

    symbol: Optional[str] = None
    exchange: Optional[str] = None
    side: Optional[Literal["BUY", "SELL", "TRANSFER"]] = None
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None


class TransactionRepository(ABC):
    """Responsabilità: persistere e recuperare CryptoTransaction.

    Astrae il meccanismo di storage, permettendo diverse implementazioni
    (JSON locale, Notion, database, ...).
    """

    @abstractmethod
    async def get_by_id(self, transaction_id: str) -> Optional[CryptoTransaction]:
        """Recupera una transazione per id, o None se non esiste."""
        ...

    @abstractmethod
    async def save(self, transaction: CryptoTransaction) -> None:
        """Crea o sostituisce (upsert) la transazione con lo stesso id."""
        ...

    @abstractmethod
    async def find_all(
        self, filters: TransactionFilters, limit: Optional[int] = None, offset: int = 0
    ) -> TransactionPage:
        """Restituisce una pagina di transazioni che soddisfano i filtri,
        ordinate per timestamp decrescente (più recenti prima). limit=None
        (default) restituisce tutte le transazioni corrispondenti, usato
        dai calcoli che richiedono lo storico completo (es. il portfolio
        summary)."""
        ...
