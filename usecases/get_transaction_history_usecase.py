"""Use case: recuperare lo storico delle transazioni con filtri opzionali."""

from domain.transaction import CryptoTransaction
from interfaces.transaction_repository import TransactionFilters, TransactionRepository


class GetTransactionHistoryUseCase:
    """Restituisce le transazioni salvate che soddisfano i filtri forniti."""

    def __init__(self, repository: TransactionRepository) -> None:
        self._repository = repository

    async def execute(self, filters: TransactionFilters) -> list[CryptoTransaction]:
        return await self._repository.find_all(filters)
