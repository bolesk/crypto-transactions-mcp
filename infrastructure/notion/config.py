"""Configurazione dell'integrazione Notion, letta da variabili d'ambiente."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class NotionSettings(BaseSettings):
    """NOTION_TOKEN e NOTION_DATABASE_ID sono richieste solo quando il
    backend di persistenza selezionato è Notion."""

    model_config = SettingsConfigDict(env_prefix="NOTION_")

    token: str
    database_id: str
