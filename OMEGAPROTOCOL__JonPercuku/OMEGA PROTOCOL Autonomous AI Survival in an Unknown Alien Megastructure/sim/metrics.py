"""Mission evaluation metrics and formal scoring model."""

from __future__ import annotations
from dataclasses import dataclass
from typing import Sequence
from core.graph import SectorGraph
from agents.unit import AutonomousUnit


@dataclass
class MissionMetrics:
    mission_success_rate: float
    artifacts_recovered: int
    explored_pct: float
    survival_rate: float
    total_energy_consumed: int
    completion_ticks: int
    collisions: int
    blocked_moves: int
    hostile_encounters: int
    failed_objectives: int
    nodes_explored: int
    replan_time_ms: float
    total_time_ms: float
    peak_memory_kb: float
    final_score: float


def compute_final_score(
    mission_rewards: float,
    explored_pct: float,
    surviving_units: int,
    total_units: int,
    energy_consumed: int,
    failed_objectives: int,
    total_time_ms: float,
) -> float:
    """
    Final Score = Mission Rewards + Exploration Rewards + Survival Rewards
                  - Energy Penalties - Robot Loss Penalties
                  - Mission Failure Penalties - Computational Cost Penalties
    """
    exploration_rewards = explored_pct * 1.5
    survival_rewards = surviving_units * 40.0
    energy_penalties = energy_consumed * 0.5
    robot_loss_penalties = (total_units - surviving_units) * 80.0
    failure_penalties = failed_objectives * 50.0
    compute_penalties = total_time_ms * 0.05

    return round(
        mission_rewards
        + exploration_rewards
        + survival_rewards
        - energy_penalties
        - robot_loss_penalties
        - failure_penalties
        - compute_penalties,
        2,
    )


def build_mission_metrics(
    world: SectorGraph,
    units: Sequence[AutonomousUnit],
    total_objectives: int,
    completed_objectives: int,
    mission_rewards: float,
    completion_ticks: int,
    collisions: int,
    hostile_encounters: int,
    nodes_explored: int,
    replan_time_ms: float,
    total_time_ms: float,
    peak_memory_kb: float,
) -> MissionMetrics:
    known_union = set()
    for u in units:
        known_union.update(u.knowledge.known_sectors.keys())

    explored_pct = (len(known_union) / max(1, len(world.sectors))) * 100.0
    surviving = sum(1 for u in units if u.health > 0)
    survival_rate = (surviving / max(1, len(units))) * 100.0
    energy_consumed = sum(u.initial_energy - u.energy for u in units)
    blocked = sum(u.blocked_moves for u in units)
    artifacts = sum(len(u.cargo) for u in units)
    failed = max(0, total_objectives - completed_objectives)
    success_rate = (completed_objectives / max(1, total_objectives)) * 100.0

    score = compute_final_score(
        mission_rewards=mission_rewards,
        explored_pct=explored_pct,
        surviving_units=surviving,
        total_units=len(units),
        energy_consumed=energy_consumed,
        failed_objectives=failed,
        total_time_ms=total_time_ms,
    )

    return MissionMetrics(
        mission_success_rate=round(success_rate, 1),
        artifacts_recovered=artifacts,
        explored_pct=round(explored_pct, 1),
        survival_rate=round(survival_rate, 1),
        total_energy_consumed=energy_consumed,
        completion_ticks=completion_ticks,
        collisions=collisions,
        blocked_moves=blocked,
        hostile_encounters=hostile_encounters,
        failed_objectives=failed,
        nodes_explored=nodes_explored,
        replan_time_ms=round(replan_time_ms, 3),
        total_time_ms=round(total_time_ms, 3),
        peak_memory_kb=round(peak_memory_kb, 2),
        final_score=score,
    )
