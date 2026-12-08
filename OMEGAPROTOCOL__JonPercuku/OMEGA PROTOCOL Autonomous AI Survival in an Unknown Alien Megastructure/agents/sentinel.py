"""Hostile sentinel behavior: patrol, detect, chase, and attack."""

from __future__ import annotations
from typing import Dict, List, Sequence
from core.graph import SectorGraph
from planners.pathfinding import dijkstra_search
from agents.unit import AutonomousUnit


class HostileSentinel:
    """Autonomous threat patrolling the facility sectors."""

    def __init__(
        self,
        sentinel_id: str,
        start_sector: str,
        patrol_route: List[str],
        detection_range: int = 5,
        damage: int = 20,
    ) -> None:
        self.sentinel_id = sentinel_id
        self.sector = start_sector
        self.patrol_route = patrol_route
        self.patrol_idx = 0
        self.detection_range = detection_range
        self.damage = damage

    def decide(
        self, world: SectorGraph, units: Sequence[AutonomousUnit]
    ) -> Dict[str, object]:
        closest_unit = None
        best_path = None
        best_cost = float("inf")

        for unit in units:
            if unit.health <= 0:
                continue
            res = dijkstra_search(world, self.sector, unit.sector)
            if not res.reachable:
                continue
            if res.cost <= self.detection_range and res.cost < best_cost:
                closest_unit = unit
                best_path = res.path
                best_cost = res.cost

        if closest_unit is not None:
            if self.sector == closest_unit.sector:
                return {"action": "ATTACK", "target": closest_unit}
            if best_path and len(best_path) > 1:
                return {
                    "action": "CHASE",
                    "target": closest_unit,
                    "next_sector": best_path[1],
                }

        if len(self.patrol_route) > 1:
            nxt_idx = (self.patrol_idx + 1) % len(self.patrol_route)
            nxt_sec = self.patrol_route[nxt_idx]
            if nxt_sec in world.neighbors(self.sector):
                return {
                    "action": "PATROL",
                    "next_sector": nxt_sec,
                    "patrol_idx": nxt_idx,
                }

        return {"action": "HOLD"}

    def step(
        self,
        world: SectorGraph,
        units: Sequence[AutonomousUnit],
        verbose: bool = True,
    ) -> Dict[str, object]:
        action_info = self.decide(world, units)
        kind = action_info["action"]

        if kind == "ATTACK":
            target: AutonomousUnit = action_info["target"]
            target.health = max(0, target.health - self.damage)
            if verbose:
                print(
                    f"[{self.sentinel_id}] Attacked {target.unit_id} "
                    f"(health={target.health})."
                )
        elif kind in ("CHASE", "PATROL"):
            nxt = str(action_info["next_sector"])
            if nxt in world.neighbors(self.sector):
                prev = self.sector
                self.sector = nxt
                if kind == "PATROL":
                    self.patrol_idx = int(action_info["patrol_idx"])
                if verbose:
                    print(f"[{self.sentinel_id}] {kind}: {prev} -> {nxt}.")
        else:
            if verbose:
                print(f"[{self.sentinel_id}] Holding position at {self.sector}.")

        return action_info
