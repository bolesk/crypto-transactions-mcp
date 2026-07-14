"""Use case: registrare un transfer crypto tra due custodie, upsert per id."""

from uuid import uuid4

from domain.transaction import CryptoTransaction
from interfaces.transaction_repository import TransactionRepository
from usecases.dto import TransferUpsertInput


class LogTransferUseCase:
    """Crea un nuovo transfer (side sempre TRANSFER) o aggiorna parzialmente
    quello esistente con lo stesso id. Se l'id non è fornito ne viene
    generato uno nuovo."""

    def __init__(self, repository: TransactionRepository) -> None:
        self._repository = repository

    async def execute(self, data: TransferUpsertInput) -> CryptoTransaction:
        existing = await self._repository.get_by_id(data.id) if data.id else None

        if existing is not None:
            merged = existing.model_dump()
            merged.update(data.model_dump(exclude_none=True, exclude={"id"}))
            transaction = CryptoTransaction.model_validate(merged)
        else:
            fields = data.model_dump(exclude_none=True)
            fields.setdefault("id", str(uuid4()))
            fields["side"] = "TRANSFER"
            transaction = CryptoTransaction.model_validate(fields)

        await self._repository.save(transaction)
        return transaction
