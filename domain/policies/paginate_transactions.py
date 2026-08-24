"""Policy di dominio: ordina le transazioni per timestamp decrescente
(più recenti prima) e ne applica la paginazione."""

from typing import Optional

from domain.transaction import CryptoTransaction
from domain.transaction_page import TransactionPage


def paginate_transactions(
    transactions: list[CryptoTransaction], limit: Optional[int], offset: int
) -> TransactionPage:
    sorted_transactions: list[CryptoTransaction] = sorted(
        transactions, key=lambda t: t.timestamp, reverse=True
    )

    if limit is None:
        page: list[CryptoTransaction] = sorted_transactions[offset:]
        has_more: bool = False
    else:
        page = sorted_transactions[offset : offset + limit]
        has_more = offset + limit < len(sorted_transactions)

    return TransactionPage(items=page, has_more=has_more)
