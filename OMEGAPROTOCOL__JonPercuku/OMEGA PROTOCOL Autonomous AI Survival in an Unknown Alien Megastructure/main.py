"""CLI entry point for the Aetheris multi-agent autonomous system."""

import argparse
from sim.scenarios import build_primary_facility
from sim.runner import run_mission, run_unseen_exploration
from benchmarks.nav_benchmark import run_dataset_benchmark, run_navigation_benchmark
from benchmarks.minimax_benchmark import run_adversarial_benchmark
from benchmarks.charts import export_benchmark_charts


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Aetheris: Autonomous Multi-Agent Exploration & Navigation"
    )
    parser.add_argument(
        "--mode",
        choices=["mission", "unseen", "nav-bench", "minimax-bench", "dataset-bench", "all"],
        default="mission",
        help="Execution mode (default: mission)",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    facility = build_primary_facility()

    if args.mode in ("mission", "all"):
        print(facility.summary())
        run_mission(facility)

    if args.mode in ("unseen", "all"):
        run_unseen_exploration()

    nav_rows = run_navigation_benchmark(save_csv=True) if args.mode in ("nav-bench", "all") else []
    mm_rows = run_adversarial_benchmark(save_csv=True) if args.mode in ("minimax-bench", "all") else []
    ds_rows = run_dataset_benchmark(save_csv=True) if args.mode in ("dataset-bench", "all") else []

    if args.mode == "all":
        export_benchmark_charts(nav_rows, mm_rows, ds_rows)


if __name__ == "__main__":
    main()
