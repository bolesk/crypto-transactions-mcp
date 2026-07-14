"""Use case: registrare una transazione crypto, con semantica di upsert."""

from uuid import uuid4

from domain.transaction import CryptoTransaction
from interfaces.transaction_repository import TransactionRepository
from usecases.dto import TransactionUpsertInput


class LogTransactionUseCase:
    """Crea una nuova transazione o aggiorna parzialmente quella esistente
    con lo stesso id. Se l'id non è fornito ne viene generato uno nuovo."""

    def __init__(self, repository: TransactionRepository) -> None:
        self._repository = repository

    async def execute(self, data: TransactionUpsertInput) -> CryptoTransaction:
        existing = await self._repository.get_by_id(data.id) if data.id else None

        if existing is not None:
            merged = existing.model_dump()
            merged.update(data.model_dump(exclude_none=True, exclude={"id"}))
            if data.value is None and (data.amount is not None or data.price is not None):
                merged["value"] = merged["amount"] * merged["price"]
            transaction = CryptoTransaction.model_validate(merged)
        else:
            fields = data.model_dump(exclude_none=True)
            fields.setdefault("id", str(uuid4()))
            transaction = CryptoTransaction.model_validate(fields)

        await self._repository.save(transaction)
        return transaction
