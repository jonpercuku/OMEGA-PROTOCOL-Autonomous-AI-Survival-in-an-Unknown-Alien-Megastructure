"""Navigation benchmark comparing Dijkstra and A* across grid sizes."""

from __future__ import annotations
import csv
import gc
import os
import random
import time
import tracemalloc
from typing import Callable, Dict, List
from core.graph import SectorGraph
from planners.pathfinding import PathResult, astar_search, dijkstra_search, risk_energy_astar
from planners.allocator import TaskSpec, allocate_tasks
from agents.unit import AutonomousUnit


def generate_grid_graph(size: int) -> SectorGraph:
    graph = SectorGraph()
    for r in range(size):
        for c in range(size):
            graph.add_sector(f"G_{r}_{c}", "standard", (c, r))
    for r in range(size):
        for c in range(size):
            cur = f"G_{r}_{c}"
            if c + 1 < size:
                graph.link(cur, f"G_{r}_{c + 1}", 1)
            if r + 1 < size:
                graph.link(cur, f"G_{r + 1}_{c}", 1)
    return graph


def _measure_planner(
    fn: Callable[[SectorGraph, str, str], PathResult],
    graph: SectorGraph,
    start: str,
    goal: str,
    repeats: int = 3,
) -> Dict[str, float]:
    times: List[float] = []
    peak_kb = 0.0
    last_res = PathResult(None, float("inf"), 0)

    for _ in range(repeats):
        gc.collect()
        tracemalloc.start()
        t0 = time.perf_counter()
        last_res = fn(graph, start, goal)
        dt = (time.perf_counter() - t0) * 1000.0
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        times.append(dt)
        peak_kb = max(peak_kb, peak / 1024.0)

    return {
        "nodes": float(last_res.expanded_nodes),
        "cost": float(last_res.cost),
        "avg_time_ms": sum(times) / len(times),
        "peak_kb": peak_kb,
    }


def run_navigation_benchmark(save_csv: bool = True) -> List[Dict[str, object]]:
    sizes = [10, 32, 100]
    rows: List[Dict[str, object]] = []

    print("\n=== AETHERIS NAVIGATION BENCHMARK ===")
    for size in sizes:
        graph = generate_grid_graph(size)
        start = "G_0_0"
        goal = f"G_{size - 1}_{size - 1}"

        dijk = _measure_planner(dijkstra_search, graph, start, goal)
        astar = _measure_planner(astar_search, graph, start, goal)

        print(
            f"Grid {size}x{size} ({len(graph.sectors)} nodes): "
            f"Dijkstra={dijk['avg_time_ms']:.2f}ms ({int(dijk['nodes'])} nodes) | "
            f"A*={astar['avg_time_ms']:.2f}ms ({int(astar['nodes'])} nodes)"
        )

        for name, metrics in (("Dijkstra", dijk), ("A*", astar)):
            rows.append(
                {
                    "grid_size": f"{size}x{size}",
                    "algorithm": name,
                    "expanded_nodes": int(metrics["nodes"]),
                    "path_cost": metrics["cost"],
                    "avg_time_ms": round(metrics["avg_time_ms"], 3),
                    "peak_memory_kb": round(metrics["peak_kb"], 2),
                }
            )

    if save_csv:
        os.makedirs("results", exist_ok=True)
        out_path = os.path.join("results", "nav_benchmark.csv")
        with open(out_path, "w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
        print(f"Saved results to {out_path}")

    return rows


def generate_dataset_graph(num_chambers: int, num_edges: int, seed: int = 42) -> SectorGraph:
    rng = random.Random(seed)
    graph = SectorGraph()
    side = max(1, int(num_chambers**0.5))
    for i in range(num_chambers):
        graph.add_sector(f"C_{i}", "standard", (i % side, i // side))

    added = 0
    for i in range(1, num_chambers):
        parent = rng.randrange(0, i)
        w = rng.randint(1, 5)
        graph.link(f"C_{parent}", f"C_{i}", weight=w, energy_cost=w, risk_level=rng.uniform(0.0, 2.0))
        added += 1

    while added < num_edges:
        u = rng.randrange(0, num_chambers)
        v = rng.randrange(0, num_chambers)
        if u != v and graph.weight(f"C_{u}", f"C_{v}") is None:
            w = rng.randint(1, 8)
            graph.link(f"C_{u}", f"C_{v}", weight=w, energy_cost=w, risk_level=rng.uniform(0.0, 3.0))
            added += 1

    return graph


def run_dataset_benchmark(save_csv: bool = True) -> List[Dict[str, object]]:
    """Benchmarks SMALL (100/300/3/10) and MEDIUM (1000/4000/8/50) datasets."""
    specs = [
        ("SMALL", 100, 300, 3, 10),
        ("MEDIUM", 1000, 4000, 8, 50),
    ]
    roles = ["Recon", "Technician", "Hauler"]
    rows: List[Dict[str, object]] = []

    print("\n=== AETHERIS DATASET BENCHMARK (SMALL / MEDIUM) ===")
    for label, n_chambers, n_edges, n_robots, n_objs in specs:
        graph = generate_dataset_graph(n_chambers, n_edges)
        rng = random.Random(7)
        units = [
            AutonomousUnit(f"U_{i}", roles[i % len(roles)], f"C_{rng.randrange(n_chambers)}", energy=500)
            for i in range(n_robots)
        ]
        tasks = [
            TaskSpec(f"OBJ_{j}", f"C_{rng.randrange(n_chambers)}", roles[j % len(roles)], rng.randint(30, 100))
            for j in range(n_objs)
        ]

        gc.collect()
        tracemalloc.start()
        t0 = time.perf_counter()
        assigned = allocate_tasks(units, tasks, graph)
        re_res = risk_energy_astar(graph, "C_0", f"C_{n_chambers - 1}")
        dt_ms = (time.perf_counter() - t0) * 1000.0
        _, peak_b = tracemalloc.get_traced_memory()
        tracemalloc.stop()

        print(
            f"{label} ({n_chambers} nodes, {n_edges} edges, {n_robots} robots, {n_objs} objs): "
            f"Assigned={len(assigned)}, RiskA*Nodes={re_res.expanded_nodes}, "
            f"Time={dt_ms:.2f}ms, PeakMem={peak_b / 1024.0:.1f}KB"
        )

        rows.append(
            {
                "dataset": label,
                "chambers": n_chambers,
                "connections": n_edges,
                "robots": n_robots,
                "objectives": n_objs,
                "assigned_tasks": len(assigned),
                "risk_astar_nodes": re_res.expanded_nodes,
                "time_ms": round(dt_ms, 3),
                "peak_memory_kb": round(peak_b / 1024.0, 2),
            }
        )

    if save_csv:
        os.makedirs("results", exist_ok=True)
        out_path = os.path.join("results", "dataset_benchmark.csv")
        with open(out_path, "w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
        print(f"Saved results to {out_path}")

    return rows
