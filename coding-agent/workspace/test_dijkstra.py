"""
Comprehensive tests for Dijkstra's shortest-path implementation.
"""

import math
import pytest
from dijkstra import Graph, dijkstra, reconstruct_path, shortest_path


# ===========================================================================
# Helpers
# ===========================================================================

def make_directed_graph() -> Graph:
    """
    Classic textbook directed graph:

        (A)--1-->(B)--3-->(D)
         |        |        ^
         4        2        |
         v        v        1
        (C)--1-->(E)------/
    """
    g = Graph(directed=True)
    for u, v, w in [
        ("A", "B", 1),
        ("A", "C", 4),
        ("B", "D", 3),
        ("B", "E", 2),
        ("C", "E", 1),
        ("E", "D", 1),
    ]:
        g.add_edge(u, v, w)
    return g


def make_undirected_graph() -> Graph:
    """
    Simple undirected grid graph:

        1 -- 2 -- 3
        |         |
        4 -- 5 -- 6
    """
    g = Graph(directed=False)
    edges = [
        (1, 2, 1), (2, 3, 1),
        (1, 4, 1), (3, 6, 1),
        (4, 5, 1), (5, 6, 1),
    ]
    for u, v, w in edges:
        g.add_edge(u, v, w)
    return g


# ===========================================================================
# 1. Basic directed graph — distances
# ===========================================================================

class TestDirectedDistances:

    def setup_method(self):
        self.g = make_directed_graph()
        self.dist, self.prev = dijkstra(self.g, "A")

    def test_source_distance_is_zero(self):
        assert self.dist["A"] == 0

    def test_direct_neighbour(self):
        assert self.dist["B"] == 1

    def test_two_hop_path(self):
        # A→B→E costs 1+2=3;  A→C→E costs 4+1=5  →  shortest is 3
        assert self.dist["E"] == 3

    def test_best_path_to_d(self):
        # A→B→E→D = 1+2+1=4;  A→B→D = 1+3=4 (tie — both are optimal)
        assert self.dist["D"] == 4

    def test_all_nodes_reachable(self):
        for node in self.g.nodes:
            assert self.dist[node] < math.inf


# ===========================================================================
# 2. Basic directed graph — path reconstruction
# ===========================================================================

class TestDirectedPaths:

    def setup_method(self):
        self.g = make_directed_graph()
        self.dist, self.prev = dijkstra(self.g, "A")

    def test_path_to_self(self):
        path = reconstruct_path(self.prev, "A", "A")
        assert path == ["A"]

    def test_path_a_to_b(self):
        assert reconstruct_path(self.prev, "A", "B") == ["A", "B"]

    def test_path_a_to_e(self):
        path = reconstruct_path(self.prev, "A", "E")
        assert path == ["A", "B", "E"]

    def test_path_a_to_d(self):
        path = reconstruct_path(self.prev, "A", "D")
        # Acceptable: A→B→E→D or A→B→D  (both cost 4)
        assert path[0] == "A"
        assert path[-1] == "D"
        # Verify the path cost equals the recorded distance
        total = sum(
            next(w for nb, w in self.g.neighbours(path[i]) if nb == path[i + 1])
            for i in range(len(path) - 1)
        )
        assert total == self.dist["D"]

    def test_path_cost_matches_dist(self):
        """Every reconstructed path cost must equal the recorded distance."""
        for target in self.g.nodes:
            path = reconstruct_path(self.prev, "A", target)
            if path is None:
                continue
            cost = sum(
                next(w for nb, w in self.g.neighbours(path[i]) if nb == path[i + 1])
                for i in range(len(path) - 1)
            )
            assert cost == self.dist[target], f"Mismatch for target {target}"


# ===========================================================================
# 3. Undirected graph
# ===========================================================================

class TestUndirectedGraph:

    def setup_method(self):
        self.g = make_undirected_graph()
        self.dist, self.prev = dijkstra(self.g, 1)

    def test_distances(self):
        assert self.dist[1] == 0
        assert self.dist[2] == 1
        assert self.dist[3] == 2
        assert self.dist[4] == 1
        assert self.dist[5] == 2
        assert self.dist[6] == 3

    def test_path_1_to_6(self):
        path = reconstruct_path(self.prev, 1, 6)
        assert path[0] == 1 and path[-1] == 6
        assert len(path) == 4     # e.g. 1-2-3-6  or  1-4-5-6


# ===========================================================================
# 4. Unreachable nodes
# ===========================================================================

class TestUnreachable:

    def test_isolated_node(self):
        g = Graph(directed=True)
        g.add_edge("A", "B", 5)
        g.add_node("C")   # isolated

        dist, prev = dijkstra(g, "A")
        assert dist["C"] == math.inf
        assert reconstruct_path(prev, "A", "C") is None

    def test_one_way_edge_reverse(self):
        g = Graph(directed=True)
        g.add_edge("A", "B", 1)   # only A→B, not B→A
        dist, _ = dijkstra(g, "B")
        assert dist["A"] == math.inf

    def test_shortest_path_helper_unreachable(self):
        g = Graph(directed=True)
        g.add_edge("X", "Y", 2)
        g.add_node("Z")
        d, p = shortest_path(g, "X", "Z")
        assert d == math.inf
        assert p is None


# ===========================================================================
# 5. Single-node graph
# ===========================================================================

class TestSingleNode:

    def test_single_node_distance(self):
        g = Graph()
        g.add_node("solo")
        dist, _ = dijkstra(g, "solo")
        assert dist["solo"] == 0

    def test_single_node_path(self):
        g = Graph()
        g.add_node("solo")
        _, prev = dijkstra(g, "solo")
        assert reconstruct_path(prev, "solo", "solo") == ["solo"]


