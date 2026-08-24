"""Adapter che persiste le CryptoTransaction su un file JSON locale."""

import asyncio
import json
from pathlib import Path
from typing import Optional

from domain.policies.paginate_transactions import paginate_transactions
from domain.transaction import CryptoTransaction
from domain.transaction_page import TransactionPage
from interfaces.transaction_repository import TransactionFilters, TransactionRepository

DEFAULT_STORAGE_PATH = Path(__file__).resolve().parent.parent / "data" / "crypto_transactions.json"


class JsonTransactionRepository(TransactionRepository):
    """Implementazione del port TransactionRepository su file JSON.

    Ogni scrittura rilegge, modifica e riscrive l'intero file sotto un
    asyncio.Lock, per evitare corruzioni in caso di chiamate concorrenti
    all'interno dello stesso processo.
    """

    def __init__(self, storage_path: Path = DEFAULT_STORAGE_PATH) -> None:
        self._storage_path = storage_path
        self._lock = asyncio.Lock()

    async def get_by_id(self, transaction_id: str) -> Optional[CryptoTransaction]:
        async with self._lock:
            transactions = self._read_all()
        return next((t for t in transactions if t.id == transaction_id), None)

    async def save(self, transaction: CryptoTransaction) -> None:
        async with self._lock:
            transactions = self._read_all()
            transactions = [t for t in transactions if t.id != transaction.id]
            transactions.append(transaction)
            self._write_all(transactions)

    async def find_all(
        self, filters: TransactionFilters, limit: Optional[int] = None, offset: int = 0
    ) -> TransactionPage:
        async with self._lock:
            transactions = self._read_all()
        matches: list[CryptoTransaction] = [t for t in transactions if self._matches(t, filters)]
        return paginate_transactions(matches, limit, offset)

    @staticmethod
    def _matches(transaction: CryptoTransaction, filters: TransactionFilters) -> bool:
        if filters.symbol is not None and transaction.symbol != filters.symbol:
            return False
        if filters.exchange is not None and transaction.exchange != filters.exchange:
            return False
        if filters.side is not None and transaction.side != filters.side:
            return False
        if filters.date_from is not None and transaction.timestamp < filters.date_from:
            return False
        if filters.date_to is not None and transaction.timestamp > filters.date_to:
            return False
        return True

    def _read_all(self) -> list[CryptoTransaction]:
        if not self._storage_path.exists():
            return []
        raw = json.loads(self._storage_path.read_text())
        return [CryptoTransaction.model_validate(item) for item in raw]

    def _write_all(self, transactions: list[CryptoTransaction]) -> None:
        self._storage_path.parent.mkdir(parents=True, exist_ok=True)
        payload = [t.model_dump(mode="json") for t in transactions]
        self._storage_path.write_text(json.dumps(payload, indent=2))
