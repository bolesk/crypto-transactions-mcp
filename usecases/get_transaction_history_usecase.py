"""Use case: recuperare lo storico delle transazioni, filtrato e paginato."""

from typing import Optional

from domain.transaction_page import TransactionPage
from interfaces.transaction_repository import TransactionFilters, TransactionRepository


class GetTransactionHistoryUseCase:
    """Restituisce una pagina di transazioni che soddisfano i filtri forniti."""

    def __init__(self, repository: TransactionRepository) -> None:
        self._repository = repository

    async def execute(
        self, filters: TransactionFilters, limit: Optional[int] = None, offset: int = 0
    ) -> TransactionPage:
        return await self._repository.find_all(filters, limit=limit, offset=offset)