# ===========================================================================
# 6. Two nodes, one edge
# ===========================================================================

class TestTwoNodes:

    def test_forward(self):
        g = Graph(directed=True)
        g.add_edge("A", "B", 7)
        dist, prev = dijkstra(g, "A")
        assert dist["B"] == 7
        assert reconstruct_path(prev, "A", "B") == ["A", "B"]

    def test_reverse_unreachable(self):
        g = Graph(directed=True)
        g.add_edge("A", "B", 7)
        dist, _ = dijkstra(g, "B")
        assert dist["A"] == math.inf


# ===========================================================================
# 7. Graph with zero-weight edges
# ===========================================================================

class TestZeroWeightEdges:

    def test_zero_weight(self):
        g = Graph(directed=True)
        g.add_edge("A", "B", 0)
        g.add_edge("B", "C", 5)
        dist, prev = dijkstra(g, "A")
        assert dist["B"] == 0
        assert dist["C"] == 5
        assert reconstruct_path(prev, "A", "C") == ["A", "B", "C"]


# ===========================================================================
# 8. Larger graph with a shortcut — verify shortcut is chosen correctly
# ===========================================================================

class TestLargerGraph:
    """
    Linear chain: 0→1→2→…→9, each weight 1.
    Also adds a shortcut 0→5 with weight 3.

    Expected shortest distances from node 0:
      node 0 : 0
      node 1 : 1  (via chain)
      node 2 : 2  (via chain)
      node 3 : 3  (via chain; tied with shortcut path 3+…?)
      node 4 : 4  (via chain; shortcut only reaches 5, not 4)
      node 5 : 3  (via shortcut 0→5, cost 3 < chain cost 5)
      node 6 : 4  (via 0→5→6, cost 3+1=4 < chain cost 6)
      node 7 : 5  (via 0→5→6→7, cost 5 < chain cost 7)
      node 8 : 6
      node 9 : 7
    """

    def setup_method(self):
        self.g = Graph(directed=True)
        for i in range(9):
            self.g.add_edge(i, i + 1, 1)
        self.g.add_edge(0, 5, 3)   # shortcut
        self.dist, self.prev = dijkstra(self.g, 0)

    def test_chain_distances_nodes_0_to_4(self):
        """Nodes 0–4 are not improved by the shortcut."""
        expected = {0: 0, 1: 1, 2: 2, 3: 3, 4: 4}
        for node, d in expected.items():
            assert self.dist[node] == d, f"dist[{node}]: expected {d}, got {self.dist[node]}"

    def test_shortcut_improves_nodes_5_to_9(self):
        """Shortcut 0→5 (cost 3) beats chain cost of 5 for node 5, and
        propagates savings to nodes 6-9."""
        expected = {5: 3, 6: 4, 7: 5, 8: 6, 9: 7}
        for node, d in expected.items():
            assert self.dist[node] == d, f"dist[{node}]: expected {d}, got {self.dist[node]}"

    def test_path_uses_shortcut_to_node_9(self):
        path = reconstruct_path(self.prev, 0, 9)
        assert path[0] == 0 and path[-1] == 9
        # The shortcut (0→5) must appear in the optimal path
        assert 5 in path
        idx_0 = path.index(0)
        idx_5 = path.index(5)
        assert idx_5 == idx_0 + 1, "Shortcut 0→5 should be a direct step in the path"


# ===========================================================================
# 9. Parallel edges (multiple edges between same pair)
# ===========================================================================

class TestParallelEdges:

    def test_picks_cheaper_edge(self):
        g = Graph(directed=True)
        g.add_edge("A", "B", 10)
        g.add_edge("A", "B", 3)   # cheaper parallel edge
        dist, _ = dijkstra(g, "A")
        assert dist["B"] == 3


# ===========================================================================
# 10. Diamond / multiple paths — always picks minimum
# ===========================================================================

class TestDiamondGraph:
    """
        A
       / \
      2   5
     /     \
    B       C
     \     /
      1   3
       \ /
        D
    Shortest A→D: A→B→D = 2+1 = 3
    """

    def setup_method(self):
        self.g = Graph(directed=True)
        self.g.add_edge("A", "B", 2)
        self.g.add_edge("A", "C", 5)
        self.g.add_edge("B", "D", 1)
        self.g.add_edge("C", "D", 3)
        self.dist, self.prev = dijkstra(self.g, "A")

    def test_distance_a_to_d(self):
        assert self.dist["D"] == 3

    def test_path_a_to_d(self):
        path = reconstruct_path(self.prev, "A", "D")
        assert path == ["A", "B", "D"]


# ===========================================================================
# 11. Error handling
# ===========================================================================

class TestErrorHandling:

    def test_negative_weight_raises(self):
        g = Graph()
        with pytest.raises(ValueError, match="non-negative"):
            g.add_edge("A", "B", -1)

    def test_unknown_source_raises(self):
        g = Graph()
        g.add_edge("A", "B", 1)
        with pytest.raises(ValueError, match="Source node"):
            dijkstra(g, "Z")


# ===========================================================================
# 12. Convenience wrapper
# ===========================================================================

class TestShortestPathWrapper:

    def test_basic(self):
        g = Graph(directed=True)
        g.add_edge(1, 2, 4)
        g.add_edge(1, 3, 1)
        g.add_edge(3, 2, 2)
        d, p = shortest_path(g, 1, 2)
        assert d == 3
        assert p == [1, 3, 2]

    def test_source_equals_target(self):
        g = Graph(directed=True)
        g.add_edge("A", "B", 5)
        d, p = shortest_path(g, "A", "A")
        assert d == 0
        assert p == ["A"]


# ===========================================================================
# Run directly
# ===========================================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
