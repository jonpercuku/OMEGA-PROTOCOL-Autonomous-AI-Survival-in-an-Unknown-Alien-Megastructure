"""0/1 Knapsack cargo optimization for autonomous resource recovery."""

from __future__ import annotations
from dataclasses import dataclass
from typing import List, Sequence, TYPE_CHECKING

if TYPE_CHECKING:
    from agents.unit import AutonomousUnit


@dataclass(frozen=True)
class CargoItem:
    name: str
    weight: int
    value: int


@dataclass
class CargoPlan:
    selected: List[CargoItem]
    total_weight: int
    total_value: int


def optimize_cargo(items: Sequence[CargoItem], capacity: int) -> CargoPlan:
    """Solves 0/1 Knapsack via dynamic programming and recovers chosen items."""
    if capacity < 0:
        raise ValueError("Cargo capacity cannot be negative.")

    for item in items:
        if item.weight <= 0 or item.value < 0:
            raise ValueError(f"Invalid cargo item parameters: {item}")

    n = len(items)
    dp = [[0] * (capacity + 1) for _ in range(n + 1)]

    for i in range(1, n + 1):
        w = items[i - 1].weight
        v = items[i - 1].value
        for cap in range(capacity + 1):
            dp[i][cap] = dp[i - 1][cap]
            if w <= cap:
                dp[i][cap] = max(dp[i][cap], v + dp[i - 1][cap - w])

    chosen: List[CargoItem] = []
    rem = capacity
    for i in range(n, 0, -1):
        if dp[i][rem] != dp[i - 1][rem]:
            item = items[i - 1]
            chosen.append(item)
            rem -= item.weight

    chosen.reverse()
    return CargoPlan(
        selected=chosen,
        total_weight=sum(x.weight for x in chosen),
        total_value=sum(x.value for x in chosen),
    )


def load_unit_cargo(unit: AutonomousUnit, available: Sequence[CargoItem]) -> CargoPlan:
    """Selects optimal cargo within the unit's remaining capacity and loads it."""
    used = sum(item.weight for item in unit.cargo)
    remaining_cap = max(0, unit.cargo_capacity - used)
    plan = optimize_cargo(available, remaining_cap)
    unit.cargo.extend(plan.selected)
    return plan
