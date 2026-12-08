"""Unit tests for Aetheris planning, scheduling, optimization, and adversarial modules."""

import unittest
from core.graph import SectorGraph
from agents.unit import AutonomousUnit
from planners.pathfinding import astar_search, dijkstra_search, risk_energy_astar
from planners.allocator import TaskSpec, allocate_tasks
from planners.scheduler import ReservationTable, replan_affected_routes, schedule_path
from planners.cargo import CargoItem, load_unit_cargo, optimize_cargo
from planners.adversarial import SearchStats, alphabeta_decision, minimax_decision


def make_sample_graph() -> SectorGraph:
    g = SectorGraph()
    g.add_sector("A", "airlock", (0, 0))
    g.add_sector("B", "normal", (2, 0))
    g.add_sector("C", "normal", (0, 1))
    g.add_sector("D", "normal", (1, 1))
    g.add_sector("E", "vault", (2, 1))
    g.link("A", "B", 2)
    g.link("A", "C", 4)
    g.link("B", "D", 3)
    g.link("C", "D", 1)
    g.link("D", "E", 2)
    return g


class TestPlanners(unittest.TestCase):
    def test_dijkstra_and_astar_agree_on_optimal_cost(self) -> None:
        g = make_sample_graph()
        d_res = dijkstra_search(g, "A", "E")
        a_res = astar_search(g, "A", "E")
        self.assertTrue(d_res.reachable)
        self.assertTrue(a_res.reachable)
        self.assertEqual(d_res.cost, 7)
        self.assertEqual(a_res.cost, 7)

    def test_unreachable_sector_returns_inf(self) -> None:
        g = make_sample_graph()
        g.add_sector("ISOLATED", "normal", (9, 9))
        res = dijkstra_search(g, "A", "ISOLATED")
        self.assertFalse(res.reachable)
        self.assertEqual(res.cost, float("inf"))

    def test_task_allocation_respects_roles_and_energy(self) -> None:
        g = make_sample_graph()
        units = [
            AutonomousUnit("U1", "Recon", "A", energy=50),
            AutonomousUnit("U2", "Hauler", "C", energy=2),
        ]
        tasks = [
            TaskSpec("T1", "D", "Recon", 40),
            TaskSpec("T2", "E", "Hauler", 100),
        ]
        assigned = allocate_tasks(units, tasks, g)
        self.assertIn("U1", assigned)
        self.assertEqual(assigned["U1"].task_id, "T1")
        self.assertNotIn("U2", assigned)

    def test_scheduler_prevents_vertex_and_head_on_collisions(self) -> None:
        table = ReservationTable()
        s1 = schedule_path("U1", ["A", "B", "C"], table)
        s2 = schedule_path("U2", ["D", "B", "E"], table)
        self.assertIsNotNone(s1)
        self.assertIsNotNone(s2)

        occupied = {(step.sector, step.tick): "U1" for step in s1}
        for step in s2:
            if (step.sector, step.tick) in occupied:
                self.fail(f"Vertex collision at {step.sector} tick {step.tick}")

        t2 = ReservationTable()
        p1 = schedule_path("U1", ["A", "B"], t2)
        p2 = schedule_path("U2", ["B", "A"], t2)
        self.assertIsNotNone(p1)
        self.assertIsNone(p2)

    def test_knapsack_and_load_unit_cargo(self) -> None:
        items = [
            CargoItem("X", 2, 40),
            CargoItem("Y", 3, 50),
            CargoItem("Z", 1, 30),
            CargoItem("W", 4, 70),
        ]
        plan = optimize_cargo(items, capacity=5)
        self.assertEqual(plan.total_value, 100)
        self.assertLessEqual(plan.total_weight, 5)

        hauler = AutonomousUnit("H1", "Hauler", "A")
        loaded = load_unit_cargo(hauler, items)
        self.assertEqual(loaded.total_value, 100)
        self.assertEqual(len(hauler.cargo), len(loaded.selected))

    def test_alphabeta_matches_minimax_with_fewer_or_equal_nodes(self) -> None:
        g = make_sample_graph()
        mm_stats = SearchStats()
        ab_stats = SearchStats()
        mm_score, _ = minimax_decision(g, "A", "E", depth=3, maximizing=True, stats=mm_stats)
        ab_score, _ = alphabeta_decision(g, "A", "E", depth=3, maximizing=True, stats=ab_stats)
        self.assertEqual(mm_score, ab_score)
        self.assertLessEqual(ab_stats.nodes_explored, mm_stats.nodes_explored)

    def test_risk_energy_astar_avoids_high_risk_corridor(self) -> None:
        g = SectorGraph()
        for sid, xy in [("A", (0, 0)), ("B", (1, 0)), ("C", (0, 1)), ("D", (1, 1))]:
            g.add_sector(sid, "standard", xy)
        g.link("A", "B", weight=1, energy_cost=1, risk_level=20.0)
        g.link("B", "D", weight=1, energy_cost=1, risk_level=0.0)
        g.link("A", "C", weight=2, energy_cost=2, risk_level=0.0)
        g.link("C", "D", weight=2, energy_cost=2, risk_level=0.0)

        res = risk_energy_astar(g, "A", "D")
        self.assertEqual(res.path, ["A", "C", "D"])

    def test_replan_affected_routes_only_updates_broken_routes(self) -> None:
        g = make_sample_graph()
        g.unlink("A", "B")
        updated = replan_affected_routes(
            g,
            {"U1": ["A", "B", "D"], "U2": ["C", "D", "E"]},
            astar_search,
        )
        self.assertEqual(updated["U1"], ["A", "C", "D"])
        self.assertEqual(updated["U2"], ["C", "D", "E"])


if __name__ == "__main__":
    unittest.main()
