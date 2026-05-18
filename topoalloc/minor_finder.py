"""Minor embedding heuristic based on Cai, Macready, Roy 2014.

:math:`\\phi : V(H) \\to 2^{V(G)}` is a *model* of H in G when every
:math:`\\phi(u)` induces a connected subgraph of G, chains are pairwise
disjoint, and each H-edge :math:`(u, v)` is covered by some G-edge
between :math:`\\phi(u)` and :math:`\\phi(v)`.

Reference: https://arxiv.org/abs/1406.2741
"""

import heapq
import logging
import random
from collections import Counter
from collections.abc import Callable
from typing import Any

import networkx as nx

logger = logging.getLogger(__name__)

# Type alias: maps each H node to the set of G nodes forming its chain.
Embedding = dict[Any, set[Any]]


def embed(
    H: nx.Graph,
    G: nx.Graph,
    tries: int = 10,
    random_seed: int | None = None,
    max_no_improvement: int = 10,
    chainlength_patience: int = 10,
    on_pass: Callable[[dict[str, Any]], None] | None = None,
) -> Embedding | None:
    """Find a minor embedding of H into G using the CMR 2014 heuristic.

    Runs up to *tries* independent Gauss-Seidel refinement passes, each
    starting from a fresh random initialisation.  Returns the first valid
    embedding found, or ``None`` if all attempts fail.

    Parameters
    ----------
    H : nx.Graph
        Source graph to embed.
    G : nx.Graph
        Target hardware graph.
    tries : int
        Number of independent random restarts.
    random_seed : int or None
        Seed for the random number generator.  Pass an integer for
        reproducible results.
    max_no_improvement : int
        Conflict phase patience -- maximum number of consecutive passes
        that fail to reduce ``max_overlap`` before giving up on a restart.
    chainlength_patience : int
        Optimisation phase patience -- maximum number of consecutive passes
        that fail to reduce total chain size before accepting the current
        embedding.
    on_pass : callable or None
        Optional callback invoked after each Gauss-Seidel pass with a dict
        containing attempt, iteration, phase, max_overlap, total_size,
        valid, improved, and a deep copy of phi.  Used by the visualizer
        to capture intermediate states.

    Returns
    -------
    Embedding or None
        :math:`\\{u: \\phi(u)\\}` mapping each H node to its G chain, or
        ``None`` when no valid embedding was found.
    """
    if len(H) == 0:
        return {}

    if len(H) > len(G):
        logger.warning("embed: |H|=%d > |G|=%d, embedding impossible", len(H), len(G))
        return None

    rng = random.Random(random_seed)

    # beta = D (graph diameter) as in the paper.
    beta = float(nx.diameter(G))
    logger.info(
        "embed: |H|=%d |E(H)|=%d  |G|=%d beta=%.0f tries=%d",
        len(H),
        H.number_of_edges(),
        len(G),
        beta,
        tries,
    )

    G_nodes = list(G.nodes())

    best: Embedding | None = None
    best_size = float("inf")

    for attempt in range(tries):
        logger.debug("attempt %d/%d", attempt + 1, tries)

        # Initialise: one random G node per H node.
        phi: Embedding = {u: {rng.choice(G_nodes)} for u in H.nodes()}

        result = _refine(
            H,
            G,
            phi,
            beta,
            rng,
            max_no_improvement=max_no_improvement,
            chainlength_patience=chainlength_patience,
            on_pass=on_pass,
            attempt=attempt,
        )
        if result is not None:
            _prune_embedding(result, H, G)
            size = sum(len(c) for c in result.values())
            logger.debug(
                "attempt %d/%d succeeded: size=%d (best=%d)", attempt + 1, tries, size, best_size
            )
            if on_pass is not None:
                on_pass({
                    "attempt": attempt,
                    "iteration": -2,
                    "phase": "pruned",
                    "max_overlap": 1,
                    "total_size": size,
                    "valid": True,
                    "improved": False,
                    "phi": {u: set(c) for u, c in result.items()},
                })
            if size < best_size:
                best_size = size
                best = {u: set(c) for u, c in result.items()}

    if best is not None:
        logger.info("best embedding: size=%d", best_size)
    else:
        logger.warning("no embedding found after %d tries", tries)
    return best


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _compute_overlap(phi: Embedding) -> Counter[Any]:
    """Return a counter of how many chains each G node appears in."""
    overlap: Counter[Any] = Counter()
    for chain in phi.values():
        for v in chain:
            overlap[v] += 1
    return overlap


