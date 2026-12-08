"""Role-constrained greedy task allocation for multi-agent teams."""

from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, List, Sequence, TYPE_CHECKING
from core.graph import SectorGraph
from planners.pathfinding import dijkstra_search

if TYPE_CHECKING:
    from agents.unit import AutonomousUnit


@dataclass(frozen=True)
class TaskSpec:
    task_id: str
    target_sector: str
    required_role: str
    priority_reward: float


@dataclass
class TaskAssignment:
    unit_id: str
    task_id: str
    target_sector: str
    route: List[str]
    travel_cost: float
    utility_score: float


def allocate_tasks(
    units: Sequence[AutonomousUnit],
    tasks: Sequence[TaskSpec],
    graph: SectorGraph,
) -> Dict[str, TaskAssignment]:
    """Assigns at most one compatible task per unit maximizing reward / (cost + 1)."""
    proposals = []

    for unit in units:
        if unit.health <= 0:
            continue
        for task in tasks:
            if unit.role != task.required_role:
                continue

            result = dijkstra_search(graph, unit.sector, task.target_sector)
            if not result.reachable or unit.energy < result.cost:
                continue

            utility = task.priority_reward / (result.cost + 1.0)
            proposals.append(
                (
                    utility,
                    TaskAssignment(
                        unit_id=unit.unit_id,
                        task_id=task.task_id,
                        target_sector=task.target_sector,
                        route=result.path or [],
                        travel_cost=result.cost,
                        utility_score=round(utility, 2),
                    ),
                )
            )

    proposals.sort(key=lambda pair: pair[0], reverse=True)

    assignments: Dict[str, TaskAssignment] = {}
    used_units = set()
    used_tasks = set()

    for _, proposal in proposals:
        if proposal.unit_id in used_units or proposal.task_id in used_tasks:
            continue
        assignments[proposal.unit_id] = proposal
        used_units.add(proposal.unit_id)
        used_tasks.add(proposal.task_id)

    return assignments
