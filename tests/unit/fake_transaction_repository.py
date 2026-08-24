"""Fake in-memory di TransactionRepository per i test degli use case."""

from typing import Optional

from domain.policies.paginate_transactions import paginate_transactions
from domain.transaction import CryptoTransaction
from domain.transaction_page import TransactionPage
from interfaces.transaction_repository import TransactionFilters, TransactionRepository


class FakeTransactionRepository(TransactionRepository):
    def __init__(self) -> None:
        self.transactions: dict[str, CryptoTransaction] = {}

    async def get_by_id(self, transaction_id: str) -> Optional[CryptoTransaction]:
        return self.transactions.get(transaction_id)

    async def save(self, transaction: CryptoTransaction) -> None:
        self.transactions[transaction.id] = transaction

    async def find_all(
        self, filters: TransactionFilters, limit: Optional[int] = None, offset: int = 0
    ) -> TransactionPage:
        results = list(self.transactions.values())
        if filters.symbol is not None:
            results = [t for t in results if t.symbol == filters.symbol]
        if filters.exchange is not None:
            results = [t for t in results if t.exchange == filters.exchange]
        if filters.side is not None:
            results = [t for t in results if t.side == filters.side]
        if filters.date_from is not None:
            results = [t for t in results if t.timestamp >= filters.date_from]
        if filters.date_to is not None:
            results = [t for t in results if t.timestamp <= filters.date_to]
        return paginate_transactions(results, limit, offset)
