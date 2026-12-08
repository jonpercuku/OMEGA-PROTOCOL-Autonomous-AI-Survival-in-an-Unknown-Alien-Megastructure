"""Integrated mission execution combining all Aetheris subsystems."""

from __future__ import annotations
import time
import tracemalloc
from typing import Dict, List
from core.events import EventDispatcher, WorldEvent
from core.decisions import LockdownRegistry
from core.graph import SectorGraph
from planners.pathfinding import astar_search, dijkstra_search, risk_energy_astar
from planners.allocator import TaskSpec, allocate_tasks
from planners.scheduler import ReservationTable, replan_affected_routes, schedule_path
from planners.cargo import CargoItem, load_unit_cargo
from planners.adversarial import compare_adversarial_planners, select_evasive_move
from agents.unit import AutonomousUnit
from agents.sentinel import HostileSentinel
from sim.scenarios import build_unseen_facility
from sim.metrics import build_mission_metrics


def _share_team_knowledge(units: List[AutonomousUnit]) -> None:
    for receiver in units:
        for sender in units:
            if receiver.unit_id != sender.unit_id:
                receiver.knowledge.merge_from(sender.knowledge)


def run_mission(world: SectorGraph) -> Dict[str, object]:
    """Executes an end-to-end multi-agent mission on a copy of `world`."""
    tracemalloc.start()
    t_start = time.perf_counter()

    sim_world = world.clone()
    lockdowns = LockdownRegistry()

    print("\n" + "=" * 54)
    print("  AETHERIS — INTEGRATED MULTI-AGENT MISSION")
    print("=" * 54)

    units = [
        AutonomousUnit("AETH-1", "Recon", "S0"),
        AutonomousUnit("AETH-2", "Technician", "S1"),
        AutonomousUnit("AETH-3", "Hauler", "S2"),
    ]

    for unit in units:
        unit.scan(sim_world)
    _share_team_knowledge(units)

    print("\n[1] ROLE-AWARE TASK ALLOCATION")
    tasks = [
        TaskSpec("TASK-SCAN-S3", "S3", "Recon", 55),
        TaskSpec("TASK-CHECK-S4", "S4", "Technician", 45),
        TaskSpec("TASK-HAUL-S5", "S5", "Hauler", 100),
    ]
    assignments = allocate_tasks(units, tasks, sim_world)
    for uid, assign in assignments.items():
        print(
            f"  {uid} -> {assign.task_id} (target={assign.target_sector}, "
            f"cost={assign.travel_cost}, route={assign.route})"
        )

    print("\n[2] MULTI-UNIT COORDINATION")
    table = ReservationTable()
    unit_map = {u.unit_id: u for u in units}
    schedules = {}
    max_tick = 0
    completed_tasks = 0

    for uid, assign in assignments.items():
        steps = schedule_path(uid, assign.route, table)
        schedules[uid] = steps
        if steps:
            completed_tasks += 1
            max_tick = max(max_tick, steps[-1].tick)
            summary = " -> ".join(f"t{s.tick}:{s.sector}({s.action})" for s in steps)
            print(f"  {uid}: {summary}")
            for step in steps:
                if step.action == "MOVE":
                    unit_map[uid].move_to(sim_world, step.sector, verbose=False)
        else:
            print(f"  {uid}: No conflict-free schedule found.")

    print("\n[3] NAVIGATION (A* vs DIJKSTRA vs RISK-ENERGY A*)")
    astar_res = astar_search(sim_world, "S0", "S6")
    dijk_res = dijkstra_search(sim_world, "S0", "S6")
    re_res = risk_energy_astar(sim_world, "S0", "S6")
    print(f"  A* route={astar_res.path}, cost={astar_res.cost}, expanded={astar_res.expanded_nodes}")
    print(f"  Dijkstra cost={dijk_res.cost}, expanded={dijk_res.expanded_nodes}")
    print(f"  Risk-Energy A* route={re_res.path}, score={re_res.cost:.2f}, expanded={re_res.expanded_nodes}")

    print("\n[4] CARGO OPTIMIZATION (0/1 KNAPSACK)")
    hauler = unit_map["AETH-3"]
    relics = [
        CargoItem("Quantum Shard", weight=2, value=45),
        CargoItem("Fusion Cell", weight=3, value=55),
        CargoItem("Telemetry Drive", weight=1, value=30),
        CargoItem("Cryo Core", weight=4, value=75),
    ]
    cargo_plan = load_unit_cargo(hauler, relics)
    print(
        f"  Loaded {[c.name for c in cargo_plan.selected]} "
        f"(weight={cargo_plan.total_weight}/{hauler.cargo_capacity}, "
        f"value={cargo_plan.total_value})"
    )

    print("\n[5] DYNAMIC EVENTS, RE-PLANNING & LOCKDOWN")
    EventDispatcher.apply(sim_world, WorldEvent("hazard", "S3", "S4", delta=3))
    lockdowns.seal_corridor(sim_world, "S0", "S2")
    lockdowns.try_reopen(sim_world, "S0", "S2", weight=4)

    t_replan0 = time.perf_counter()
    replanned = replan_affected_routes(
        sim_world,
        {"AETH-1": ["S0", "S2", "S3"], "AETH-2": ["S1", "S4"]},
        astar_search,
    )
    replan_ms = (time.perf_counter() - t_replan0) * 1000.0
    print(f"  Re-planned affected route AETH-1: {replanned['AETH-1']} ({replan_ms:.3f} ms)")

    print("\n[6] ADVERSARIAL SENTINEL EVASION")
    sentinel = HostileSentinel("SENTINEL-X", "S5", ["S5", "S4", "S6"])
    recon = unit_map["AETH-1"]
    evade_move, safety_score = select_evasive_move(sim_world, recon.sector, sentinel.sector, depth=3)
    comparison = compare_adversarial_planners(sim_world, recon.sector, sentinel.sector, depth=3)
    print(f"  Recon at {recon.sector}, Sentinel at {sentinel.sector}")
    print(f"  Recommended evasive move: {evade_move} (safety={safety_score})")
    print(
        f"  Nodes: Minimax={comparison['minimax']['nodes']}, "
        f"Alpha-Beta={comparison['alpha_beta']['nodes']}"
    )
    action_info = sentinel.step(sim_world, units)
    encounters = 1 if action_info["action"] in ("ATTACK", "CHASE") else 0

    total_ms = (time.perf_counter() - t_start) * 1000.0
    _, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    metrics = build_mission_metrics(
        world=sim_world,
        units=units,
        total_objectives=len(tasks),
        completed_objectives=completed_tasks,
        mission_rewards=float(cargo_plan.total_value + completed_tasks * 50),
        completion_ticks=max_tick,
        collisions=0,
        hostile_encounters=encounters,
        nodes_explored=astar_res.expanded_nodes + dijk_res.expanded_nodes + re_res.expanded_nodes,
        replan_time_ms=replan_ms,
        total_time_ms=total_ms,
        peak_memory_kb=peak_bytes / 1024.0,
    )

    print("\n[7] MISSION EVALUATION METRICS")
    print(
        f"  Success={metrics.mission_success_rate}% | Explored={metrics.explored_pct}% | "
        f"Survival={metrics.survival_rate}% | EnergyUsed={metrics.total_energy_consumed}"
    )
    print(
        f"  Artifacts={metrics.artifacts_recovered} | Collisions={metrics.collisions} | "
        f"Blocked={metrics.blocked_moves} | FinalScore={metrics.final_score}"
    )

    return {
        "assignments": assignments,
        "schedules": schedules,
        "cargo_value": cargo_plan.total_value,
        "astar_cost": astar_res.cost,
        "evade_move": evade_move,
        "metrics": metrics,
    }


def run_unseen_exploration() -> List[str]:
    """Demonstrates incremental discovery in an unknown facility."""
    world = build_unseen_facility()
    recon = AutonomousUnit("AETH-1", "Recon", "U0")
    print("\n=== UNSEEN FACILITY EXPLORATION ===")
    recon.scan(world)
    for target in ("U1", "U3", "U4", "U5"):
        recon.move_to(world, target)
    return recon.visited_sectors
