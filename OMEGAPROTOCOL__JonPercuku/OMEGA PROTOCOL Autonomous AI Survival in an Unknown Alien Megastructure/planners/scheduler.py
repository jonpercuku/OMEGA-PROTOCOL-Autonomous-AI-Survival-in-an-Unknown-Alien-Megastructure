"""Space-time reservation scheduling to prevent multi-unit collisions."""

from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, List, Optional, Set, Tuple


@dataclass(frozen=True)
class ScheduleStep:
    tick: int
    sector: str
    action: str


class ReservationTable:
    """Tracks occupied sectors and corridors across discrete time steps."""

    def __init__(self) -> None:
        self.sector_claims: Dict[Tuple[str, int], Set[str]] = {}
        self.corridor_claims: Dict[Tuple[str, str, int], Set[str]] = {}

    def sector_free(self, sector: str, tick: int, unit_id: str) -> bool:
        owners = self.sector_claims.get((sector, tick), set())
        return not any(owner != unit_id for owner in owners)

    def corridor_free(self, src: str, dst: str, tick: int, unit_id: str) -> bool:
        fwd = self.corridor_claims.get((src, dst, tick), set())
        rev = self.corridor_claims.get((dst, src, tick), set())
        return not any(owner != unit_id for owner in fwd) and not any(
            owner != unit_id for owner in rev
        )

    def claim_sector(self, sector: str, tick: int, unit_id: str) -> None:
        self.sector_claims.setdefault((sector, tick), set()).add(unit_id)

    def claim_corridor(self, src: str, dst: str, tick: int, unit_id: str) -> None:
        self.corridor_claims.setdefault((src, dst, tick), set()).add(unit_id)


def schedule_path(
    unit_id: str,
    route: List[str],
    table: ReservationTable,
    horizon: int = 50,
) -> Optional[List[ScheduleStep]]:
    """Builds a collision-free schedule for `route` using `table`."""
    if not route:
        return None

    tick = 0
    current = route[0]
    if not table.sector_free(current, 0, unit_id):
        return None

    table.claim_sector(current, 0, unit_id)
    steps: List[ScheduleStep] = [ScheduleStep(tick=0, sector=current, action="START")]

    for nxt in route[1:]:
        advanced = False
        while tick < horizon:
            next_tick = tick + 1
            can_enter_next = table.sector_free(nxt, next_tick, unit_id)
            no_swap_conflict = table.corridor_free(current, nxt, tick, unit_id)
            can_leave_safely = table.sector_free(current, next_tick, unit_id)

            if can_enter_next and no_swap_conflict and can_leave_safely:
                tick = next_tick
                table.claim_sector(nxt, tick, unit_id)
                table.claim_corridor(current, nxt, tick - 1, unit_id)
                current = nxt
                steps.append(ScheduleStep(tick=tick, sector=current, action="MOVE"))
                advanced = True
                break

            if not table.sector_free(current, next_tick, unit_id):
                return None

            tick = next_tick
            table.claim_sector(current, tick, unit_id)
            steps.append(ScheduleStep(tick=tick, sector=current, action="WAIT"))

        if not advanced:
            return None

    return steps


def route_is_valid(graph, route: List[str]) -> bool:
    """Checks whether all consecutive corridors in `route` still exist."""
    if len(route) < 2:
        return len(route) == 1
    return all(graph.weight(route[i], route[i + 1]) is not None for i in range(len(route) - 1))


def replan_affected_routes(
    graph,
    routes: Dict[str, List[str]],
    path_fn,
) -> Dict[str, List[str]]:
    """Locally re-plans only routes invalidated by topology changes."""
    updated = dict(routes)
    for uid, route in routes.items():
        if len(route) >= 2 and not route_is_valid(graph, route):
            res = path_fn(graph, route[0], route[-1])
            updated[uid] = res.path if res.reachable and res.path else []
    return updated
