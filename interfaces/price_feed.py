"""Port astratto per il recupero di quotazioni di mercato degli asset."""

from abc import ABC, abstractmethod
from datetime import date
from decimal import Decimal


class PriceNotFoundError(Exception):
    """Sollevata quando non è disponibile una quotazione per l'asset richiesto."""


class PriceFeed(ABC):
    """Responsabilità: recuperare il prezzo di un asset crypto rispetto a
    una valuta fiat, corrente o storico a una data specifica.

    Astrae la fonte dei dati di mercato, permettendo diverse implementazioni
    (Yahoo Finance, CoinGecko, ...).
    """

    @abstractmethod
    async def get_current_price(self, asset: str, vs_currency: str) -> Decimal:
        """Prezzo corrente di un'unità di asset in vs_currency."""
        ...

    @abstractmethod
    async def get_historical_price(self, asset: str, vs_currency: str, on_date: date) -> Decimal:
        """Prezzo di chiusura di un'unità di asset in vs_currency alla data indicata."""
        ...
