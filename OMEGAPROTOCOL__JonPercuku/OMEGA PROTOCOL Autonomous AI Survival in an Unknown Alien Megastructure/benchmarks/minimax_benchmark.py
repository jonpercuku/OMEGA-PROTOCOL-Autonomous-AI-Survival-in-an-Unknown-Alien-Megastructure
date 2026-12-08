"""Adversarial search benchmark comparing Minimax and Alpha-Beta pruning."""

from __future__ import annotations
import csv
import gc
import os
import time
import tracemalloc
from typing import Dict, List
from benchmarks.nav_benchmark import generate_grid_graph
from planners.adversarial import SearchStats, alphabeta_decision, minimax_decision


def _measure_search(fn, graph, unit_sec, threat_sec, depth) -> Dict[str, object]:
    gc.collect()
    tracemalloc.start()
    stats = SearchStats()
    t0 = time.perf_counter()
    score, move = fn(graph, unit_sec, threat_sec, depth, True, stats=stats)
    dt = (time.perf_counter() - t0) * 1000.0
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return {
        "score": score,
        "move": move,
        "nodes": stats.nodes_explored,
        "time_ms": dt,
        "peak_kb": peak / 1024.0,
    }


def run_adversarial_benchmark(save_csv: bool = True) -> List[Dict[str, object]]:
    graph = generate_grid_graph(5)
    unit_start = "G_0_0"
    threat_start = "G_4_4"
    depths = [2, 3, 4, 5]
    rows: List[Dict[str, object]] = []

    print("\n=== AETHERIS ADVERSARIAL BENCHMARK ===")
    for depth in depths:
        mm = _measure_search(minimax_decision, graph, unit_start, threat_start, depth)
        ab = _measure_search(alphabeta_decision, graph, unit_start, threat_start, depth)
        mm_nodes = int(mm["nodes"])
        ab_nodes = int(ab["nodes"])
        reduction = ((mm_nodes - ab_nodes) / mm_nodes * 100.0) if mm_nodes > 0 else 0.0

        print(
            f"Depth {depth}: Minimax={mm_nodes} nodes ({mm['time_ms']:.2f}ms) | "
            f"Alpha-Beta={ab_nodes} nodes ({ab['time_ms']:.2f}ms) | "
            f"Reduction={reduction:.1f}%"
        )

        rows.append(
            {
                "depth": depth,
                "minimax_nodes": mm_nodes,
                "alphabeta_nodes": ab_nodes,
                "reduction_pct": round(reduction, 2),
                "minimax_ms": round(float(mm["time_ms"]), 3),
                "alphabeta_ms": round(float(ab["time_ms"]), 3),
                "scores_match": mm["score"] == ab["score"],
            }
        )

    if save_csv:
        os.makedirs("results", exist_ok=True)
        out_path = os.path.join("results", "minimax_benchmark.csv")
        with open(out_path, "w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
        print(f"Saved results to {out_path}")

    return rows
