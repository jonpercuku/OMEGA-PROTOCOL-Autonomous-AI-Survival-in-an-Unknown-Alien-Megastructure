"""Shortest-path navigation using Dijkstra and A*."""

from __future__ import annotations
import heapq
from dataclasses import dataclass
from typing import Dict, List, Optional
from core.graph import SectorGraph


@dataclass
class PathResult:
    """Outcome of a graph shortest-path query."""

    path: Optional[List[str]]
    cost: float
    expanded_nodes: int

    @property
    def reachable(self) -> bool:
        return self.path is not None


def _reconstruct(parents: Dict[str, str], start: str, goal: str) -> List[str]:
    route = [goal]
    cursor = goal
    while cursor in parents:
        cursor = parents[cursor]
        route.append(cursor)
    route.reverse()
    if route[0] != start:
        return []
    return route


def manhattan_heuristic(graph: SectorGraph, node: str, goal: str) -> int:
    pos_a = graph.sectors[node].coords
    pos_b = graph.sectors[goal].coords
    if pos_a is None or pos_b is None:
        raise ValueError(f"Missing coordinates for A* heuristic: {node} or {goal}")
    return abs(pos_a[0] - pos_b[0]) + abs(pos_a[1] - pos_b[1])


def dijkstra_search(graph: SectorGraph, start: str, goal: str) -> PathResult:
    if start not in graph.sectors or goal not in graph.sectors:
        return PathResult(path=None, cost=float("inf"), expanded_nodes=0)

    dist: Dict[str, float] = {sid: float("inf") for sid in graph.sectors}
    dist[start] = 0.0
    parents: Dict[str, str] = {}
    pq: List[tuple[float, str]] = [(0.0, start)]
    settled = set()
    expanded = 0

    while pq:
        g_cost, current = heapq.heappop(pq)
        if current in settled:
            continue
        settled.add(current)
        expanded += 1

        if current == goal:
            break

        for nbr, weight in graph.neighbors(current).items():
            cand = g_cost + weight
            if cand < dist[nbr]:
                dist[nbr] = cand
                parents[nbr] = current
                heapq.heappush(pq, (cand, nbr))

    if dist[goal] == float("inf"):
        return PathResult(path=None, cost=float("inf"), expanded_nodes=expanded)

    return PathResult(
        path=_reconstruct(parents, start, goal),
        cost=dist[goal],
        expanded_nodes=expanded,
    )


def risk_energy_astar(
    graph: SectorGraph,
    start: str,
    goal: str,
    energy_weight: float = 0.5,
    risk_weight: float = 2.0,
) -> PathResult:
    """Modified A* minimizing travel + energy_weight * energy + risk_weight * risk."""
    if start not in graph.sectors or goal not in graph.sectors:
        raise ValueError("Start and goal sectors must exist in the graph.")

    dist: Dict[str, float] = {sid: float("inf") for sid in graph.sectors}
    dist[start] = 0.0
    parents: Dict[str, str] = {}
    h0 = float(manhattan_heuristic(graph, start, goal))
    pq: List[tuple[float, float, str]] = [(h0, 0.0, start)]
    settled = set()
    expanded = 0

    while pq:
        _, g_cost, current = heapq.heappop(pq)
        if current in settled:
            continue
        settled.add(current)
        expanded += 1

        if current == goal:
            break

        for nbr, weight in graph.neighbors(current).items():
            info = graph.corridor_info(current, nbr)
            e_cost = info.energy_cost if info is not None else weight
            r_cost = info.risk_level if info is not None else 0.0
            step_cost = float(weight) + energy_weight * e_cost + risk_weight * r_cost
            cand = g_cost + step_cost
            if cand < dist[nbr]:
                dist[nbr] = cand
                parents[nbr] = current
                f_cost = cand + float(manhattan_heuristic(graph, nbr, goal))
                heapq.heappush(pq, (f_cost, cand, nbr))

    if dist[goal] == float("inf"):
        return PathResult(path=None, cost=float("inf"), expanded_nodes=expanded)

    return PathResult(
        path=_reconstruct(parents, start, goal),
        cost=dist[goal],
        expanded_nodes=expanded,
    )


def astar_search(graph: SectorGraph, start: str, goal: str) -> PathResult:
    if start not in graph.sectors or goal not in graph.sectors:
        raise ValueError("Start and goal sectors must exist in the graph.")

    dist: Dict[str, float] = {sid: float("inf") for sid in graph.sectors}
    dist[start] = 0.0
    parents: Dict[str, str] = {}
    h0 = manhattan_heuristic(graph, start, goal)
    pq: List[tuple[float, float, str]] = [(float(h0), 0.0, start)]
    settled = set()
    expanded = 0

    while pq:
        _, g_cost, current = heapq.heappop(pq)
        if current in settled:
            continue
        settled.add(current)
        expanded += 1

        if current == goal:
            break

        for nbr, weight in graph.neighbors(current).items():
            cand = g_cost + weight
            if cand < dist[nbr]:
                dist[nbr] = cand
                parents[nbr] = current
                f_cost = cand + manhattan_heuristic(graph, nbr, goal)
                heapq.heappush(pq, (f_cost, cand, nbr))

    if dist[goal] == float("inf"):
        return PathResult(path=None, cost=float("inf"), expanded_nodes=expanded)

    return PathResult(
        path=_reconstruct(parents, start, goal),
        cost=dist[goal],
        expanded_nodes=expanded,
    )


def risk_energy_astar(
    graph: SectorGraph,
    start: str,
    goal: str,
    energy_weight: float = 0.5,
    risk_weight: float = 2.0,
) -> PathResult:
    """Modified A* minimizing travel + energy_weight * energy + risk_weight * risk."""
    if start not in graph.sectors or goal not in graph.sectors:
        raise ValueError("Start and goal sectors must exist in the graph.")

    dist: Dict[str, float] = {sid: float("inf") for sid in graph.sectors}
    dist[start] = 0.0
    parents: Dict[str, str] = {}
    h0 = float(manhattan_heuristic(graph, start, goal))
    pq: List[tuple[float, float, str]] = [(h0, 0.0, start)]
    settled = set()
    expanded = 0

    while pq:
        _, g_cost, current = heapq.heappop(pq)
        if current in settled:
            continue
        settled.add(current)
        expanded += 1

        if current == goal:
            break

        for nbr, weight in graph.neighbors(current).items():
            info = graph.corridor_info(current, nbr)
            e_cost = info.energy_cost if info is not None else weight
            r_cost = info.risk_level if info is not None else 0.0
            step_cost = float(weight) + energy_weight * e_cost + risk_weight * r_cost
            cand = g_cost + step_cost
            if cand < dist[nbr]:
                dist[nbr] = cand
                parents[nbr] = current
                f_cost = cand + float(manhattan_heuristic(graph, nbr, goal))
                heapq.heappush(pq, (f_cost, cand, nbr))

    if dist[goal] == float("inf"):
        return PathResult(path=None, cost=float("inf"), expanded_nodes=expanded)

    return PathResult(
        path=_reconstruct(parents, start, goal),
        cost=dist[goal],
        expanded_nodes=expanded,
    )
