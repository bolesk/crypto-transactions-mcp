"""Registrazione dei tool MCP per il riepilogo del portafoglio e le quotazioni."""

from datetime import date
from typing import Any, Optional

from mcp.server.fastmcp import FastMCP

from delivery.factories import get_asset_price_usecase, get_portfolio_summary_usecase
from domain.dto.asset_price import AssetPriceResult
from domain.dto.portfolio_entry import PortfolioEntry
from domain.policies.cost_basis_engine.compute_positions import CostBasisMethod


def register_tools(mcp: FastMCP) -> None:
    @mcp.tool()
    async def get_portfolio_summary(
        as_of_date: Optional[date] = None,
        vs_currency: str = "EUR",
        cost_basis_method: CostBasisMethod = "weighted_average",
    ) -> list[dict]:
        """Riepilogo del portafoglio: per ogni asset toccato dallo storico
        (escluso `vs_currency` stesso), quanto ne possiedi
        (`amount_held`), quanto hai investito in totale (`cost_basis_total`)
        e il costo medio per unità (`cost_basis_per_unit`), il valore di
        mercato e la plus/minusvalenza non realizzata.

        Se `as_of_date` è omesso, calcola la posizione attuale con il
        prezzo corrente. Se `as_of_date` è una data passata, calcola la
        posizione e il valore *a quella data* (solo transazioni fino a
        quel giorno incluso, prezzo storico di chiusura) — utile per
        rendicontazione fiscale (es. "quanto BTC possedevo al 31/12/2025 e
        quanto valeva").

        `cost_basis_method`: "weighted_average" (media ponderata) o "fifo"
        (consuma i lotti più vecchi per primi). Possono dare plusvalenze
        realizzate diverse sullo stesso storico — verifica con un
        commercialista quale sia rilevante per la tua dichiarazione.

        Le transazioni TRANSFER non influiscono (spostano custodia, non
        sono cessioni). Se alcune transazioni non avevano `fiat_value`,
        `excluded_leg_count` segnala quante sono state esplicitamente
        escluse dal calcolo del costo (mai stimato a caso). Se non è
        stato possibile recuperare una quotazione per un asset,
        `price_unavailable` è true e `market_price`/`market_value`/
        `unrealized_pnl` sono null, senza inventare un valore.
        """
        entries: list[PortfolioEntry] = await get_portfolio_summary_usecase().execute(
            as_of_date=as_of_date, vs_currency=vs_currency, cost_basis_method=cost_basis_method
        )
        return [_serialize_portfolio_entry(entry) for entry in entries]

    @mcp.tool()
    async def get_asset_price(
        asset: str, vs_currency: str = "EUR", as_of_date: Optional[date] = None
    ) -> dict:
        """Quotazione di un singolo asset, corrente (se `as_of_date` è
        omesso) o storica a una data passata. Più leggero di
        get_portfolio_summary quando serve solo controllare un prezzo.
        """
        result: AssetPriceResult = await get_asset_price_usecase().execute(
            asset=asset, vs_currency=vs_currency, as_of_date=as_of_date
        )
        return _serialize_asset_price(result)


def _serialize_portfolio_entry(entry: PortfolioEntry) -> dict[str, Any]:
    return {
        "asset": entry.asset,
        "amount_held": str(entry.amount_held),
        "cost_basis_total": str(entry.cost_basis_total),
        "cost_basis_covered_amount": str(entry.cost_basis_covered_amount),
        "cost_basis_per_unit": (
            str(entry.cost_basis_per_unit) if entry.cost_basis_per_unit is not None else None
        ),
        "realized_pnl": str(entry.realized_pnl),
        "excluded_leg_count": entry.excluded_leg_count,
        "market_price": str(entry.market_price) if entry.market_price is not None else None,
        "market_value": str(entry.market_value) if entry.market_value is not None else None,
        "unrealized_pnl": str(entry.unrealized_pnl) if entry.unrealized_pnl is not None else None,
        "price_unavailable": entry.price_unavailable,
    }


def _serialize_asset_price(result: AssetPriceResult) -> dict[str, Any]:
    return {
        "asset": result.asset,
        "vs_currency": result.vs_currency,
        "price": str(result.price),
        "as_of_date": result.as_of_date.isoformat() if result.as_of_date is not None else None,
    }
