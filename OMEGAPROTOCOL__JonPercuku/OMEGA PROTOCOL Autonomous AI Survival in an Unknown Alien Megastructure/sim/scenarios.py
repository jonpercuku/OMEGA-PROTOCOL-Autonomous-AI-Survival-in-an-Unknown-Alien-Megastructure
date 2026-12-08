"""Predefined facility topologies for demonstrations and experiments."""

from core.graph import SectorGraph


def build_primary_facility() -> SectorGraph:
    """Builds a 7-sector research outpost graph with spatial coordinates."""
    g = SectorGraph()
    g.add_sector("S0", "airlock", (0, 0))
    g.add_sector("S1", "relay", (2, 0))
    g.add_sector("S2", "hazard", (0, 1))
    g.add_sector("S3", "junction", (1, 1))
    g.add_sector("S4", "vault", (2, 1))
    g.add_sector("S5", "lab", (3, 1))
    g.add_sector("S6", "extraction", (4, 1))

    g.link("S0", "S1", 2)
    g.link("S0", "S2", 4)
    g.link("S1", "S3", 3)
    g.link("S2", "S3", 1)
    g.link("S3", "S4", 2)
    g.link("S4", "S5", 2)
    g.link("S5", "S6", 3)
    g.link("S1", "S4", 4)
    return g


def build_unseen_facility() -> SectorGraph:
    """Builds an unfamiliar multi-branch facility for partial-observability demos."""
    g = SectorGraph()
    g.add_sector("U0", "airlock", (0, 0))
    g.add_sector("U1", "corridor", (1, 0))
    g.add_sector("U2", "sensor", (2, 0))
    g.add_sector("U3", "reactor", (1, 1))
    g.add_sector("U4", "vault", (2, 1))
    g.add_sector("U5", "extraction", (3, 1))

    g.link("U0", "U1", 2)
    g.link("U1", "U2", 3)
    g.link("U1", "U3", 2)
    g.link("U2", "U4", 2)
    g.link("U3", "U4", 4)
    g.link("U4", "U5", 3)
    return g
