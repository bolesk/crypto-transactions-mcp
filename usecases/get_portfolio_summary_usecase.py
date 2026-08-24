"""Use case: riepilogo del portafoglio (posizione, cost-basis e valore di
mercato per ogni asset), a oggi o a una data passata per fini fiscali."""

from datetime import date, datetime, time, timezone
from decimal import Decimal
from typing import Optional

from domain.asset_position import AssetPosition
from domain.dto.portfolio_entry import PortfolioEntry
from domain.policies.cost_basis_engine.compute_positions import CostBasisMethod, compute_positions
from domain.transaction import CryptoTransaction
from interfaces.price_feed import PriceFeed, PriceNotFoundError
from interfaces.transaction_repository import TransactionFilters, TransactionRepository


class GetPortfolioSummaryUseCase:
    def __init__(self, repository: TransactionRepository, price_feed: PriceFeed) -> None:
        self._repository = repository
        self._price_feed = price_feed

    async def execute(
        self,
        as_of_date: Optional[date],
        vs_currency: str,
        cost_basis_method: CostBasisMethod,
    ) -> list[PortfolioEntry]:
        filters: TransactionFilters = TransactionFilters(date_to=_end_of_day(as_of_date))
        transactions: list[CryptoTransaction] = await self._repository.find_all(filters)
        positions: dict[str, AssetPosition] = compute_positions(transactions, cost_basis_method)

        entries: list[PortfolioEntry] = []
        for position in positions.values():
            if position.asset.upper() == vs_currency.upper():
                continue
            entry: PortfolioEntry = await self._price_entry(position, vs_currency, as_of_date)
            entries.append(entry)
        return entries

    async def _price_entry(
        self, position: AssetPosition, vs_currency: str, as_of_date: Optional[date]
    ) -> PortfolioEntry:
        if position.amount_held == 0:
            zero_value: Decimal = Decimal(0)
            return PortfolioEntry(
                asset=position.asset,
                amount_held=position.amount_held,
                cost_basis_total=position.cost_basis_total,
                cost_basis_covered_amount=position.cost_basis_covered_amount,
                cost_basis_per_unit=position.cost_basis_per_unit,
                realized_pnl=position.realized_pnl,
                excluded_leg_count=position.excluded_leg_count,
                market_price=None,
                market_value=zero_value,
                unrealized_pnl=zero_value - position.cost_basis_total,
                price_unavailable=False,
            )

        try:
            market_price: Decimal = await self._fetch_price(position.asset, vs_currency, as_of_date)
        except PriceNotFoundError:
            return PortfolioEntry(
                asset=position.asset,
                amount_held=position.amount_held,
                cost_basis_total=position.cost_basis_total,
                cost_basis_covered_amount=position.cost_basis_covered_amount,
                cost_basis_per_unit=position.cost_basis_per_unit,
                realized_pnl=position.realized_pnl,
                excluded_leg_count=position.excluded_leg_count,
                market_price=None,
                market_value=None,
                unrealized_pnl=None,
                price_unavailable=True,
            )

        market_value: Decimal = position.amount_held * market_price
        unrealized_pnl: Decimal = market_value - position.cost_basis_total
        return PortfolioEntry(
            asset=position.asset,
            amount_held=position.amount_held,
            cost_basis_total=position.cost_basis_total,
            cost_basis_covered_amount=position.cost_basis_covered_amount,
            cost_basis_per_unit=position.cost_basis_per_unit,
            realized_pnl=position.realized_pnl,
            excluded_leg_count=position.excluded_leg_count,
            market_price=market_price,
            market_value=market_value,
            unrealized_pnl=unrealized_pnl,
            price_unavailable=False,
        )

    async def _fetch_price(self, asset: str, vs_currency: str, as_of_date: Optional[date]) -> Decimal:
        if as_of_date is None or as_of_date >= date.today():
            return await self._price_feed.get_current_price(asset, vs_currency)
        return await self._price_feed.get_historical_price(asset, vs_currency, as_of_date)


def _end_of_day(on_date: Optional[date]) -> Optional[datetime]:
    return datetime.combine(on_date, time.max, tzinfo=timezone.utc) if on_date is not None else None
