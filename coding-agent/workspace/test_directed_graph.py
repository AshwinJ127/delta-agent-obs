"""
Comprehensive tests for DirectedGraph with cycle detection.
Run with:  python -m pytest test_directed_graph.py -v
       or:  python test_directed_graph.py
"""

import pytest
from directed_graph import DirectedGraph


# ═══════════════════════════════════════════════════════════════════════════════
# Helpers
# ═══════════════════════════════════════════════════════════════════════════════

def make_dag() -> DirectedGraph:
    """5-vertex DAG:  5→2→3, 5→0, 4→0, 4→1, 2→3, 3→1"""
    g = DirectedGraph()
    for u, v in [(5, 2), (5, 0), (4, 0), (4, 1), (2, 3), (3, 1)]:
        g.add_edge(u, v)
    return g


def make_cyclic() -> DirectedGraph:
    """Graph with a simple 3-cycle: 0→1→2→0, plus 0→3"""
    g = DirectedGraph()
    for u, v in [(0, 1), (1, 2), (2, 0), (0, 3)]:
        g.add_edge(u, v)
    return g


def make_self_loop() -> DirectedGraph:
    g = DirectedGraph()
    g.add_edge(1, 1)
    return g


def make_two_components() -> DirectedGraph:
    """Two separate components; one cyclic, one not."""
    g = DirectedGraph()
    for u, v in [(0, 1), (1, 2), (2, 0)]:   # cycle
        g.add_edge(u, v)
    for u, v in [(3, 4), (4, 5)]:             # chain (no cycle)
        g.add_edge(u, v)
    return g


# ═══════════════════════════════════════════════════════════════════════════════
# 1. Vertex & Edge Management
# ═══════════════════════════════════════════════════════════════════════════════

class TestVertexEdgeManagement:

    def test_add_vertex(self):
        g = DirectedGraph()
        g.add_vertex("A")
        assert g.has_vertex("A")
        assert "A" in g.vertices

    def test_add_vertex_duplicate_is_noop(self):
        g = DirectedGraph()
        g.add_vertex("A")
        g.add_edge("A", "B")
        g.add_vertex("A")           # should not reset edges
        assert g.has_edge("A", "B")

    def test_add_edge_autocreates_vertices(self):
        g = DirectedGraph()
        g.add_edge(1, 2)
        assert g.has_vertex(1)
        assert g.has_vertex(2)

    def test_add_edge_directionality(self):
        g = DirectedGraph()
        g.add_edge("X", "Y")
        assert g.has_edge("X", "Y")
        assert not g.has_edge("Y", "X")

    def test_remove_vertex(self):
        g = DirectedGraph()
        g.add_edge(1, 2)
        g.add_edge(3, 1)
        g.remove_vertex(1)
        assert not g.has_vertex(1)
        # incoming edge (3→1) must also be gone
        assert not g.has_edge(3, 1)

    def test_remove_vertex_missing_raises(self):
        g = DirectedGraph()
        with pytest.raises(ValueError):
            g.remove_vertex("ghost")

    def test_remove_edge(self):
        g = DirectedGraph()
        g.add_edge(1, 2)
        g.remove_edge(1, 2)
        assert not g.has_edge(1, 2)
        assert g.has_vertex(1) and g.has_vertex(2)  # vertices remain

    def test_remove_edge_missing_raises(self):
        g = DirectedGraph()
        g.add_vertex(1)
        g.add_vertex(2)
        with pytest.raises(ValueError):
            g.remove_edge(1, 2)

    def test_get_neighbors(self):
        g = DirectedGraph()
        g.add_edge(1, 2)
        g.add_edge(1, 3)
        assert set(g.get_neighbors(1)) == {2, 3}

    def test_get_neighbors_missing_raises(self):
        g = DirectedGraph()
        with pytest.raises(ValueError):
            g.get_neighbors(99)

    def test_edges_property(self):
        g = make_dag()
        assert len(g.edges) == 6

    def test_vertices_property(self):
        g = make_dag()
        assert set(g.vertices) == {0, 1, 2, 3, 4, 5}


# ═══════════════════════════════════════════════════════════════════════════════
# 2. Cycle Detection – has_cycle()
# ═══════════════════════════════════════════════════════════════════════════════

