"""
Directed Graph with Cycle Detection using DFS
==============================================
Node coloring strategy:
  WHITE (0) - Unvisited
  GRAY  (1) - Currently in the DFS recursion stack (ancestor on the current path)
  BLACK (2) - Fully processed (all descendants explored)

A back-edge (edge from a GRAY node to another GRAY node) indicates a cycle.
"""

from collections import defaultdict, deque
from typing import Any, Optional


# ── Node states ────────────────────────────────────────────────────────────────
WHITE = 0   # unvisited
GRAY  = 1   # on the current DFS path
BLACK = 2   # fully explored


class DirectedGraph:
    """Directed graph represented as an adjacency list."""

    # ── Construction ───────────────────────────────────────────────────────────
    def __init__(self):
        # adjacency list: vertex → set of neighbours it points TO
        self._adj: dict[Any, set] = defaultdict(set)

    # ── Vertex operations ──────────────────────────────────────────────────────
    def add_vertex(self, vertex: Any) -> None:
        """Add a vertex (no-op if it already exists)."""
        if vertex not in self._adj:
            self._adj[vertex] = set()

    def remove_vertex(self, vertex: Any) -> None:
        """Remove a vertex and every edge incident to it."""
        if vertex not in self._adj:
            raise ValueError(f"Vertex '{vertex}' does not exist.")
        del self._adj[vertex]
        # remove all incoming edges that pointed to this vertex
        for neighbours in self._adj.values():
            neighbours.discard(vertex)

    # ── Edge operations ────────────────────────────────────────────────────────
    def add_edge(self, src: Any, dst: Any) -> None:
        """Add a directed edge src → dst.  Auto-creates missing vertices."""
        self.add_vertex(src)
        self.add_vertex(dst)
        self._adj[src].add(dst)

    def remove_edge(self, src: Any, dst: Any) -> None:
        """Remove the directed edge src → dst."""
        if src not in self._adj or dst not in self._adj[src]:
            raise ValueError(f"Edge '{src}' → '{dst}' does not exist.")
        self._adj[src].discard(dst)

    # ── Basic queries ──────────────────────────────────────────────────────────
    @property
    def vertices(self) -> list:
        return list(self._adj.keys())

    @property
    def edges(self) -> list[tuple]:
        return [(u, v) for u, neighbours in self._adj.items() for v in neighbours]

    def get_neighbors(self, vertex: Any) -> list:
        """Return vertices reachable in one hop from *vertex*."""
        if vertex not in self._adj:
            raise ValueError(f"Vertex '{vertex}' does not exist.")
        return list(self._adj[vertex])

    def has_edge(self, src: Any, dst: Any) -> bool:
        return src in self._adj and dst in self._adj[src]

    def has_vertex(self, vertex: Any) -> bool:
        return vertex in self._adj

    # ── Cycle detection ────────────────────────────────────────────────────────
    def has_cycle(self) -> bool:
        """Return True if the graph contains at least one directed cycle."""
        color: dict[Any, int] = {v: WHITE for v in self._adj}

        def dfs(u: Any) -> bool:
            color[u] = GRAY
            for v in self._adj[u]:
                if color[v] == GRAY:          # back-edge → cycle found
                    return True
                if color[v] == WHITE and dfs(v):
                    return True
            color[u] = BLACK
            return False

        return any(dfs(v) for v in self._adj if color[v] == WHITE)

    # ── Cycle path finder ──────────────────────────────────────────────────────
    def find_cycle_path(self) -> Optional[list]:
        """
        Return one cycle as an ordered list of vertices  [a, b, c, a]
        where the first and last element are the same (the entry point of
        the back-edge).  Returns None when the graph is acyclic.
        """
        color: dict[Any, int] = {v: WHITE for v in self._adj}
        parent: dict[Any, Any] = {}
        cycle: list = []

        def dfs(u: Any) -> bool:
            color[u] = GRAY
            for v in self._adj[u]:
                if color[v] == GRAY:
                    # Reconstruct the cycle: trace back through `parent`
                    # until we reach v again.
                    path = [v, u]
                    node = u
                    while node != v:
                        node = parent[node]
                        path.append(node)
                    cycle.extend(reversed(path))
                    return True
                if color[v] == WHITE:
                    parent[v] = u
                    if dfs(v):
                        return True
            color[u] = BLACK
            return False

        for v in self._adj:
            if color[v] == WHITE and dfs(v):
                return cycle
        return None

    # ── All cycles ─────────────────────────────────────────────────────────────
    def find_all_cycles(self) -> list[list]:
        """
        Return every distinct elementary cycle in the graph using
        Johnson's algorithm (simplified version via DFS back-edge enumeration).

        Each cycle is represented as a list [v0, v1, …, v0].
        """
        all_cycles: list[list] = []
        color: dict[Any, int] = {v: WHITE for v in self._adj}
        path: list = []

        def dfs(u: Any) -> None:
            color[u] = GRAY
            path.append(u)
            for v in self._adj[u]:
                if color[v] == GRAY and v in path:
                    # Extract the cycle portion of the current path
                    idx = path.index(v)
                    cycle = path[idx:] + [v]
                    all_cycles.append(cycle)
                elif color[v] == WHITE:
                    dfs(v)
            path.pop()
            color[u] = BLACK

        for v in self._adj:
            if color[v] == WHITE:
                dfs(v)

        return all_cycles

    # ── Topological sort ───────────────────────────────────────────────────────
    def topological_sort(self) -> list:
        """
        Return a topological ordering of vertices (Kahn's algorithm).
        Raises ValueError if the graph contains a cycle.
        """
        in_degree: dict[Any, int] = {v: 0 for v in self._adj}
        for neighbours in self._adj.values():
            for v in neighbours:
                in_degree[v] += 1

        queue: deque = deque(v for v, d in in_degree.items() if d == 0)
        order: list = []

        while queue:
            u = queue.popleft()
            order.append(u)
            for v in sorted(self._adj[u], key=str):   # sorted for determinism
                in_degree[v] -= 1
                if in_degree[v] == 0:
                    queue.append(v)

        if len(order) != len(self._adj):
            raise ValueError(
                "Topological sort impossible: graph contains a cycle."
            )
        return order

    # ── Reachability ───────────────────────────────────────────────────────────
    def is_reachable(self, src: Any, dst: Any) -> bool:
        """Return True if *dst* is reachable from *src* via directed edges."""
        if src not in self._adj or dst not in self._adj:
            return False
        visited: set = set()
        stack: list = [src]
        while stack:
            node = stack.pop()
            if node == dst:
                return True
            if node not in visited:
                visited.add(node)
                stack.extend(self._adj[node])
        return False

    # ── Display ────────────────────────────────────────────────────────────────
    def display(self) -> None:
        """Pretty-print the adjacency list."""
        print("Directed Graph – Adjacency List")
        print("=" * 40)
        if not self._adj:
            print("  (empty graph)")
        for vertex in sorted(self._adj.keys(), key=str):
            neighbours = sorted(self._adj[vertex], key=str)
            arrow = "  →  " + ", ".join(map(str, neighbours)) if neighbours else "  (no outgoing edges)"
            print(f"  {vertex}{arrow}")
        print(f"\n  Vertices : {len(self._adj)}")
        print(f"  Edges    : {len(self.edges)}")
        cycle = self.find_cycle_path()
        if cycle:
            print(f"  Cycle     : {'  →  '.join(map(str, cycle))}")
        else:
            print("  Cycle     : None (DAG)")
        print("=" * 40)

    def __repr__(self) -> str:
        return (
            f"DirectedGraph(vertices={len(self._adj)}, "
            f"edges={len(self.edges)}, "
            f"has_cycle={self.has_cycle()})"
        )
