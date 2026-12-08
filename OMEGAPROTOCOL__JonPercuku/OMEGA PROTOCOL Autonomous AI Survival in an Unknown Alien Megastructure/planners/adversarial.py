"""Adversarial evasion planning with Minimax and Alpha-Beta pruning."""

from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
from core.graph import SectorGraph
from planners.pathfinding import dijkstra_search


@dataclass
class SearchStats:
    nodes_explored: int = 0


def evaluate_safety(graph: SectorGraph, unit_sector: str, threat_sector: str) -> int:
    """Higher score indicates a safer distance from the hostile sentinel."""
    if unit_sector == threat_sector:
        return -1000
    res = dijkstra_search(graph, unit_sector, threat_sector)
    if not res.reachable:
        return 100
    return int(res.cost) * 10


def candidate_moves(graph: SectorGraph, sector: str) -> List[str]:
    moves = set(graph.neighbors(sector).keys())
    moves.add(sector)
    return sorted(moves)


def minimax_decision(
    graph: SectorGraph,
    unit_sector: str,
    threat_sector: str,
    depth: int,
    maximizing: bool,
    stats: Optional[SearchStats] = None,
) -> Tuple[int, str]:
    if stats is not None:
        stats.nodes_explored += 1

    if unit_sector == threat_sector:
        return -1000, unit_sector
    if depth == 0:
        return evaluate_safety(graph, unit_sector, threat_sector), unit_sector

    if maximizing:
        best_val = -10**9
        best_move = unit_sector
        for nxt in candidate_moves(graph, unit_sector):
            val, _ = minimax_decision(graph, nxt, threat_sector, depth - 1, False, stats)
            if val > best_val:
                best_val = val
                best_move = nxt
        return best_val, best_move

    best_val = 10**9
    best_move = threat_sector
    for nxt in candidate_moves(graph, threat_sector):
        val, _ = minimax_decision(graph, unit_sector, nxt, depth - 1, True, stats)
        if val < best_val:
            best_val = val
            best_move = nxt
    return best_val, best_move


def alphabeta_decision(
    graph: SectorGraph,
    unit_sector: str,
    threat_sector: str,
    depth: int,
    maximizing: bool,
    alpha: float = float("-inf"),
    beta: float = float("inf"),
    stats: Optional[SearchStats] = None,
) -> Tuple[int, str]:
    if stats is not None:
        stats.nodes_explored += 1

    if unit_sector == threat_sector:
        return -1000, unit_sector
    if depth == 0:
        return evaluate_safety(graph, unit_sector, threat_sector), unit_sector

    if maximizing:
        best_val = -10**9
        best_move = unit_sector
        for nxt in candidate_moves(graph, unit_sector):
            val, _ = alphabeta_decision(
                graph, nxt, threat_sector, depth - 1, False, alpha, beta, stats
            )
            if val > best_val:
                best_val = val
                best_move = nxt
            alpha = max(alpha, best_val)
            if beta <= alpha:
                break
        return best_val, best_move

    best_val = 10**9
    best_move = threat_sector
    for nxt in candidate_moves(graph, threat_sector):
        val, _ = alphabeta_decision(
            graph, unit_sector, nxt, depth - 1, True, alpha, beta, stats
        )
        if val < best_val:
            best_val = val
            best_move = nxt
        beta = min(beta, best_val)
        if beta <= alpha:
            break
    return best_val, best_move


def select_evasive_move(
    graph: SectorGraph, unit_sector: str, threat_sector: str, depth: int = 3
) -> Tuple[str, int]:
    score, move = alphabeta_decision(graph, unit_sector, threat_sector, depth, True)
    return move, score


def compare_adversarial_planners(
    graph: SectorGraph, unit_sector: str, threat_sector: str, depth: int = 3
) -> Dict[str, Dict[str, object]]:
    mm_stats = SearchStats()
    ab_stats = SearchStats()

    mm_score, mm_move = minimax_decision(
        graph, unit_sector, threat_sector, depth, True, mm_stats
    )
    ab_score, ab_move = alphabeta_decision(
        graph, unit_sector, threat_sector, depth, True, stats=ab_stats
    )

    return {
        "minimax": {"move": mm_move, "score": mm_score, "nodes": mm_stats.nodes_explored},
        "alpha_beta": {"move": ab_move, "score": ab_score, "nodes": ab_stats.nodes_explored},
    }
