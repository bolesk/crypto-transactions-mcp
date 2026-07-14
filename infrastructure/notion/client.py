"""Wrapper HTTP minimale per l'API Notion (query/create/update page)."""

from typing import Any

import httpx

NOTION_API_BASE_URL = "https://api.notion.com/v1"
NOTION_API_VERSION = "2022-06-28"


class NotionApiError(Exception):
    """Sollevata quando l'API Notion risponde con uno status di errore."""


class NotionClient:
    def __init__(self, token: str) -> None:
        self._headers = {
            "Authorization": f"Bearer {token}",
            "Notion-Version": NOTION_API_VERSION,
            "Content-Type": "application/json",
        }

    async def query_database(self, database_id: str, body: dict[str, Any]) -> dict[str, Any]:
        return await self._request("POST", f"/databases/{database_id}/query", body)

    async def create_page(self, body: dict[str, Any]) -> dict[str, Any]:
        return await self._request("POST", "/pages", body)

    async def update_page(self, page_id: str, body: dict[str, Any]) -> dict[str, Any]:
        return await self._request("PATCH", f"/pages/{page_id}", body)

    async def _request(self, method: str, path: str, body: dict[str, Any]) -> dict[str, Any]:
        async with httpx.AsyncClient() as client:
            response = await client.request(
                method, f"{NOTION_API_BASE_URL}{path}", headers=self._headers, json=body
            )
        if response.is_error:
            raise NotionApiError(f"Notion API {response.status_code}: {response.text}")
        return response.json()
