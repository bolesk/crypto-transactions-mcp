"""Fake in-memory di NotionClient, capisce solo i filtri emessi dal repository."""

from typing import Any


class FakeNotionClient:
    def __init__(self, page_size: int = 100) -> None:
        self._pages: dict[str, dict[str, Any]] = {}
        self._next_id = 1
        self._page_size = page_size

    async def query_database(self, database_id: str, body: dict[str, Any]) -> dict[str, Any]:
        condition = body.get("filter")
        matches = [
            page for page in self._pages.values() if condition is None or self._matches(page, condition)
        ]

        cursor = body.get("start_cursor")
        start = int(cursor) if cursor else 0
        end = start + self._page_size
        page_slice = matches[start:end]
        has_more = end < len(matches)

        return {
            "results": page_slice,
            "has_more": has_more,
            "next_cursor": str(end) if has_more else None,
        }

    async def create_page(self, body: dict[str, Any]) -> dict[str, Any]:
        page_id = f"page-{self._next_id}"
        self._next_id += 1
        page = {"id": page_id, "properties": self._normalize(body["properties"])}
        self._pages[page_id] = page
        return page

    async def update_page(self, page_id: str, body: dict[str, Any]) -> dict[str, Any]:
        self._pages[page_id]["properties"] = self._normalize(body["properties"])
        return self._pages[page_id]

    @staticmethod
    def _normalize(properties: dict[str, Any]) -> dict[str, Any]:
        """Aggiunge 'plain_text' ai segmenti title/rich_text, come farebbe
        realmente l'API Notion nella risposta (a differenza del payload di
        scrittura, che contiene solo 'text.content')."""
        normalized = {}
        for name, value in properties.items():
            if "title" in value:
                segments = [
                    {**segment, "plain_text": segment["text"]["content"]} for segment in value["title"]
                ]
                normalized[name] = {"title": segments}
            elif "rich_text" in value:
                segments = [
                    {**segment, "plain_text": segment["text"]["content"]} for segment in value["rich_text"]
                ]
                normalized[name] = {"rich_text": segments}
            else:
                normalized[name] = value
        return normalized

    def _matches(self, page: dict[str, Any], condition: dict[str, Any]) -> bool:
        if "and" in condition:
            return all(self._matches(page, c) for c in condition["and"])

        properties = page["properties"]
        name = condition["property"]

        if "select" in condition:
            value = properties[name]["select"]
            return value is not None and value["name"] == condition["select"]["equals"]

        if "title" in condition:
            segments = properties[name]["title"]
            current = segments[0]["text"]["content"] if segments else None
            return current == condition["title"]["equals"]

        if "date" in condition:
            current = properties[name]["date"]["start"]
            date_condition = condition["date"]
            if "on_or_after" in date_condition:
                return current >= date_condition["on_or_after"]
            if "on_or_before" in date_condition:
                return current <= date_condition["on_or_before"]

        return True
