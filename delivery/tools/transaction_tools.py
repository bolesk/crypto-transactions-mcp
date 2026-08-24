"""Registrazione dei tool MCP per la gestione delle transazioni crypto."""

from datetime import datetime
from decimal import Decimal
from typing import Literal, Optional

from mcp.server.fastmcp import FastMCP

from delivery.factories import (
    get_log_transaction_usecase,
    get_log_transfer_usecase,
    get_transaction_history_usecase,
)
from domain.transaction_page import TransactionPage
from interfaces.transaction_repository import TransactionFilters
from usecases.dto import TransactionUpsertInput, TransferUpsertInput


def register_tools(mcp: FastMCP) -> None:
    @mcp.tool()
    async def log_transaction(
        id: Optional[str] = None,
        tx_hash: Optional[str] = None,
        exchange: Optional[str] = None,
        symbol: Optional[str] = None,
        side: Optional[Literal["BUY", "SELL"]] = None,
        timestamp: Optional[datetime] = None,
        amount: Optional[Decimal] = None,
        price: Optional[Decimal] = None,
        value: Optional[Decimal] = None,
        fee_amount: Optional[Decimal] = None,
        fee_asset: Optional[str] = None,
        fiat_value: Optional[Decimal] = None,
        fiat_currency: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> dict:
        """Registra un trade (BUY/SELL, incluso uno swap tra due crypto),
        upsert per id.

        Trade normale (es. BTC/USDT): symbol è la coppia BASE/QUOTE,
        side=BUY se acquisti il base, side=SELL se lo cedi; price è il
        prezzo unitario del base in quote.

        Swap crypto/crypto (es. scambio ETH -> BTC su un DEX o un exchange):
        si usa questo stesso tool, non ce n'è uno dedicato. Metti come base
        l'asset ceduto e come quote quello ricevuto, es. symbol="ETH/BTC",
        side="SELL", amount=1 (ETH ceduti), price=0.05 (BTC ricevuti per
        ETH). Attenzione: in questo caso price ti dice solo il cambio tra
        le due crypto, non il loro controvalore in una valuta fiat — senza
        quel dato non potrai più calcolare a posteriori né il P&L realizzato
        sull'asset ceduto né il cost-basis fiat del nuovo asset ricevuto.
        Per questo, quando disponibile, valorizza sempre fiat_value (il
        controvalore totale dello scambio, es. in EUR al momento
        dell'esecuzione) e fiat_currency: è fortemente consigliato per gli
        swap crypto/crypto, utile anche per i trade con quote fiat/stablecoin.

        Se `id` è omesso viene generata una nuova transazione con un id
        generato automaticamente. Se `id` corrisponde a una transazione già
        salvata, solo i campi passati vengono aggiornati (merge parziale);
        `value` viene ricalcolato come amount * price se non fornito
        esplicitamente e uno tra amount/price cambia. Per una nuova
        transazione sono richiesti tutti i campi obbligatori dello schema
        (exchange, symbol, side, timestamp, amount, price, fee_amount,
        fee_asset). `tx_hash` è opzionale, usalo per l'hash on-chain quando
        disponibile (tipico per gli swap su DEX).

        Per spostare lo stesso asset tra due exchange/wallet, senza
        scambiarlo con un altro asset, usa invece il tool log_transfer.
        """
        input_data = TransactionUpsertInput(
            id=id,
            tx_hash=tx_hash,
            exchange=exchange,
            symbol=symbol,
            side=side,
            timestamp=timestamp,
            amount=amount,
            price=price,
            value=value,
            fee_amount=fee_amount,
            fee_asset=fee_asset,
            fiat_value=fiat_value,
            fiat_currency=fiat_currency,
            notes=notes,
        )
        transaction = await get_log_transaction_usecase().execute(input_data)
        return transaction.model_dump(mode="json")

    @mcp.tool()
    async def log_transfer(
        id: Optional[str] = None,
        tx_hash: Optional[str] = None,
        exchange: Optional[str] = None,
        to_exchange: Optional[str] = None,
        symbol: Optional[str] = None,
        timestamp: Optional[datetime] = None,
        amount: Optional[Decimal] = None,
        fee_amount: Optional[Decimal] = None,
        fee_asset: Optional[str] = None,
        fiat_value: Optional[Decimal] = None,
        fiat_currency: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> dict:
        """Registra il movimento dello stesso asset tra due custodie
        (exchange o wallet), upsert per id. Non è un trade: non c'è side
        né un prezzo di scambio, quindi non usare questo tool per uno swap
        tra due asset diversi (per quello usa log_transaction).

        `exchange` è l'origine, `to_exchange` la destinazione. `symbol` è
        il solo asset spostato (es. "BTC"), non una coppia. `fee_amount`/
        `fee_asset` rappresentano la fee di rete del trasferimento, non una
        commissione di trading. `tx_hash` è fortemente consigliato quando
        disponibile (tipico per i prelievi/depositi on-chain). `fiat_value`/
        `fiat_currency` sono opzionali, per tracciare il controvalore fiat
        dell'importo spostato al momento del trasferimento.

        Se `id` è omesso viene generato automaticamente. Se `id`
        corrisponde a un transfer già salvato, solo i campi passati vengono
        aggiornati (merge parziale). Per un nuovo transfer sono richiesti
        exchange, to_exchange, symbol, timestamp, amount, fee_amount,
        fee_asset.
        """
        input_data = TransferUpsertInput(
            id=id,
            tx_hash=tx_hash,
            exchange=exchange,
            to_exchange=to_exchange,
            symbol=symbol,
            timestamp=timestamp,
            amount=amount,
            fee_amount=fee_amount,
            fee_asset=fee_asset,
            fiat_value=fiat_value,
            fiat_currency=fiat_currency,
            notes=notes,
        )
        transaction = await get_log_transfer_usecase().execute(input_data)
        return transaction.model_dump(mode="json")

    @mcp.tool()
    async def get_transaction_history(
        symbol: Optional[str] = None,
        exchange: Optional[str] = None,
        side: Optional[Literal["BUY", "SELL", "TRANSFER"]] = None,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> dict:
        """Restituisce una pagina dello storico delle transazioni salvate
        (trade e transfer), filtrato opzionalmente per symbol, exchange,
        side (usa "TRANSFER" per i soli transfer) e/o intervallo di date
        (date_from/date_to, inclusivi, in UTC). Ordinato per data
        decrescente (le più recenti prima).

        `limit` (default 50) e `offset` paginano il risultato: se
        `has_more` nella risposta è true, richiama di nuovo il tool con
        `offset` aumentato di `limit` per la pagina successiva.
        """
        filters = TransactionFilters(
            symbol=symbol,
            exchange=exchange,
            side=side,
            date_from=date_from,
            date_to=date_to,
        )
        page: TransactionPage = await get_transaction_history_usecase().execute(
            filters, limit=limit, offset=offset
        )
        return {
            "transactions": [t.model_dump(mode="json") for t in page.items],
            "has_more": page.has_more,
        }