class TestHasCycle:

    def test_empty_graph_no_cycle(self):
        assert not DirectedGraph().has_cycle()

    def test_single_vertex_no_cycle(self):
        g = DirectedGraph()
        g.add_vertex(1)
        assert not g.has_cycle()

    def test_dag_no_cycle(self):
        assert not make_dag().has_cycle()

    def test_simple_cycle(self):
        assert make_cyclic().has_cycle()

    def test_self_loop_is_cycle(self):
        assert make_self_loop().has_cycle()

    def test_two_node_cycle(self):
        g = DirectedGraph()
        g.add_edge(1, 2)
        g.add_edge(2, 1)
        assert g.has_cycle()

    def test_chain_no_cycle(self):
        g = DirectedGraph()
        for i in range(5):
            g.add_edge(i, i + 1)
        assert not g.has_cycle()

    def test_two_components_one_cyclic(self):
        assert make_two_components().has_cycle()

    def test_removing_edge_breaks_cycle(self):
        g = make_cyclic()
        assert g.has_cycle()
        g.remove_edge(2, 0)          # break 0→1→2→0
        assert not g.has_cycle()

    def test_large_cycle(self):
        """100-node cycle."""
        g = DirectedGraph()
        n = 100
        for i in range(n):
            g.add_edge(i, (i + 1) % n)
        assert g.has_cycle()

    def test_diamond_dag_no_cycle(self):
        """A→B, A→C, B→D, C→D — diamond shape, no cycle."""
        g = DirectedGraph()
        for u, v in [("A", "B"), ("A", "C"), ("B", "D"), ("C", "D")]:
            g.add_edge(u, v)
        assert not g.has_cycle()

    def test_convergent_paths_with_cycle(self):
        """A→B→C→A and D→B (D is extra but doesn't form a cycle)."""
        g = DirectedGraph()
        for u, v in [("A", "B"), ("B", "C"), ("C", "A"), ("D", "B")]:
            g.add_edge(u, v)
        assert g.has_cycle()


# ═══════════════════════════════════════════════════════════════════════════════
# 3. find_cycle_path()
# ═══════════════════════════════════════════════════════════════════════════════

class TestFindCyclePath:

    def _validate_cycle(self, g: DirectedGraph, cycle: list) -> None:
        """Assert that *cycle* is a valid directed cycle in *g*."""
        assert len(cycle) >= 2
        assert cycle[0] == cycle[-1], "First and last vertex must be identical"
        for i in range(len(cycle) - 1):
            assert g.has_edge(cycle[i], cycle[i + 1]), (
                f"Edge {cycle[i]} → {cycle[i+1]} missing in graph"
            )

    def test_dag_returns_none(self):
        assert make_dag().find_cycle_path() is None

    def test_empty_returns_none(self):
        assert DirectedGraph().find_cycle_path() is None

    def test_simple_cycle_path_is_valid(self):
        g = make_cyclic()
        cycle = g.find_cycle_path()
        assert cycle is not None
        self._validate_cycle(g, cycle)

    def test_self_loop_path(self):
        g = make_self_loop()
        cycle = g.find_cycle_path()
        assert cycle is not None
        self._validate_cycle(g, cycle)

    def test_two_node_cycle_path(self):
        g = DirectedGraph()
        g.add_edge("A", "B")
        g.add_edge("B", "A")
        cycle = g.find_cycle_path()
        assert cycle is not None
        self._validate_cycle(g, cycle)

    def test_cycle_in_second_component(self):
        g = make_two_components()
        cycle = g.find_cycle_path()
        assert cycle is not None
        self._validate_cycle(g, cycle)


# ═══════════════════════════════════════════════════════════════════════════════
# 4. find_all_cycles()
# ═══════════════════════════════════════════════════════════════════════════════

class TestFindAllCycles:

    def test_dag_returns_empty(self):
        assert make_dag().find_all_cycles() == []

    def test_single_cycle(self):
        g = make_cyclic()
        cycles = g.find_all_cycles()
        assert len(cycles) >= 1

    def test_two_independent_cycles(self):
        """0→1→0  and  2→3→4→2  — two distinct cycles."""
        g = DirectedGraph()
        for u, v in [(0, 1), (1, 0), (2, 3), (3, 4), (4, 2)]:
            g.add_edge(u, v)
        cycles = g.find_all_cycles()
        assert len(cycles) >= 2

    def test_all_cycles_are_valid(self):
        g = make_two_components()
        for cycle in g.find_all_cycles():
            assert cycle[0] == cycle[-1]
            for i in range(len(cycle) - 1):
                assert g.has_edge(cycle[i], cycle[i + 1])


# ═══════════════════════════════════════════════════════════════════════════════
# 5. Topological Sort
# ═══════════════════════════════════════════════════════════════════════════════

