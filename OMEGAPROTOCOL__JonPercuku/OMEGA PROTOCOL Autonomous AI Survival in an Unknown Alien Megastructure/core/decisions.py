"""Irreversible architectural lockdown decisions."""

from __future__ import annotations
from dataclasses import dataclass
from typing import FrozenSet, List, Set, Tuple
from core.graph import SectorGraph


@dataclass(frozen=True)
class LockdownRecord:
    action: str
    corridor: Tuple[str, str]
    permanent: bool = True


class LockdownRegistry:
    """Tracks permanent corridor seals that cannot be undone."""

    def __init__(self) -> None:
        self.history: List[LockdownRecord] = []
        self.sealed: Set[FrozenSet[str]] = set()

    def seal_corridor(
        self, graph: SectorGraph, src: str, dst: str, verbose: bool = True
    ) -> bool:
        key = frozenset((src, dst))
        if key in self.sealed:
            if verbose:
                print(f"[LOCKDOWN] Corridor {src}<->{dst} is already permanently sealed.")
            return False

        if not graph.unlink(src, dst):
            if verbose:
                print(f"[LOCKDOWN] Corridor {src}<->{dst} does not exist.")
            return False

        self.sealed.add(key)
        self.history.append(LockdownRecord(action="SEAL", corridor=(src, dst)))
        if verbose:
            print(f"[LOCKDOWN] Permanent seal enacted on {src}<->{dst}.")
        return True

    def try_reopen(
        self, graph: SectorGraph, src: str, dst: str, weight: int = 1, verbose: bool = True
    ) -> bool:
        key = frozenset((src, dst))
        if key in self.sealed:
            if verbose:
                print(f"[LOCKDOWN] Rejected: {src}<->{dst} was permanently sealed.")
            return False

        graph.link(src, dst, weight)
        if verbose:
            print(f"[LOCKDOWN] Corridor {src}<->{dst} reopened (cost={weight}).")
        return True
