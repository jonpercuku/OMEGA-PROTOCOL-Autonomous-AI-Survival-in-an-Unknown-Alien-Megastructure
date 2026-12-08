"""Weighted undirected graph representation of facility sectors."""

from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, Optional, Tuple


@dataclass
class Sector:
    """Represents a single room or sector in the facility."""

    sector_id: str
    kind: str = "standard"
    coords: Optional[Tuple[int, int]] = None
    discovered: bool = False


@dataclass
class Corridor:
    """Metadata for a corridor linking two sectors."""

    weight: int = 1
    energy_cost: int = 1
    risk_level: float = 0.0
    available: bool = True


class SectorGraph:
    """Weighted undirected graph modeling sectors and connecting corridors."""

    def __init__(self) -> None:
        self.sectors: Dict[str, Sector] = {}
        self.adj: Dict[str, Dict[str, int]] = {}
        self.corridors: Dict[Tuple[str, str], Corridor] = {}

    @staticmethod
    def _edge_key(a: str, b: str) -> Tuple[str, str]:
        return (a, b) if a < b else (b, a)

    def add_sector(
        self,
        sector_id: str,
        kind: str = "standard",
        coords: Optional[Tuple[int, int]] = None,
    ) -> None:
        if sector_id not in self.sectors:
            self.sectors[sector_id] = Sector(
                sector_id=sector_id,
                kind=kind,
                coords=coords,
            )
            self.adj[sector_id] = {}

    def link(
        self,
        src: str,
        dst: str,
        weight: int = 1,
        energy_cost: Optional[int] = None,
        risk_level: float = 0.0,
    ) -> None:
        if src not in self.sectors or dst not in self.sectors:
            raise ValueError(f"Both sectors must exist before linking: {src}, {dst}")
        if src == dst:
            raise ValueError("Self-loops are not permitted in the sector graph.")
        if weight <= 0:
            raise ValueError("Corridor traversal weight must be positive.")

        e_cost = weight if energy_cost is None else energy_cost
        self.adj[src][dst] = weight
        self.adj[dst][src] = weight
        self.corridors[self._edge_key(src, dst)] = Corridor(
            weight=weight,
            energy_cost=e_cost,
            risk_level=max(0.0, risk_level),
            available=True,
        )

    def corridor_info(self, src: str, dst: str) -> Optional[Corridor]:
        return self.corridors.get(self._edge_key(src, dst))

    def unlink(self, src: str, dst: str) -> bool:
        if self.weight(src, dst) is None:
            return False
        del self.adj[src][dst]
        del self.adj[dst][src]
        self.corridors.pop(self._edge_key(src, dst), None)
        return True

    def neighbors(self, sector_id: str) -> Dict[str, int]:
        return self.adj.get(sector_id, {})

    def weight(self, src: str, dst: str) -> Optional[int]:
        return self.adj.get(src, {}).get(dst)

    def clone(self) -> SectorGraph:
        copy = SectorGraph()
        for sid, sec in self.sectors.items():
            copy.add_sector(sid, sec.kind, sec.coords)
            copy.sectors[sid].discovered = sec.discovered
        for src, nbrs in self.adj.items():
            for dst, w in nbrs.items():
                if src < dst:
                    info = self.corridor_info(src, dst)
                    if info is not None:
                        copy.link(src, dst, info.weight, info.energy_cost, info.risk_level)
                    else:
                        copy.link(src, dst, w)
        return copy

    def summary(self) -> str:
        lines = ["--- FACILITY SECTOR MAP ---"]
        for sid, nbrs in self.adj.items():
            sec = self.sectors[sid]
            lines.append(f"  {sid} ({sec.kind}): {nbrs}")
        lines.append("---------------------------")
        return "\n".join(lines)
