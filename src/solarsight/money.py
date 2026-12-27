"""Costs and savings of one system."""

from dataclasses import dataclass

from solarsight.models import MoneyAssumptions


@dataclass(frozen=True)
class Money:
    cost: float
    first_year_savings: float
    payback_years: float | None  # None: it never pays back within its life
    lifetime_net: float
    co2_tonnes_per_year: float


def money(capacity_kw: float, annual_kwh: float, assumptions: MoneyAssumptions) -> Money:
    """Add up the years. Panels get weaker each year, upkeep is a share of the cost."""
    cost = capacity_kw * assumptions.cost_per_kw
    upkeep = cost * assumptions.maintenance_fraction
    balance, payback = -cost, None
    for year in range(assumptions.lifetime_years):
        energy = annual_kwh * (1 - assumptions.degradation_per_year) ** year
        gain = energy * assumptions.tariff_per_kwh - upkeep
        if payback is None and gain > 0 and balance + gain >= 0:
            payback = year + max(-balance, 0) / gain
        balance += gain
    return Money(
        cost=cost,
        first_year_savings=annual_kwh * assumptions.tariff_per_kwh - upkeep,
        payback_years=payback,
        lifetime_net=balance,
        co2_tonnes_per_year=annual_kwh * assumptions.co2_kg_per_kwh / 1000,
    )