def _prune_chain(u: Any, H: nx.Graph, G: nx.Graph, phi: Embedding) -> set[Any]:
    """Remove redundant nodes from the chain of H node *u*.

    Iteratively tries to remove each chain node.  A node can be removed when
    the remaining chain is still connected in G and still touches every
    H-neighbour model.  Continues until no more nodes can be removed.
    """
    chain = set(phi[u])
    neighbors = list(H.neighbors(u))

    if not neighbors:
        return {next(iter(chain))}

    # Per-neighbour adjacency sets: which chain nodes border phi[j].
    nbr_adj: list[set[Any]] = [
        {v for v in chain if any(G.has_edge(v, p) for p in phi[j])} for j in neighbors
    ]

    improved = True
    while improved and len(chain) > 1:
        improved = False
        for v in list(chain):
            new_chain = chain - {v}
            # Check connectivity of the smaller chain.
            if not nx.is_connected(G.subgraph(new_chain)):
                continue
            # Check that no neighbour loses all its adjacent nodes.
            new_adj = [{w for w in adj if w != v} for adj in nbr_adj]
            if any(not a for a in new_adj):
                continue
            chain = new_chain
            nbr_adj = new_adj
            improved = True
            break  # Restart scan with updated chain.

    return chain


def _prune_embedding(phi: Embedding, H: nx.Graph, G: nx.Graph) -> None:
    """Prune all chains in *phi* in-place."""
    for u in H.nodes():
        phi[u] = _prune_chain(u, H, G, phi)


def _pfs_order(H: nx.Graph, rng: random.Random) -> list[Any]:
    """Return H nodes ordered by Priority-First Search (PFS).

    Nodes are processed in BFS order, prioritised by the number of
    already-ordered H-neighbours -- nodes with more placed neighbours have
    denser Dijkstra source sets in ``find_minimal_vertex_model`` and thus
    produce shorter paths and smaller chains.  Ties are broken by a random
    shuffle performed before ordering, so the result is reproducible given the
    same RNG state but varied across passes.
    """
    nodes = list(H.nodes())
    rng.shuffle(nodes)
    idx = {u: i for i, u in enumerate(nodes)}

    unvisited = set(nodes)
    ordered: list[Any] = []
    priority: dict[Any, int] = {u: 0 for u in nodes}

    # Min-heap entries: (-priority, shuffle_index, node).
    heap: list[tuple[int, int, Any]] = [(0, idx[u], u) for u in nodes]
    heapq.heapify(heap)

    while heap and unvisited:
        _, _, u = heapq.heappop(heap)
        if u not in unvisited:
            continue
        unvisited.discard(u)
        ordered.append(u)
        for v in H.neighbors(u):
            if v in unvisited:
                priority[v] += 1
                heapq.heappush(heap, (-priority[v], idx[v], v))

    return ordered


def _refine(
    H: nx.Graph,
    G: nx.Graph,
    phi: Embedding,
    beta: float,
    rng: random.Random,
    max_iter: int = 200,
    max_no_improvement: int = 10,
    chainlength_patience: int = 10,
    on_pass: Callable[[dict[str, Any]], None] | None = None,
    attempt: int = 0,
) -> Embedding | None:
    """Gauss-Seidel refinement loop.

    Runs in two phases:

    *Conflict phase* -- while ``max_overlap > 1``: stop if ``max_overlap``
    fails to improve for ``max_no_improvement`` consecutive passes.

    *Optimisation phase* -- once ``max_overlap <= 1``: continue running passes
    to shrink chain sizes; stop when ``total_size`` fails to improve for
    ``chainlength_patience`` consecutive passes.

    When *on_pass* is provided, it is called after each pass (and once
    before the first pass with ``iteration=-1, phase="init"``) with a
    snapshot dict.  *attempt* is passed through to the snapshot so the
    caller can distinguish attempts.

    Returns the embedding on success, or ``None`` if the conflict phase gets
    stuck before achieving validity.
    """
    overlap = _compute_overlap(phi)

    best_max_overlap: int = sum(max(c - 1, 0) for c in overlap.values()) + 1
    best_total_size: int = sum(len(chain) for chain in phi.values())
    no_improve_conflict: int = 0
    no_improve_opt: int = 0
    valid = False

    # Capture the initial random assignment before any passes.
    if on_pass is not None:
        max_overlap_init = max(overlap.values(), default=0)
        on_pass({
            "attempt": attempt,
            "iteration": -1,
            "phase": "init",
            "max_overlap": max_overlap_init,
            "total_size": best_total_size,
            "valid": max_overlap_init <= 1,
            "improved": False,
            "phi": {u: set(c) for u, c in phi.items()},
        })

    for iteration in range(max_iter):
        # Conflict phase: PFS ordering -- nodes with more placed H-neighbours
        # are processed first, giving shorter Dijkstra paths.
        # Optimisation phase: longest chains first -- focuses pruning effort
        # where chain size reduction has the most impact.
        if valid:
            nodes_shuffled = list(H.nodes())
            rng.shuffle(nodes_shuffled)
            order = sorted(nodes_shuffled, key=lambda u: -len(phi[u]))
        else:
            order = _pfs_order(H, rng)

        for u in order:
            old_chain = phi[u]
            new_chain = find_minimal_vertex_model(u, H, G, phi, overlap, beta)

            # Incrementally update overlap counter.
            for v in old_chain:
                overlap[v] -= 1
            for v in new_chain:
                overlap[v] += 1
            phi[u] = new_chain

            # During the optimisation phase prune inline so that subsequent
            # nodes benefit from smaller neighbour chains.
            if valid:
                pruned = _prune_chain(u, H, G, phi)
                for v in new_chain:
                    overlap[v] -= 1
                for v in pruned:
                    overlap[v] += 1
                phi[u] = pruned

        max_overlap = max(overlap.values(), default=0)
        total_size = sum(len(chain) for chain in phi.values())

        logger.debug(
            "iter %d: max_overlap=%d total_size=%d",
            iteration,
            max_overlap,
            total_size,
        )

        if max_overlap <= 1:
            valid = True

        improved = False
        if valid:
            # Optimisation phase: count consecutive non-improving passes.
            if total_size < best_total_size:
                best_total_size = total_size
                no_improve_opt = 0
                improved = True
            else:
                no_improve_opt += 1
        else:
            # Conflict phase: count consecutive non-improving passes.
            if max_overlap < best_max_overlap:
                best_max_overlap = max_overlap
                no_improve_conflict = 0
                improved = True
            else:
                no_improve_conflict += 1

        if on_pass is not None:
            on_pass({
                "attempt": attempt,
                "iteration": iteration,
                "phase": "optimize" if valid else "conflict",
                "max_overlap": max_overlap,
                "total_size": total_size,
                "valid": valid,
                "improved": improved,
                "phi": {u: set(c) for u, c in phi.items()},
            })

        # Check termination after callback so the final state is captured.
        if valid and no_improve_opt >= chainlength_patience:
            return phi
        if not valid and no_improve_conflict >= max_no_improvement:
            return None

    return phi if valid else None


