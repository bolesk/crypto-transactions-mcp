from datetime import datetime, timezone
from decimal import Decimal

from domain.transaction import CryptoTransaction
from infrastructure.notion.formatters import to_notion_properties, to_transaction
from tests.unit.fake_notion_client import FakeNotionClient


def _make_transaction(**overrides) -> CryptoTransaction:
    defaults = dict(
        id="order-42",
        tx_hash="0xabc123",
        exchange="Binance",
        symbol="BTC/USDT",
        side="BUY",
        timestamp=datetime(2026, 7, 1, 12, 30, tzinfo=timezone.utc),
        amount=Decimal("0.5"),
        price=Decimal("60000.12"),
        value=Decimal("30000.06"),
        fee_amount=Decimal("0.0005"),
        fee_asset="BNB",
        fiat_value=Decimal("30000.06"),
        fiat_currency="EUR",
        notes="ordine di test",
    )
    defaults.update(overrides)
    return CryptoTransaction.model_validate(defaults)


def test_to_notion_properties_maps_all_fields() -> None:
    transaction = _make_transaction()

    properties = to_notion_properties(transaction)

    assert properties["Transaction ID"]["title"][0]["text"]["content"] == "order-42"
    assert properties["Tx Hash"]["rich_text"][0]["text"]["content"] == "0xabc123"
    assert properties["Exchange"]["select"]["name"] == "Binance"
    assert properties["Symbol"]["select"]["name"] == "BTC/USDT"
    assert properties["Side"]["select"]["name"] == "BUY"
    assert properties["Amount"]["number"] == 0.5
    assert properties["Fee Asset"]["select"]["name"] == "BNB"
    assert properties["Fiat Value"]["number"] == 30000.06
    assert properties["Fiat Currency"]["select"]["name"] == "EUR"
    assert properties["Notes"]["rich_text"][0]["text"]["content"] == "ordine di test"


def test_to_notion_properties_transfer_has_null_price_value_and_to_exchange() -> None:
    transaction = _make_transaction(
        side="TRANSFER",
        symbol="BTC",
        to_exchange="Coinbase",
        price=None,
        value=None,
    )

    properties = to_notion_properties(transaction)

    assert properties["Price"]["number"] is None
    assert properties["Value"]["number"] is None
    assert properties["To Exchange"]["select"]["name"] == "Coinbase"


def test_to_notion_properties_empty_notes_produces_empty_rich_text() -> None:
    transaction = _make_transaction(notes=None)

    properties = to_notion_properties(transaction)

    assert properties["Notes"]["rich_text"] == []


def test_to_notion_properties_missing_tx_hash_produces_empty_rich_text() -> None:
    transaction = _make_transaction(tx_hash=None)

    properties = to_notion_properties(transaction)

    assert properties["Tx Hash"]["rich_text"] == []


async def test_round_trip_through_notion_page_preserves_transaction() -> None:
    transaction = _make_transaction()
    client = FakeNotionClient()
    page = await client.create_page(
        {"parent": {"database_id": "fake-db"}, "properties": to_notion_properties(transaction)}
    )

    result = to_transaction(page)

    assert result.id == transaction.id
    assert result.tx_hash == transaction.tx_hash
    assert result.exchange == transaction.exchange
    assert result.symbol == transaction.symbol
    assert result.side == transaction.side
    assert result.timestamp == transaction.timestamp
    assert result.amount == transaction.amount
    assert result.price == transaction.price
    assert result.value == transaction.value
    assert result.fee_amount == transaction.fee_amount
    assert result.fee_asset == transaction.fee_asset
    assert result.fiat_value == transaction.fiat_value
    assert result.fiat_currency == transaction.fiat_currency
    assert result.notes == transaction.notes


async def test_round_trip_transfer_preserves_to_exchange_and_null_price() -> None:
    transaction = _make_transaction(
        side="TRANSFER", symbol="BTC", to_exchange="Coinbase", price=None, value=None
    )
    client = FakeNotionClient()
    page = await client.create_page(
        {"parent": {"database_id": "fake-db"}, "properties": to_notion_properties(transaction)}
    )

    result = to_transaction(page)

    assert result.side == "TRANSFER"
    assert result.to_exchange == "Coinbase"
    assert result.price is None
    assert result.value is None


async def test_round_trip_with_missing_notes() -> None:
    transaction = _make_transaction(notes=None)
    client = FakeNotionClient()
    page = await client.create_page(
        {"parent": {"database_id": "fake-db"}, "properties": to_notion_properties(transaction)}
    )

    result = to_transaction(page)

    assert result.notes is None
