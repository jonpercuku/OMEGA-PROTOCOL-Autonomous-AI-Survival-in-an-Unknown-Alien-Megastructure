# OMEGA-PROTOCOL-Autonomous-AI-Survival-in-an-Unknown-Alien-Megastructure

**Autonomous Multi-Agent Exploration, Coordination & Tactical Navigation System**

OMEGA PROTOCOL is a Python framework that models an unknown multi-sector facility as a weighted undirected graph and coordinates a heterogeneous team of autonomous robotic units (`Recon`, `Technician`, `Hauler`) under partial observability, dynamic corridor events, irreversible lockdowns, and adversarial threats.

## Architecture

- `core/` — Graph topology (`SectorGraph`), dynamic corridor events (`EventDispatcher`), irreversible lockdowns (`LockdownRegistry`), and local agent memory (`AgentKnowledge`).
- `planners/` — Shortest-path search (`dijkstra_search`, `astar_search`), role-aware greedy task allocation (`allocate_tasks`), collision-free space-time scheduling (`schedule_path`), 0/1 Knapsack cargo optimization (`optimize_cargo`, `load_unit_cargo`), and adversarial evasion (`minimax_decision`, `alphabeta_decision`).
- `agents/` — Heterogeneous units (`AutonomousUnit`) and hostile patrol entities (`HostileSentinel`).
- `sim/` — Facility scenarios and integrated end-to-end mission runner.
- `benchmarks/` — Averaged runtime, node-expansion, and peak-memory benchmarks for pathfinding and adversarial search, exporting CSV reports to `results/`.
- `tests/` — Automated unit tests using `unittest`.

## Running the Project

No external dependencies are required for the core simulation, benchmarks, or test suite (Python 3.10+ standard library only).

```powershell
# Run the integrated mission simulation
python main.py --mode mission

# Run partial-observability exploration demo
python main.py --mode unseen

# Run navigation & adversarial benchmarks (writes CSVs to results/)
python main.py --mode nav-bench
python main.py --mode minimax-bench

# Run all modes
python main.py --mode all
```

## Running Tests

```powershell
python -m unittest discover -s tests -v
```
