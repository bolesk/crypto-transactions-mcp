"""Una pagina di transazioni, ordinate per timestamp decrescente."""

from dataclasses import dataclass

from domain.transaction import CryptoTransaction


@dataclass(frozen=True)
class TransactionPage:
    items: list[CryptoTransaction]
    has_more: bool
