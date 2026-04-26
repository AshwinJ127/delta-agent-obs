"""
Dijkstra's Shortest Path Algorithm
===================================
Uses a min-heap priority queue (via heapq) for efficient node relaxation.

Time  Complexity : O((V + E) log V)  — V vertices, E edges
Space Complexity : O(V + E)          — adjacency list + dist/prev tables
"""

import heapq
from collections import defaultdict
from typing import Dict, List, Optional, Tuple


# ---------------------------------------------------------------------------
# Graph
# ---------------------------------------------------------------------------

class Graph:
    """Weighted, directed graph represented as an adjacency list."""

    def __init__(self, directed: bool = True):
        self.directed = directed
        # { node: [(neighbour, weight), ...] }
        self._adj: Dict[str | int, List[Tuple[str | int, float]]] = defaultdict(list)
        self._nodes: set = set()

    # ------------------------------------------------------------------
    # Construction helpers
    # ------------------------------------------------------------------

    def add_node(self, node) -> None:
        """Register a node (even if it has no edges)."""
        self._nodes.add(node)
        # ensure the adjacency entry exists
        _ = self._adj[node]

    def add_edge(self, u, v, weight: float) -> None:
        """Add a weighted edge u → v (and v → u for undirected graphs)."""
        if weight < 0:
            raise ValueError(
                f"Dijkstra requires non-negative weights; got {weight} for edge {u}→{v}."
            )
        self._nodes.update([u, v])
        self._adj[u].append((v, weight))
        if not self.directed:
            self._adj[v].append((u, weight))

    @property
    def nodes(self) -> set:
        return set(self._nodes)

    def neighbours(self, node) -> List[Tuple]:
        return self._adj[node]


# ---------------------------------------------------------------------------
# Dijkstra core
# ---------------------------------------------------------------------------

def dijkstra(
    graph: Graph,
    source,
) -> Tuple[Dict, Dict]:
    """
    Run Dijkstra's algorithm from *source* on *graph*.

    Returns
    -------
    dist : dict
        dist[v] = shortest-path distance from source to v.
        Unreachable nodes have dist[v] = float('inf').
    prev : dict
        prev[v] = the node that immediately precedes v on the shortest path
        from source.  prev[source] = None.
    """
    # --- initialisation ---------------------------------------------------
    dist: Dict = {node: float("inf") for node in graph.nodes}
    prev: Dict = {node: None for node in graph.nodes}

    if source not in dist:
        raise ValueError(f"Source node '{source}' is not in the graph.")

    dist[source] = 0

    # Min-heap entries: (tentative_distance, node)
    # We use "lazy deletion" — stale entries are simply skipped.
    heap: List[Tuple[float, any]] = [(0, source)]

    visited: set = set()

    # --- main loop --------------------------------------------------------
    while heap:
        current_dist, u = heapq.heappop(heap)

        # Skip stale heap entries
        if u in visited:
            continue
        visited.add(u)

        # Early exit: remaining nodes can only be farther away
        if current_dist == float("inf"):
            break

        # Relax edges
        for v, weight in graph.neighbours(u):
            if v in visited:
                continue
            new_dist = dist[u] + weight
            if new_dist < dist[v]:
                dist[v] = new_dist
                prev[v] = u
                heapq.heappush(heap, (new_dist, v))

    return dist, prev


# ---------------------------------------------------------------------------
# Path reconstruction
# ---------------------------------------------------------------------------

def reconstruct_path(prev: Dict, source, target) -> Optional[List]:
    """
    Reconstruct the shortest path from *source* to *target* using the
    predecessor map returned by :func:`dijkstra`.

    Returns
    -------
    list of nodes on the path (inclusive of source and target),
    or ``None`` if *target* is unreachable from *source*.
    """
    if prev.get(target, "MISSING") == "MISSING" and target != source:
        # target not in the graph at all
        return None

    path = []
    current = target
    while current is not None:
        path.append(current)
        current = prev[current]

    path.reverse()

    # If the path doesn't start at source the node was unreachable
    if path[0] != source:
        return None

    return path


# ---------------------------------------------------------------------------
# Convenience wrapper
# ---------------------------------------------------------------------------

def shortest_path(graph: Graph, source, target) -> Tuple[Optional[float], Optional[List]]:
    """
    High-level helper: return (distance, path) from *source* to *target*.

    Returns (inf, None) when no path exists.
    """
    dist, prev = dijkstra(graph, source)
    distance = dist.get(target, float("inf"))
    path = reconstruct_path(prev, source, target) if distance < float("inf") else None
    return distance, path
