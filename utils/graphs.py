"""Graph builders and family definitions."""

import dwave_networkx as dnx
import networkx as nx


def build_topology(name: str, size: int) -> nx.Graph:
    """Build a D-Wave hardware topology graph.

    Parameters
    ----------
    name : str
        Topology name: ``"chimera"``, ``"pegasus"``, or ``"zephyr"``.
    size : int
        Size parameter passed to the dwave-networkx generator.
    """
    if name == "chimera":
        return dnx.chimera_graph(size)
    if name == "pegasus":
        return dnx.pegasus_graph(size)
    if name == "zephyr":
        return dnx.zephyr_graph(size)
    raise ValueError(f"unknown topology: {name!r}")


# (label, needs_second_param, param1_label, param2_label)
GRAPH_FAMILIES: dict[str, tuple[str, bool, str, str]] = {
    "complete": ("Complete K_n", False, "nodes", ""),
    "cycle": ("Cycle C_n", False, "nodes", ""),
    "path": ("Path P_n", False, "nodes", ""),
    "wheel": ("Wheel W_n", False, "nodes (incl. hub)", ""),
    "star": ("Star S_n", False, "leaves", ""),
    "complete_bipartite": ("Complete Bipartite K_{n,m}", True, "partition 1", "partition 2"),
    "grid": ("Grid G_{n,m}", True, "rows", "columns"),
    "ladder": ("Ladder L_n", False, "rungs", ""),
    "gear": ("Gear G_n", False, "spokes", ""),
    "prism": ("Prism P_n", False, "sides", ""),
    "friendship": ("Friendship F_n", False, "triangles", ""),
    "barbell": ("Barbell B_{n,m}", True, "clique size", "path length"),
    "empty": ("Empty E_n", False, "nodes", ""),
    "random_tree": ("Random Tree T_n", False, "nodes", ""),
    "balanced_tree": ("Balanced Tree B_{r,h}", True, "branching factor", "height"),
    "kneser": ("Kneser K_{n,k}", True, "n", "k"),
    "k_regular": ("k-Regular R_{k,n}", True, "degree k", "nodes"),
}


def build_source(family: str, param1: int, param2: int = 0) -> tuple[nx.Graph, str]:
    """Build a source graph from a family name and parameters.

    Returns (graph, description) tuple.
    """
    if family == "complete":
        return nx.complete_graph(param1), f"K_{param1}"
    if family == "cycle":
        return nx.cycle_graph(param1), f"C_{param1}"
    if family == "path":
        return nx.path_graph(param1), f"P_{param1}"
    if family == "wheel":
        return nx.wheel_graph(param1), f"W_{param1}"
    if family == "star":
        return nx.star_graph(param1), f"S_{param1}"
    if family == "complete_bipartite":
        partition2 = param2 or param1
        return nx.complete_bipartite_graph(param1, partition2), f"K_{{{param1},{partition2}}}"
    if family == "grid":
        cols = param2 or param1
        return nx.grid_2d_graph(param1, cols), f"Grid({param1},{cols})"
    if family == "ladder":
        return nx.ladder_graph(param1), f"Ladder({param1})"
    if family == "gear":
        gear = nx.Graph()
        hub = 0
        outer = list(range(1, param1))
        for i, node in enumerate(outer):
            gear.add_edge(hub, param1 + i)
            gear.add_edge(param1 + i, node)
            gear.add_edge(node, outer[(i + 1) % len(outer)])
        return gear, f"Gear({param1})"
    if family == "prism":
        return nx.circular_ladder_graph(param1), f"Prism({param1})"
    if family == "friendship":
        graph: nx.Graph = nx.Graph()
        for i in range(param1):
            graph.add_edges_from([
                (0, 2 * i + 1),
                (0, 2 * i + 2),
                (2 * i + 1, 2 * i + 2),
            ])
        return graph, f"Friendship({param1})"
    if family == "barbell":
        return nx.barbell_graph(param1, param2), f"Barbell({param1},{param2})"
    if family == "empty":
        return nx.empty_graph(param1), f"E_{param1}"
    if family == "random_tree":
        return nx.random_labeled_tree(param1), f"RandomTree({param1})"
    if family == "balanced_tree":
        height = param2 if param2 else 2
        return nx.balanced_tree(param1, height), f"BalancedTree({param1},{height})"
    if family == "kneser":
        subset_size = param2 or 1
        if subset_size >= param1:
            raise ValueError(f"Kneser K(n,k) requires k < n, got n={param1}, k={subset_size}")
        return nx.kneser_graph(param1, subset_size), f"Kneser({param1},{subset_size})"
    if family == "k_regular":
        num_nodes = param2 if param2 else 10
        if param1 >= num_nodes:
            raise ValueError(f"k-Regular requires k < n, got k={param1}, n={num_nodes}")
        if param1 * num_nodes % 2 != 0:
            raise ValueError(f"k-Regular requires k*n even, got k={param1}, n={num_nodes}")
        return nx.random_regular_graph(param1, num_nodes), f"Regular({param1},{num_nodes})"
    raise ValueError(f"unknown family: {family!r}")


def random_connected_er_graph(node_count: int, edge_prob: float, seed: int) -> nx.Graph:
    """Generate a random connected Erdos-Renyi G(n, p) graph.

    Retries with incremented seed until the result is connected.
    Raises RuntimeError after 100 attempts.
    """
    for attempt in range(100):
        graph = nx.gnp_random_graph(node_count, edge_prob, seed=seed + attempt)
        if nx.is_connected(graph):
            return graph
    raise RuntimeError(
        f"Could not generate a connected ER graph with n={node_count}, p={edge_prob} "
        f"after 100 attempts"
    )


def random_ba_graph(node_count: int, edges_per_node: int, seed: int) -> nx.Graph:
    """Generate a random Barabasi-Albert preferential-attachment graph B(n, m).

    B(n, m) is always connected for m >= 1, so no retry is needed.
    """
    if edges_per_node < 1 or edges_per_node >= node_count:
        raise ValueError(
            f"BA graph requires 1 <= m < n, got n={node_count}, m={edges_per_node}"
        )
    return nx.barabasi_albert_graph(node_count, edges_per_node, seed=seed)
