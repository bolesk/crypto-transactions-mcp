from decimal import Decimal

from domain.asset_position import AssetPosition


def _position(**overrides) -> AssetPosition:
    defaults = dict(
        asset="BTC",
        amount_held=Decimal("1"),
        cost_basis_total=Decimal("50000"),
        cost_basis_covered_amount=Decimal("1"),
        realized_pnl=Decimal("0"),
        excluded_leg_count=0,
    )
    defaults.update(overrides)
    return AssetPosition(**defaults)


def test_cost_basis_per_unit_divides_total_by_covered_amount() -> None:
    position = _position(cost_basis_total=Decimal("90000"), cost_basis_covered_amount=Decimal("2"))

    assert position.cost_basis_per_unit == Decimal("45000")


def test_cost_basis_per_unit_is_none_when_nothing_covered() -> None:
    position = _position(cost_basis_total=Decimal("0"), cost_basis_covered_amount=Decimal("0"))

    assert position.cost_basis_per_unit is None
