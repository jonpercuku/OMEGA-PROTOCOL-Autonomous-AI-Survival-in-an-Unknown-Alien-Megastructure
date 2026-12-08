"""Unit tests for agents, partial observability, dynamic events, and lockdowns."""

import unittest
from core.events import EventDispatcher, WorldEvent
from core.decisions import LockdownRegistry
from agents.unit import AutonomousUnit
from agents.sentinel import HostileSentinel
from sim.scenarios import build_primary_facility
from sim.runner import run_mission
from tests.test_planners import make_sample_graph


class TestAgentsAndWorld(unittest.TestCase):
    def test_partial_observability_limits_initial_knowledge(self) -> None:
        g = make_sample_graph()
        unit = AutonomousUnit("U1", "Technician", "A")
        unit.scan(g, verbose=False)
        self.assertIn("B", unit.knowledge.known_sectors)
        self.assertIn("C", unit.knowledge.known_sectors)
        self.assertNotIn("E", unit.knowledge.known_sectors)

    def test_disabled_unit_cannot_move(self) -> None:
        g = make_sample_graph()
        unit = AutonomousUnit("U1", "Recon", "A", health=0)
        self.assertFalse(unit.move_to(g, "B", verbose=False))

    def test_dynamic_events_update_graph(self) -> None:
        g = make_sample_graph()
        self.assertTrue(EventDispatcher.apply(g, WorldEvent("collapse", "A", "B"), verbose=False))
        self.assertIsNone(g.weight("A", "B"))
        self.assertTrue(EventDispatcher.apply(g, WorldEvent("restore", "A", "B", delta=5), verbose=False))
        self.assertEqual(g.weight("A", "B"), 5)
        self.assertTrue(EventDispatcher.apply(g, WorldEvent("hazard", "A", "B", delta=3), verbose=False))
        self.assertEqual(g.weight("A", "B"), 8)

    def test_lockdown_is_irreversible(self) -> None:
        g = make_sample_graph()
        reg = LockdownRegistry()
        self.assertTrue(reg.seal_corridor(g, "A", "B", verbose=False))
        self.assertFalse(reg.try_reopen(g, "A", "B", weight=2, verbose=False))
        self.assertIsNone(g.weight("A", "B"))

    def test_sentinel_chases_and_attacks(self) -> None:
        g = make_sample_graph()
        unit = AutonomousUnit("U1", "Recon", "B", health=100)
        sentinel = HostileSentinel("S1", "B", ["B", "D"], detection_range=5, damage=25)
        sentinel.step(g, [unit], verbose=False)
        self.assertEqual(unit.health, 75)

    def test_integrated_mission_runs_end_to_end(self) -> None:
        facility = build_primary_facility()
        summary = run_mission(facility)
        self.assertEqual(summary["cargo_value"], 105)
        self.assertGreater(len(summary["assignments"]), 0)
        self.assertIn("metrics", summary)

    def test_knowledge_sharing_reduces_blind_spots(self) -> None:
        g = make_sample_graph()
        u1 = AutonomousUnit("U1", "Technician", "A")
        u2 = AutonomousUnit("U2", "Guardian", "D")
        u1.scan(g, verbose=False)
        u2.scan(g, verbose=False)
        self.assertNotIn("E", u1.knowledge.known_sectors)
        added = u1.knowledge.merge_from(u2.knowledge)
        self.assertGreater(added, 0)
        self.assertIn("E", u1.knowledge.known_sectors)


if __name__ == "__main__":
    unittest.main()
