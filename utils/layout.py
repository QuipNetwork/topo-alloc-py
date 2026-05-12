"""Topology-aware graph layout dispatch."""

from typing import Any

import dwave_networkx as dnx
import networkx as nx

# Maps topology name to its dwave-networkx layout function.
_LAYOUT_DISPATCH: dict[str, Any] = {
    "chimera": dnx.chimera_layout,
    "pegasus": dnx.pegasus_layout,
    "zephyr": dnx.zephyr_layout,
}


def topology_layout(
    graph: nx.Graph,
    topology_name: str | None = None,
    scale: float = 250.0,
) -> dict[Any, tuple[float, float]]:
    """Compute node positions for a graph.

    For known D-Wave topologies, uses the corresponding dwave-networkx layout
    function to reflect the actual hardware geometry. Falls back to
    ``nx.spring_layout`` for other graphs or when *topology_name* is None.

    Parameters
    ----------
    graph : nx.Graph
        The graph to lay out.
    topology_name : str or None
        One of ``"chimera"``, ``"pegasus"``, ``"zephyr"``, or None.
    scale : float
        Scale factor for the layout coordinates.

    Returns
    -------
    dict
        Mapping of node -> (x, y) coordinates.
    """
    layout_fn = _LAYOUT_DISPATCH.get(topology_name or "")
    if layout_fn is not None:
        raw_pos = layout_fn(graph)
        return {
            node: (float(xy[0]) * scale, float(xy[1]) * scale)
            for node, xy in raw_pos.items()
        }

    raw_pos = nx.spring_layout(graph, seed=42, scale=scale)
    return {node: (float(xy[0]), float(xy[1])) for node, xy in raw_pos.items()}
