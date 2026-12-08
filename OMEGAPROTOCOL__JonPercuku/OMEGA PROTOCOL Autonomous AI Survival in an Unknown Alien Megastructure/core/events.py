"""Dynamic environmental events affecting facility corridors."""

from __future__ import annotations
from dataclasses import dataclass
from typing import Optional
from core.graph import SectorGraph


@dataclass
class WorldEvent:
    """Describes a runtime topology or traversal-cost change."""

    kind: str
    src: str
    dst: str
    delta: int = 1


class EventDispatcher:
    """Applies dynamic events to a SectorGraph."""

    @staticmethod
    def apply(graph: SectorGraph, event: WorldEvent, verbose: bool = True) -> bool:
        if event.kind == "collapse":
            if not graph.unlink(event.src, event.dst):
                if verbose:
                    print(f"[EVENT] Corridor {event.src}<->{event.dst} does not exist.")
                return False
            if verbose:
                print(f"[EVENT] Corridor {event.src}<->{event.dst} collapsed.")
            return True

        if event.kind == "restore":
            if event.delta <= 0:
                return False
            graph.link(event.src, event.dst, event.delta)
            if verbose:
                print(f"[EVENT] Corridor {event.src}<->{event.dst} restored (cost={event.delta}).")
            return True

        if event.kind == "hazard":
            current = graph.weight(event.src, event.dst)
            if current is None or event.delta <= 0:
                if verbose:
                    print(f"[EVENT] Invalid hazard update on {event.src}<->{event.dst}.")
                return False
            updated = current + event.delta
            graph.adj[event.src][event.dst] = updated
            graph.adj[event.dst][event.src] = updated
            if verbose:
                print(f"[EVENT] Hazard on {event.src}<->{event.dst}; cost raised to {updated}.")
            return True

        if verbose:
            print(f"[EVENT] Unknown event kind: {event.kind}")
        return False
