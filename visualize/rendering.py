"""Vis-network JSON conversion and shared palette."""

import json
from typing import Any

# Palette for colouring chains (cycles for large H).
PALETTE = [
    "#e6194b",  # red
    "#3cb44b",  # green
    "#4363d8",  # blue
    "#f58231",  # orange
    "#911eb4",  # purple
    "#42d4f4",  # cyan
    "#f032e6",  # magenta
    "#bfef45",  # lime
    "#fabed4",  # pink
    "#469990",  # teal
    "#dcbeff",  # lavender
    "#9a6324",  # brown
    "#800000",  # maroon
    "#aaffc3",  # mint
    "#808000",  # olive
]


def vis_data_json(
    positions: dict[Any, tuple[float, float]],
    color: str | None = None,
    node_colors: dict[Any, str] | None = None,
    node_shape: str = "dot",
) -> tuple[str, str]:
    """Convert node positions to vis-network JSON arrays.

    Parameters
    ----------
    positions : dict
        Mapping of node -> (x, y) from a layout function.
    color : str or None
        Uniform color for all nodes. Overridden by *node_colors*.
    node_colors : dict or None
        Per-node color mapping. Takes precedence over *color*.
    node_shape : str
        Vis-network node shape (``"dot"``, ``"square"``, etc.).

    Returns
    -------
    (nodes_json, edges_json)
        JSON strings for vis-network DataSet constructors.
    """
    nodes = []
    for node, (pos_x, pos_y) in positions.items():
        entry: dict[str, Any] = {
            "id": _node_id(node),
            "label": str(node),
            "x": pos_x,
            "y": pos_y,
            "shape": node_shape,
            "physics": False,
        }
        if node_colors and node in node_colors:
            entry["color"] = node_colors[node]
        elif color:
            entry["color"] = color
        nodes.append(entry)
    return json.dumps(nodes), "[]"


def source_graph_vis_json(
    graph: Any,
    positions: dict[Any, tuple[float, float]],
    palette: list[str] | None = None,
    uniform_color: str | None = None,
) -> tuple[str, str]:
    """Build vis-network JSON for the source graph H.

    When *uniform_color* is set, all nodes use that color (used for the
    "Load Graph" preview).  When None, each node gets a color from the
    palette to match its chain in the embedding panel.
    """
    colors = palette or PALETTE
    h_nodes = list(graph.nodes())

    nodes = []
    for idx, node in enumerate(h_nodes):
        if node not in positions:
            continue
        pos_x, pos_y = positions[node]
        node_color = uniform_color if uniform_color else colors[idx % len(colors)]
        nodes.append({
            "id": _node_id(node),
            "label": str(node),
            "x": pos_x,
            "y": pos_y,
            "color": node_color,
            "shape": "circle",
            "physics": False,
        })

    edges = []
    edge_id = 0
    for source_node, target_node in graph.edges():
        edges.append({
            "id": edge_id,
            "from": _node_id(source_node),
            "to": _node_id(target_node),
        })
        edge_id += 1

    return json.dumps(nodes), json.dumps(edges)


def embedding_vis_json(
    graph: Any,
    positions: dict[Any, tuple[float, float]],
    embedding: dict[Any, set[Any]],
    palette: list[str] | None = None,
) -> tuple[str, str]:
    """Build vis-network JSON for an embedding result.

    Nodes are colored by which H vertex they belong to. Intra-chain edges
    are solid, inter-chain edges are dashed gray.

    Parameters
    ----------
    graph : nx.Graph
        The target hardware graph G.
    positions : dict
        Node positions for G (from ``topology_layout``).
    embedding : dict
        Mapping of H node -> set of G nodes.
    palette : list[str] or None
        Color palette. Defaults to ``PALETTE``.

    Returns
    -------
    (nodes_json, edges_json)
        JSON strings for vis-network DataSet constructors.
    """
    colors = palette or PALETTE
    h_nodes = list(embedding.keys())

    # Map G node -> H node and color.
    g_to_h: dict[Any, Any] = {}
    g_to_color: dict[Any, str] = {}
    for idx, h_node in enumerate(h_nodes):
        node_color = colors[idx % len(colors)]
        for g_node in embedding[h_node]:
            g_to_h[g_node] = h_node
            g_to_color[g_node] = node_color

    # Build nodes (only used G nodes).
    used_nodes = set(g_to_h)
    nodes = []
    for g_node in sorted(used_nodes, key=str):
        if g_node not in positions:
            continue
        pos_x, pos_y = positions[g_node]
        nodes.append({
            "id": _node_id(g_node),
            "label": str(g_node),
            "x": pos_x,
            "y": pos_y,
            "color": g_to_color[g_node],
            "shape": "box",
            "physics": False,
        })

    # Build edges (only between used nodes).
    edges = []
    edge_id = 0
    for edge_source, edge_target in graph.edges():
        if edge_source not in used_nodes or edge_target not in used_nodes:
            continue
        same_chain = g_to_h.get(edge_source) == g_to_h.get(edge_target)
        edges.append({
            "id": edge_id,
            "from": _node_id(edge_source),
            "to": _node_id(edge_target),
            "color": g_to_color[edge_source] if same_chain else "#cccccc",
            "dashes": not same_chain,
            "width": 2 if same_chain else 1,
        })
        edge_id += 1

    return json.dumps(nodes), json.dumps(edges)


def _node_id(node: Any) -> str | int:
    """Convert a node to a vis-network compatible ID.

    Tuples (e.g. from grid graphs) are serialized as strings.
    """
    if isinstance(node, tuple):
        return str(node)
    return node
