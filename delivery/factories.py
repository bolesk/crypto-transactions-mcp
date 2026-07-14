"""Wiring delle dipendenze: repository e use case.

Il backend di persistenza è selezionato tramite la variabile d'ambiente
TRANSACTION_REPOSITORY_BACKEND ("json", default, oppure "notion")."""

import os
from functools import lru_cache

from infrastructure.json_transaction_repository import JsonTransactionRepository
from infrastructure.notion.client import NotionClient
from infrastructure.notion.config import NotionSettings
from infrastructure.notion_transaction_repository import NotionTransactionRepository
from interfaces.transaction_repository import TransactionRepository
from usecases.get_transaction_history_usecase import GetTransactionHistoryUseCase
from usecases.log_transaction_usecase import LogTransactionUseCase
from usecases.log_transfer_usecase import LogTransferUseCase


@lru_cache
def get_transaction_repository() -> TransactionRepository:
    backend = os.getenv("TRANSACTION_REPOSITORY_BACKEND", "json").lower()
    if backend == "notion":
        settings = NotionSettings()
        return NotionTransactionRepository(NotionClient(settings.token), settings.database_id)
    return JsonTransactionRepository()


def get_log_transaction_usecase() -> LogTransactionUseCase:
    return LogTransactionUseCase(get_transaction_repository())


def get_log_transfer_usecase() -> LogTransferUseCase:
    return LogTransferUseCase(get_transaction_repository())


def get_transaction_history_usecase() -> GetTransactionHistoryUseCase:
    return GetTransactionHistoryUseCase(get_transaction_repository())
