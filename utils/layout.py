"""Topology-aware graph layout dispatch."""

from typing import Any

import dwave_networkx as dnx
import networkx as nx

# Maps topology name to its dwave-networkx layout function.
_TOPOLOGY_DISPATCH: dict[str, Any] = {
    "chimera": dnx.chimera_layout,
    "pegasus": dnx.pegasus_layout,
    "zephyr": dnx.zephyr_layout,
}

# Families where the hub (node 0) sits at the center with leaves on a ring.
_HUB_AND_RING_FAMILIES = {"wheel", "star", "friendship"}


def topology_layout(
    graph: nx.Graph,
    topology_name: str | None = None,
    graph_family: str | None = None,
    scale: float = 250.0,
) -> dict[Any, tuple[float, float]]:
    """Compute node positions for a graph.

    For known D-Wave topologies, uses the corresponding dwave-networkx layout
    function to reflect the actual hardware geometry. For source graphs,
    picks a layout based on the graph family when known, falling back to
    ``nx.kamada_kawai_layout``.

    Parameters
    ----------
    graph : nx.Graph
        The graph to lay out.
    topology_name : str or None
        One of ``"chimera"``, ``"pegasus"``, ``"zephyr"``, or None.
    graph_family : str or None
        Source graph family name (e.g. ``"grid"``, ``"prism"``).
        Used to select a specialized layout for known families.
    scale : float
        Scale factor for the layout coordinates.

    Returns
    -------
    dict
        Mapping of node -> (x, y) coordinates.
    """
    # D-Wave topologies.
    layout_fn = _TOPOLOGY_DISPATCH.get(topology_name or "")
    if layout_fn is not None:
        raw_pos = layout_fn(graph)
        return {
            node: (float(xy[0]) * scale, float(xy[1]) * scale)
            for node, xy in raw_pos.items()
        }

    # Source graph families with known structure.
    if graph_family:
        raw_pos = _family_layout(graph, graph_family, scale)
        if raw_pos is not None:
            return raw_pos

    # Fallback.
    raw_pos = nx.kamada_kawai_layout(graph, scale=scale)
    return _to_pos(raw_pos)


def _family_layout(
    graph: nx.Graph,
    family: str,
    scale: float,
) -> dict[Any, tuple[float, float]] | None:
    """Return a specialized layout for known graph families, or None."""

    if family == "cycle":
        return _to_pos(nx.circular_layout(graph, scale=scale))

    if family in _HUB_AND_RING_FAMILIES:
        # Hub (node 0) at center, all other nodes on a ring.
        nodes = sorted(graph.nodes())
        ring = [node for node in nodes if node != 0]
        return _to_pos(nx.shell_layout(graph, nlist=[[0], ring], scale=scale))

    if family == "prism":
        # circular_ladder_graph(n): nodes 0..n-1 and n..2n-1 are two rings.
        half = len(graph) // 2
        inner_ring = list(range(half))
        outer_ring = list(range(half, len(graph)))
        return _to_pos(nx.shell_layout(graph, nlist=[inner_ring, outer_ring], scale=scale))

    if family == "gear":
        # Hub=0 connects to intermediate nodes, which connect to outer ring.
        nodes = sorted(graph.nodes())
        intermediates = sorted(graph.neighbors(0))
        outer_ring = [node for node in nodes if node != 0 and node not in intermediates]
        return _to_pos(nx.shell_layout(graph, nlist=[[0], intermediates, outer_ring], scale=scale))

    if family == "grid":
        return _grid_layout(graph, scale)

    if family == "balanced_tree":
        # Use multipartite_layout with BFS depth as the layer key.
        depth_map = nx.shortest_path_length(graph, 0)
        nx.set_node_attributes(graph, depth_map, "subset")
        return _to_pos(nx.multipartite_layout(graph, subset_key="subset", scale=scale))

    return None


def _to_pos(raw_pos: dict) -> dict[Any, tuple[float, float]]:
    """Convert numpy arrays from layout functions to plain tuples."""
    return {node: (float(xy[0]), float(xy[1])) for node, xy in raw_pos.items()}


def _grid_layout(
    graph: nx.Graph,
    scale: float,
) -> dict[Any, tuple[float, float]]:
    """Place grid graph nodes in a regular grid."""
    nodes = sorted(graph.nodes())
    pos = {}
    for node in nodes:
        if isinstance(node, tuple) and len(node) == 2:
            row, col = node
            pos[node] = (float(col) * scale / 3, float(-row) * scale / 3)
        else:
            raw_pos = nx.kamada_kawai_layout(graph, scale=scale)
            return _to_pos(raw_pos)
    return pos
