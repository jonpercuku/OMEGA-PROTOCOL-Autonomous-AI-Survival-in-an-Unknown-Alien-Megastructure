"""Partial observability and local map memory for autonomous units."""

from __future__ import annotations
from collections import deque
from typing import Dict, List, Optional, Set, Tuple
from core.graph import SectorGraph


class AgentKnowledge:
    """Maintains what an individual unit has observed so far."""

    def __init__(self, start_sector: str) -> None:
        self.known_sectors: Dict[str, Tuple[str, Optional[Tuple[int, int]]]] = {}
        self.known_links: Dict[str, Dict[str, int]] = {}
        self.scanned_sectors: Set[str] = set()
        self._record_sector(start_sector, "unknown", None)

    def _record_sector(
        self,
        sector_id: str,
        kind: str,
        coords: Optional[Tuple[int, int]],
    ) -> None:
        if sector_id not in self.known_sectors:
            self.known_sectors[sector_id] = (kind, coords)
            self.known_links[sector_id] = {}
        else:
            self.known_sectors[sector_id] = (kind, coords)

    def _record_link(self, src: str, dst: str, weight: int) -> None:
        if src not in self.known_sectors:
            self._record_sector(src, "unknown", None)
        if dst not in self.known_sectors:
            self._record_sector(dst, "unknown", None)
        self.known_links[src][dst] = weight
        self.known_links[dst][src] = weight

    def scan_from(
        self, world: SectorGraph, origin: str, sensor_range: int = 1
    ) -> List[str]:
        if origin not in world.sectors:
            return []
        if sensor_range < 1:
            raise ValueError("Sensor range must be >= 1.")

        queue = deque([(origin, 0)])
        visited = {origin}
        newly_found: List[str] = []

        while queue:
            current, dist = queue.popleft()
            sec = world.sectors[current]
            self._record_sector(current, sec.kind, sec.coords)
            if dist == 0:
                self.scanned_sectors.add(current)

            if dist >= sensor_range:
                continue

            for nbr, weight in world.neighbors(current).items():
                if nbr not in self.known_sectors:
                    nbr_sec = world.sectors[nbr]
                    self._record_sector(nbr, nbr_sec.kind, nbr_sec.coords)
                    newly_found.append(nbr)

                self._record_link(current, nbr, weight)

                if nbr not in visited:
                    visited.add(nbr)
                    queue.append((nbr, dist + 1))

        return newly_found

    def merge_from(self, other: AgentKnowledge) -> int:
        """Merges discoveries from another unit to avoid redundant exploration."""
        added = 0
        for sid, (kind, coords) in other.known_sectors.items():
            if sid not in self.known_sectors:
                added += 1
            self._record_sector(sid, kind, coords)
        for src, nbrs in other.known_links.items():
            for dst, w in nbrs.items():
                if src < dst:
                    self._record_link(src, dst, w)
        self.scanned_sectors.update(other.scanned_sectors)
        return added

    def build_local_graph(self) -> SectorGraph:
        local = SectorGraph()
        for sid, (kind, coords) in self.known_sectors.items():
            local.add_sector(sid, kind, coords)
        for src, nbrs in self.known_links.items():
            for dst, weight in nbrs.items():
                if src < dst:
                    local.link(src, dst, weight)
        return local
