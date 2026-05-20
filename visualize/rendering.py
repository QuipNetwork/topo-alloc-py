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


def source_graph_vis_json(
    graph: Any,
    positions: dict[Any, tuple[float, float]],
    palette: list[str] | None = None,
    uniform_color: str | None = None,
    embedding: dict[Any, set[Any]] | None = None,
) -> tuple[str, str]:
    """Build vis-network JSON for the source graph H.

    When *uniform_color* is set, all nodes use that color (used for the
    "Load Graph" preview).  When None, each node gets a color from the
    palette to match its chain in the embedding panel.

    When *embedding* is provided, click details include chain size and
    chain qubits for each node.
    """
    colors = palette or PALETTE
    h_nodes = list(graph.nodes())

    nodes = []
    for idx, node in enumerate(h_nodes):
        if node not in positions:
            continue
        pos_x, pos_y = positions[node]
        node_color = uniform_color if uniform_color else colors[idx % len(colors)]
        degree = graph.degree(node)
        info = f"<b>H node {node}</b> &nbsp; Degree: {degree}"
        if embedding and node in embedding:
            chain = embedding[node]
            chain_str = ", ".join(str(qubit) for qubit in sorted(chain, key=str))
            info += f" &nbsp; Chain size: <b>{len(chain)}</b> &nbsp; Chain: {{{chain_str}}}"
        nodes.append({
            "id": _node_id(node),
            "label": str(node),
            "info": info,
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
    """Build vis-network JSON showing the full topology with the embedding overlaid.

    All qubits in the topology are shown:
    - Used qubits are colored by their H vertex (square shape, bold label).
    - Unused qubits are shown in light gray with their number (small dot).

    All couplers in the topology are shown:
    - Intra-chain couplers: solid, colored, thick -- connects qubits within
      the same chain.
    - Inter-chain couplers: dashed, colored -- connects qubits from different
      chains (covers an H edge).
    - Unused couplers: thin light gray -- part of the topology but not used
      by the embedding.

    Parameters
    ----------
    graph : nx.Graph
        The full target hardware graph G.
    positions : dict
        Node positions for all G nodes (from ``topology_layout``).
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

    used_nodes = set(g_to_h)

    # Pre-compute chain info for click details.
    chain_members: dict[Any, str] = {}
    chain_len: dict[Any, int] = {}
    for h_node in h_nodes:
        chain = embedding[h_node]
        chain_len[h_node] = len(chain)
        chain_members[h_node] = ", ".join(str(qubit) for qubit in sorted(chain, key=str))

    # Build nodes -- all qubits in the topology.
    nodes = []
    for g_node in sorted(graph.nodes(), key=str):
        if g_node not in positions:
            continue
        pos_x, pos_y = positions[g_node]
        if g_node in used_nodes:
            h_node = g_to_h[g_node]
            info = (
                f"<b>Qubit {g_node}</b> &nbsp; "
                f"H node: <b>{h_node}</b> &nbsp; "
                f"Chain size: <b>{chain_len[h_node]}</b> &nbsp; "
                f"Chain: {{{chain_members[h_node]}}}"
            )
            nodes.append({
                "id": _node_id(g_node),
                "label": str(g_node),
                "info": info,
                "x": pos_x,
                "y": pos_y,
                "color": g_to_color[g_node],
                "shape": "box",
                "size": 12,
                "font": {"color": "#ffffff", "size": 12},
                "physics": False,
            })
        else:
            nodes.append({
                "id": _node_id(g_node),
                "label": str(g_node),
                "info": f"<b>Qubit {g_node}</b> &nbsp; Unused",
                "x": pos_x,
                "y": pos_y,
                "color": "#e0e0e0",
                "shape": "dot",
                "size": 6,
                "font": {"color": "#bdbdbd", "size": 8},
                "physics": False,
            })

    # Build edges -- all couplers in the topology.
    edges = []
    edge_id = 0
    for edge_source, edge_target in graph.edges():
        source_used = edge_source in used_nodes
        target_used = edge_target in used_nodes

        if source_used and target_used:
            same_chain = g_to_h[edge_source] == g_to_h[edge_target]
            if same_chain:
                # Intra-chain coupler: solid, colored, thick.
                edges.append({
                    "id": edge_id,
                    "from": _node_id(edge_source),
                    "to": _node_id(edge_target),
                    "color": g_to_color[edge_source],
                    "width": 3,
                })
            else:
                # Inter-chain coupler: dashed, colored.
                edges.append({
                    "id": edge_id,
                    "from": _node_id(edge_source),
                    "to": _node_id(edge_target),
                    "color": "#666666",
                    "dashes": True,
                    "width": 2,
                })
        else:
            # Unused coupler: thin gray.
            edges.append({
                "id": edge_id,
                "from": _node_id(edge_source),
                "to": _node_id(edge_target),
                "color": "#eeeeee",
                "width": 0.5,
            })
        edge_id += 1

    return json.dumps(nodes), json.dumps(edges)


def step_embedding_vis_json(
    graph: Any,
    positions: dict[Any, tuple[float, float]],
    embedding: dict[Any, set[Any]],
    palette: list[str] | None = None,
) -> tuple[str, str]:
    """Build vis-network JSON for a step-through snapshot.

    Like ``embedding_vis_json`` but handles overlapping chains -- a G node
    can appear in multiple chains during the conflict phase. Nodes in
    multiple chains get a red border to indicate overlap.
    """
    colors = palette or PALETTE
    h_nodes = list(embedding.keys())

    # Map G node -> list of H nodes (can be multiple during conflict).
    g_to_h_list: dict[Any, list[Any]] = {}
    g_to_color: dict[Any, str] = {}
    for idx, h_node in enumerate(h_nodes):
        node_color = colors[idx % len(colors)]
        for g_node in embedding[h_node]:
            if g_node not in g_to_h_list:
                g_to_h_list[g_node] = []
                g_to_color[g_node] = node_color
            g_to_h_list[g_node].append(h_node)

    used_nodes = set(g_to_h_list)

    # Build nodes.
    nodes = []
    for g_node in sorted(graph.nodes(), key=str):
        if g_node not in positions:
            continue
        pos_x, pos_y = positions[g_node]
        if g_node in used_nodes:
            h_list = g_to_h_list[g_node]
            overlapping = len(h_list) > 1
            node_color = (
                {"background": g_to_color[g_node], "border": "#c62828"}
                if overlapping else g_to_color[g_node]
            )
            info = f"<b>Qubit {g_node}</b>"
            if overlapping:
                info += f" &nbsp; <b style='color:#c62828'>OVERLAP ({len(h_list)} chains)</b>"
                info += f" &nbsp; H nodes: {h_list}"
            else:
                info += f" &nbsp; H node: <b>{h_list[0]}</b>"
            nodes.append({
                "id": _node_id(g_node),
                "label": str(g_node),
                "info": info,
                "x": pos_x,
                "y": pos_y,
                "color": node_color,
                "shape": "box",
                "size": 12,
                "borderWidth": 3 if overlapping else 1,
                "font": {"color": "#ffffff", "size": 12},
                "physics": False,
            })
        else:
            nodes.append({
                "id": _node_id(g_node),
                "label": str(g_node),
                "info": f"<b>Qubit {g_node}</b> &nbsp; Unused",
                "x": pos_x,
                "y": pos_y,
                "color": "#e0e0e0",
                "shape": "dot",
                "size": 6,
                "font": {"color": "#bdbdbd", "size": 8},
                "physics": False,
            })

    # Build edges.
    edges = []
    edge_id = 0
    for edge_source, edge_target in graph.edges():
        source_used = edge_source in used_nodes
        target_used = edge_target in used_nodes

        if source_used and target_used:
            # Check if any common H node (same chain).
            source_h = set(g_to_h_list[edge_source])
            target_h = set(g_to_h_list[edge_target])
            common = source_h & target_h
            if common:
                edges.append({
                    "id": edge_id,
                    "from": _node_id(edge_source),
                    "to": _node_id(edge_target),
                    "color": g_to_color[edge_source],
                    "width": 3,
                })
            else:
                edges.append({
                    "id": edge_id,
                    "from": _node_id(edge_source),
                    "to": _node_id(edge_target),
                    "color": "#666666",
                    "dashes": True,
                    "width": 2,
                })
        else:
            edges.append({
                "id": edge_id,
                "from": _node_id(edge_source),
                "to": _node_id(edge_target),
                "color": "#eeeeee",
                "width": 0.5,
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