def find_minimal_vertex_model(
    u: Any,
    H: nx.Graph,
    G: nx.Graph,
    phi: Embedding,
    overlap: Counter[Any],
    beta: float,
) -> set[Any]:
    """Compute the optimal chain for H node *u* given the current embedding.

    Algorithm (Section 3 of the paper):

    1. Build a node-weight function :math:`w(v) = \\beta^{\\text{overlap}(v)}`
       that excludes *u*'s own chain, so overlap-free nodes cost 1 and
       contested nodes cost exponentially more.
    2. Run multi-source Dijkstra from each neighbour's model to obtain
       shortest-path distances and routes to every G node.
    3. Choose the anchor :math:`g^*` that minimises the total path cost
       summed over all neighbours.
    4. Build the chain as :math:`\\{g^*\\}` plus all intermediate path
       nodes on the routes from each neighbour model to :math:`g^*`.

    Parameters
    ----------
    u : Any
        The H node being re-placed.
    H, G : nx.Graph
        Source and target graphs.
    phi : Embedding
        Current (possibly overlapping) embedding -- *mutated externally*.
    overlap : Counter
        Per-G-node chain count for the current ``phi``.
    beta : float
        Base for the exponential node-weight (= diameter of G).

    Returns
    -------
    set
        New chain for *u* in G.
    """
    # Temporarily subtract u's chain from the overlap view.
    temp_overlap = Counter(overlap)
    for v in phi[u]:
        temp_overlap[v] -= 1

    def node_weight(v: Any) -> float:
        ov = temp_overlap.get(v, 0)
        return beta ** max(ov, 0)

    # Edge weight = cost of *entering* the destination node.
    def edge_weight(_src: Any, dst: Any, _attrs: dict[str, Any]) -> float:
        return node_weight(dst)

    neighbors = list(H.neighbors(u))

    # Isolated node: pick the lightest G node.
    if not neighbors:
        g_star = min(G.nodes(), key=node_weight)
        return {g_star}

    # --- Step 2: shortest paths from each neighbour model ---
    dijkstra_results: list[tuple[dict[Any, float], dict[Any, list[Any]]]] = []
    for nbr in neighbors:
        dist, paths = nx.multi_source_dijkstra(G, phi[nbr], weight=edge_weight)
        dijkstra_results.append((dist, paths))  # pyright: ignore[reportArgumentType]

    # --- Step 3: find best anchor ---
    # When g is a Dijkstra source (g ∈ phi[nbr]), dist[g]=0 because multi-source
    # Dijkstra initialises sources at cost 0.  We still need to pay node_weight(g)
    # to account for g's own occupation, so substitute it for the zero distance.
    phi_nbr_sets = [phi[nbr] for nbr in neighbors]

    def total_cost(g: Any) -> float:
        total = 0.0
        for (dist, _), nbr_set in zip(dijkstra_results, phi_nbr_sets):
            if g in nbr_set:
                total += node_weight(g)
            else:
                total += dist.get(g, float("inf"))
        return total

    g_star = min(G.nodes(), key=total_cost)

    # --- Step 4: build chain ---
    # Each path is [source ∈ phi[nbr], ..., g_star].
    # path[1:-1] are the intermediate nodes (exclude the neighbour's chain
    # node and the anchor, which is already in the chain set).
    chain: set[Any] = {g_star}
    for _, paths in dijkstra_results:
        if g_star in paths:
            path = paths[g_star]
            for node in path[1:-1]:
                chain.add(node)

    return chain
