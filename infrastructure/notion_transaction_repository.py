"""Adapter che persiste le CryptoTransaction su un database Notion."""

from typing import Any, Optional

from domain.policies.paginate_transactions import paginate_transactions
from domain.transaction import CryptoTransaction
from domain.transaction_page import TransactionPage
from infrastructure.notion.client import NotionClient
from infrastructure.notion.formatters import (
    EXCHANGE_PROPERTY,
    SIDE_PROPERTY,
    SYMBOL_PROPERTY,
    TIMESTAMP_PROPERTY,
    TRANSACTION_ID_PROPERTY,
    to_notion_properties,
    to_transaction,
)
from interfaces.transaction_repository import TransactionFilters, TransactionRepository


class NotionTransactionRepository(TransactionRepository):
    def __init__(self, client: NotionClient, database_id: str) -> None:
        self._client = client
        self._database_id = database_id

    async def get_by_id(self, transaction_id: str) -> Optional[CryptoTransaction]:
        page = await self._find_page_by_id(transaction_id)
        return to_transaction(page) if page else None

    async def save(self, transaction: CryptoTransaction) -> None:
        properties = to_notion_properties(transaction)
        existing_page = await self._find_page_by_id(transaction.id)
        if existing_page:
            await self._client.update_page(existing_page["id"], {"properties": properties})
        else:
            await self._client.create_page(
                {"parent": {"database_id": self._database_id}, "properties": properties}
            )

    async def find_all(
        self, filters: TransactionFilters, limit: Optional[int] = None, offset: int = 0
    ) -> TransactionPage:
        body: dict[str, Any] = {"page_size": 100}
        query_filter = self._build_filter(filters)
        if query_filter is not None:
            body["filter"] = query_filter

        pages: list[dict[str, Any]] = []
        cursor: Optional[str] = None
        while True:
            request_body = {**body, "start_cursor": cursor} if cursor else body
            result = await self._client.query_database(self._database_id, request_body)
            pages.extend(result["results"])
            if not result.get("has_more"):
                break
            cursor = result["next_cursor"]

        matches: list[CryptoTransaction] = [to_transaction(page) for page in pages]
        return paginate_transactions(matches, limit, offset)

    async def _find_page_by_id(self, transaction_id: str) -> Optional[dict[str, Any]]:
        body = {
            "filter": {"property": TRANSACTION_ID_PROPERTY, "title": {"equals": transaction_id}},
            "page_size": 1,
        }
        result = await self._client.query_database(self._database_id, body)
        results = result["results"]
        return results[0] if results else None

    @staticmethod
    def _build_filter(filters: TransactionFilters) -> Optional[dict[str, Any]]:
        conditions: list[dict[str, Any]] = []

        if filters.symbol is not None:
            conditions.append({"property": SYMBOL_PROPERTY, "select": {"equals": filters.symbol}})
        if filters.exchange is not None:
            conditions.append({"property": EXCHANGE_PROPERTY, "select": {"equals": filters.exchange}})
        if filters.side is not None:
            conditions.append({"property": SIDE_PROPERTY, "select": {"equals": filters.side}})
        if filters.date_from is not None:
            conditions.append(
                {"property": TIMESTAMP_PROPERTY, "date": {"on_or_after": filters.date_from.isoformat()}}
            )
        if filters.date_to is not None:
            conditions.append(
                {"property": TIMESTAMP_PROPERTY, "date": {"on_or_before": filters.date_to.isoformat()}}
            )

        if not conditions:
            return None
        if len(conditions) == 1:
            return conditions[0]
        return {"and": conditions}
