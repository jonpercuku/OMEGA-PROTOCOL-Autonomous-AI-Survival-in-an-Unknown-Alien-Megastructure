"""Autonomous robotic unit model with role-based capabilities."""

from __future__ import annotations
from typing import Dict, List, TYPE_CHECKING
from core.graph import SectorGraph
from core.knowledge import AgentKnowledge

if TYPE_CHECKING:
    from planners.cargo import CargoItem


ROLE_PROFILES: Dict[str, Dict[str, float]] = {
    "Recon": {"sensor_range": 2, "cargo_capacity": 1, "repair_power": 0, "speed": 2, "reliability": 0.95},
    "Technician": {"sensor_range": 1, "cargo_capacity": 2, "repair_power": 30, "speed": 1, "reliability": 0.98},
    "Hauler": {"sensor_range": 1, "cargo_capacity": 5, "repair_power": 0, "speed": 1, "reliability": 0.96},
    "Guardian": {"sensor_range": 1, "cargo_capacity": 2, "repair_power": 0, "speed": 1, "reliability": 0.99},
    "Hacker": {"sensor_range": 2, "cargo_capacity": 1, "repair_power": 10, "speed": 1, "reliability": 0.94},
}


class AutonomousUnit:
    """Represents a robotic agent operating under partial observability."""

    def __init__(
        self,
        unit_id: str,
        role: str,
        start_sector: str,
        energy: int = 100,
        health: int = 100,
    ) -> None:
        if role not in ROLE_PROFILES:
            raise ValueError(f"Unsupported unit role: {role}")

        profile = ROLE_PROFILES[role]
        self.unit_id = unit_id
        self.role = role
        self.sector = start_sector
        self.energy = energy
        self.initial_energy = energy
        self.health = health

        self.sensor_range = int(profile["sensor_range"])
        self.cargo_capacity = int(profile["cargo_capacity"])
        self.repair_power = int(profile["repair_power"])
        self.speed = int(profile["speed"])
        self.reliability = float(profile["reliability"])

        self.visited_sectors: List[str] = [start_sector]
        self.cargo: List[CargoItem] = []
        self.knowledge = AgentKnowledge(start_sector)
        self.blocked_moves: int = 0

    def scan(self, world: SectorGraph, verbose: bool = True) -> List[str]:
        discovered = self.knowledge.scan_from(world, self.sector, self.sensor_range)
        if verbose:
            print(
                f"[{self.unit_id}] Scanned {self.sector}; "
                f"new={discovered}, total_known={len(self.knowledge.known_sectors)}"
            )
        return discovered

    def move_to(
        self, world: SectorGraph, destination: str, verbose: bool = True
    ) -> bool:
        if self.health <= 0:
            if verbose:
                print(f"[{self.unit_id}] Unit disabled; movement aborted.")
            return False

        if self.sector not in self.knowledge.scanned_sectors:
            self.scan(world, verbose=verbose)

        known_nbrs = self.knowledge.known_links.get(self.sector, {})
        if destination not in known_nbrs:
            if verbose:
                print(f"[{self.unit_id}] Destination {destination} is not known from {self.sector}.")
            return False

        cost = world.weight(self.sector, destination)
        if cost is None:
            self.blocked_moves += 1
            if verbose:
                print(f"[{self.unit_id}] Corridor {self.sector}<->{destination} is unavailable.")
            return False

        if self.energy < cost:
            self.blocked_moves += 1
            if verbose:
                print(f"[{self.unit_id}] Insufficient energy ({self.energy} < {cost}).")
            return False

        self.energy -= cost
        self.sector = destination
        if destination not in self.visited_sectors:
            self.visited_sectors.append(destination)

        if verbose:
            print(f"[{self.unit_id}] Moved to {destination} (energy={self.energy}).")

        self.scan(world, verbose=verbose)
        return True

    def repair(self, target: AutonomousUnit, verbose: bool = True) -> bool:
        if self.repair_power <= 0 or self.health <= 0:
            if verbose:
                print(f"[{self.unit_id}] Cannot perform repairs.")
            return False
        if self.unit_id == target.unit_id:
            if verbose:
                print(f"[{self.unit_id}] Self-repair is not supported.")
            return False
        if target.health >= 100:
            if verbose:
                print(f"[{self.unit_id}] {target.unit_id} is already at full health.")
            return False

        target.health = min(100, target.health + self.repair_power)
        if verbose:
            print(f"[{self.unit_id}] Repaired {target.unit_id} -> health={target.health}.")
        return True
