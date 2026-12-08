"""Zero-dependency HTML/SVG chart generator for benchmark results."""

from __future__ import annotations
import os
from typing import Dict, List


def _bar_chart_svg(title: str, labels: List[str], series: List[tuple[str, str, List[float]]]) -> str:
    width, height = 640, 260
    pad_l, pad_b, pad_t = 60, 40, 40
    chart_w = width - pad_l - 20
    chart_h = height - pad_b - pad_t
    max_val = max((v for _, _, vals in series for v in vals), default=1.0) or 1.0

    n_groups = max(1, len(labels))
    group_w = chart_w / n_groups
    bar_w = max(10, (group_w * 0.7) / max(1, len(series)))

    bars = []
    for g_idx, label in enumerate(labels):
        gx = pad_l + g_idx * group_w + group_w * 0.15
        for s_idx, (_, color, vals) in enumerate(series):
            val = vals[g_idx]
            bh = (val / max_val) * chart_h
            bx = gx + s_idx * bar_w
            by = pad_t + chart_h - bh
            bars.append(
                f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bar_w - 2:.1f}" '
                f'height="{bh:.1f}" fill="{color}" rx="2"/>'
                f'<text x="{bx + bar_w / 2:.1f}" y="{by - 4:.1f}" '
                f'font-size="10" text-anchor="middle" fill="#222">{val:.1f}</text>'
            )
        bars.append(
            f'<text x="{pad_l + (g_idx + 0.5) * group_w:.1f}" y="{height - 15}" '
            f'font-size="11" text-anchor="middle" fill="#333">{label}</text>'
        )

    legend = " ".join(
        f'<span style="display:inline-block;margin-right:14px;font-size:12px;">'
        f'<span style="display:inline-block;width:10px;height:10px;background:{c};margin-right:4px;"></span>{name}</span>'
        for name, c, _ in series
    )

    return (
        f'<div style="margin-bottom:28px;">'
        f'<h3 style="margin:0 0 6px 0;font-family:sans-serif;">{title}</h3>'
        f'<div style="margin-bottom:6px;font-family:sans-serif;">{legend}</div>'
        f'<svg width="{width}" height="{height}" style="background:#fafafa;border:1px solid #ddd;">'
        f'<line x1="{pad_l}" y1="{pad_t}" x2="{pad_l}" y2="{pad_t + chart_h}" stroke="#888"/>'
        f'<line x1="{pad_l}" y1="{pad_t + chart_h}" x2="{width - 10}" y2="{pad_t + chart_h}" stroke="#888"/>'
        f'{"".join(bars)}</svg></div>'
    )


def export_benchmark_charts(
    nav_rows: List[Dict[str, object]],
    minimax_rows: List[Dict[str, object]],
    dataset_rows: List[Dict[str, object]],
    out_path: str = os.path.join("results", "charts.html"),
) -> str:
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    sections = []

    if nav_rows:
        grids = [str(r["grid_size"]) for r in nav_rows if r["algorithm"] == "Dijkstra"]
        dijk_t = [float(r["avg_time_ms"]) for r in nav_rows if r["algorithm"] == "Dijkstra"]
        astar_t = [float(r["avg_time_ms"]) for r in nav_rows if r["algorithm"] == "A*"]
        sections.append(
            _bar_chart_svg(
                "Navigation Runtime (ms): Dijkstra vs A*",
                grids,
                [("Dijkstra (ms)", "#4a7c59", dijk_t), ("A* (ms)", "#2b59c3", astar_t)],
            )
        )

    if minimax_rows:
        depths = [f"Depth {r['depth']}" for r in minimax_rows]
        mm_n = [float(r["minimax_nodes"]) for r in minimax_rows]
        ab_n = [float(r["alphabeta_nodes"]) for r in minimax_rows]
        sections.append(
            _bar_chart_svg(
                "Adversarial Search Nodes: Minimax vs Alpha-Beta",
                depths,
                [("Minimax", "#c0392b", mm_n), ("Alpha-Beta", "#27ae60", ab_n)],
            )
        )

    if dataset_rows:
        labels = [str(r["dataset"]) for r in dataset_rows]
        times = [float(r["time_ms"]) for r in dataset_rows]
        mem = [float(r["peak_memory_kb"]) for r in dataset_rows]
        sections.append(
            _bar_chart_svg(
                "Dataset Scalability: Time (ms) & Peak Memory (KB)",
                labels,
                [("Time (ms)", "#8e44ad", times), ("Peak Memory (KB)", "#e67e22", mem)],
            )
        )

    html = (
        "<!DOCTYPE html><html><head><meta charset='utf-8'>"
        "<title>Aetheris Benchmark Charts</title></head>"
        "<body style='font-family:sans-serif;padding:24px;max-width:720px;'>"
        "<h2>Aetheris Performance Charts</h2>"
        f"{''.join(sections)}</body></html>"
    )
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(html)
    print(f"Saved charts to {out_path}")
    return out_path