class TestTopologicalSort:

    def _valid_topo_order(self, g: DirectedGraph, order: list) -> bool:
        """Return True if every edge u→v has u before v in *order*."""
        position = {v: i for i, v in enumerate(order)}
        return all(position[u] < position[v] for u, v in g.edges)

    def test_dag_produces_valid_order(self):
        g = make_dag()
        order = g.topological_sort()
        assert set(order) == set(g.vertices)
        assert self._valid_topo_order(g, order)

    def test_linear_chain(self):
        g = DirectedGraph()
        for i in range(5):
            g.add_edge(i, i + 1)
        order = g.topological_sort()
        assert order == [0, 1, 2, 3, 4, 5]

    def test_cyclic_raises(self):
        with pytest.raises(ValueError, match="cycle"):
            make_cyclic().topological_sort()

    def test_single_vertex(self):
        g = DirectedGraph()
        g.add_vertex(42)
        assert g.topological_sort() == [42]

    def test_empty_graph(self):
        assert DirectedGraph().topological_sort() == []


# ═══════════════════════════════════════════════════════════════════════════════
# 6. Reachability
# ═══════════════════════════════════════════════════════════════════════════════

class TestReachability:

    def test_direct_edge(self):
        g = DirectedGraph()
        g.add_edge(1, 2)
        assert g.is_reachable(1, 2)

    def test_transitive_reach(self):
        g = make_dag()
        assert g.is_reachable(5, 1)   # 5→2→3→1

    def test_no_path(self):
        g = DirectedGraph()
        g.add_edge(1, 2)
        assert not g.is_reachable(2, 1)

    def test_self_reach(self):
        g = DirectedGraph()
        g.add_vertex(1)
        # A node is not reachable from itself unless there is a cycle
        assert not g.is_reachable(1, 1)

    def test_self_reach_via_cycle(self):
        g = make_cyclic()
        assert g.is_reachable(0, 0)   # 0→1→2→0

    def test_missing_vertex_returns_false(self):
        g = DirectedGraph()
        assert not g.is_reachable(1, 99)


# ═══════════════════════════════════════════════════════════════════════════════
# 7. String vertex keys
# ═══════════════════════════════════════════════════════════════════════════════

class TestStringVertices:

    def test_string_cycle(self):
        g = DirectedGraph()
        g.add_edge("cat", "dog")
        g.add_edge("dog", "fish")
        g.add_edge("fish", "cat")
        assert g.has_cycle()

    def test_string_dag(self):
        g = DirectedGraph()
        g.add_edge("A", "B")
        g.add_edge("B", "C")
        assert not g.has_cycle()
        order = g.topological_sort()
        assert order.index("A") < order.index("B") < order.index("C")


# ═══════════════════════════════════════════════════════════════════════════════
# 8. repr / display (smoke tests)
# ═══════════════════════════════════════════════════════════════════════════════

class TestDisplayRepr:

    def test_repr_dag(self):
        r = repr(make_dag())
        assert "has_cycle=False" in r

    def test_repr_cyclic(self):
        r = repr(make_cyclic())
        assert "has_cycle=True" in r

    def test_display_runs_without_error(self, capsys):
        make_dag().display()
        captured = capsys.readouterr()
        assert "Directed Graph" in captured.out

    def test_display_empty(self, capsys):
        DirectedGraph().display()
        captured = capsys.readouterr()
        assert "empty" in captured.out


# ═══════════════════════════════════════════════════════════════════════════════
# Main – run directly without pytest
# ═══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    import sys

    # ── Visual demo ────────────────────────────────────────────────────────────
    print("\n" + "━" * 50)
    print("  DEMO 1 – DAG (no cycle)")
    print("━" * 50)
    dag = make_dag()
    dag.display()
    print("Topological order:", dag.topological_sort())

    print("\n" + "━" * 50)
    print("  DEMO 2 – Cyclic graph  0→1→2→0")
    print("━" * 50)
    cyc = make_cyclic()
    cyc.display()
    print("Cycle path      :", cyc.find_cycle_path())
    print("All cycles      :", cyc.find_all_cycles())

    print("\n" + "━" * 50)
    print("  DEMO 3 – Self-loop  1→1")
    print("━" * 50)
    sl = make_self_loop()
    sl.display()
    print("Cycle path      :", sl.find_cycle_path())

    print("\n" + "━" * 50)
    print("  DEMO 4 – Two components (one cyclic)")
    print("━" * 50)
    tc = make_two_components()
    tc.display()
    print("All cycles      :", tc.find_all_cycles())

    print("\n" + "━" * 50)
    print("  Running pytest …")
    print("━" * 50)
    sys.exit(pytest.main([__file__, "-v"]))
