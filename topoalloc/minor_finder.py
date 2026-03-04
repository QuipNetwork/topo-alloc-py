from __future__ import annotations

import logging
import random
from collections import defaultdict

import networkx as nx

logger = logging.getLogger(__name__)

type Embedding[VH, VG] = dict[VH, set[VG]]


def embed[VH, VG](
    H: nx.Graph[VH],
    G: nx.Graph[VG],
    *,
    rng: random.Random = random.Random(),
    tries: int = 10,
) -> Embedding[VH, VG] | None:
    beta = nx.diameter(G)
    logger.info(
        "embed: |H|=%d nodes %d edges, |G|=%d nodes %d edges, beta=%.3f, tries=%d",
        H.number_of_nodes(),
        H.number_of_edges(),
        G.number_of_nodes(),
        G.number_of_edges(),
        beta,
        tries,
    )

    xs: list[VH] = sorted(list(H.nodes()), key=lambda v: H.degree(v))
    phi: dict[VH, list[VG]] = {x: [] for x in xs}
    logger.debug("embed: processing order %s", xs)

    last_maximum_overlap: int | None = None
    last_model_size: int | None = None

    def count_overlap(g: VG) -> int:
        return sum(1 for phi_x in phi.values() if g in phi_x)

    def has_model_improved() -> bool:
        nonlocal last_maximum_overlap, last_model_size

        def maximum_overlap() -> int:
            return max(map(count_overlap, list(G.nodes())))

        def model_size() -> int:
            return sum(len(phi_x) for phi_x in phi.values())

        curr_maximum_overlap = maximum_overlap()
        curr_model_size = model_size()
        improved = (
            last_maximum_overlap is None
            or last_model_size is None
            or curr_maximum_overlap < last_maximum_overlap
            or curr_model_size < last_model_size
        )
        if improved:
            last_maximum_overlap = curr_maximum_overlap
            last_model_size = curr_model_size
        logger.debug(
            "embed: max_overlap=%d, model_size=%d, improved=%s",
            curr_maximum_overlap,
            curr_model_size,
            improved,
        )
        return improved

    for t in range(tries):
        if t > 0:
            rng.shuffle(xs)
        logger.debug("embed: --- try %d/%d --- order %s", t + 1, tries, xs)
        for i in xs:
            overlaps: dict[VG, int] = {
                g: sum(1 for j, ys in phi.items() if i != j and g in ys)
                for g in G.nodes
            }
            adj_models: dict[VH, list[VG]] = {j: phi[j] for j in xs if j in H[i]}
            old_chain = list(phi[i])
            phi[i] = find_minimal_vertex_model(
                G,
                overlaps=overlaps,
                beta=beta,
                adj_models=adj_models,
                rng=rng,
            )
            logger.debug("embed: H-node %s: %s -> %s", i, old_chain, phi[i])
        if not has_model_improved():
            logger.debug("embed: no improvement, stopping early after try %d", t + 1)
            break

    if all(count_overlap(g) <= 1 for g in G.nodes):
        embedding = {x: set(ys) for x, ys in phi.items()}
        logger.info(
            "embed: success, chain sizes: %s", {k: len(v) for k, v in embedding.items()}
        )
        return embedding
    else:
        overlapping = [g for g in G.nodes if count_overlap(g) > 1]
        logger.info("embed: failed, %d G-nodes still overlapping", len(overlapping))
        return None


def find_minimal_vertex_model[VH, VG](
    G: nx.Graph[VG],
    *,
    overlaps: dict[VG, int],
    beta: float,
    adj_models: dict[VH, list[VG]],
    rng: random.Random,
) -> list[VG]:
    def weight(v: VG) -> float:
        return beta ** overlaps[v]

    if all(not model for model in adj_models):
        return rng.sample(list(G.nodes()), 1)

    cost: defaultdict[VG, dict[VH, float]] = defaultdict(dict)
    paths: defaultdict[VG, dict[VH, list[VG]]] = defaultdict(dict)
    for g in G.nodes:
        for j, phi_j in adj_models.items():
            if not phi_j:
                cost[g][j] = 0
            elif g in phi_j:
                cost[g][j] = weight(g)
            else:
                dist: float
                path: list[VG]
                dist, path = nx.multi_source_dijkstra(  # pyright: ignore[reportAssignmentType]
                    G, sources=phi_j, target=g, weight=lambda u, v, data: weight(v)
                )
                cost[g][j] = dist
                paths[g][j] = path[1:-1]

    cheapest: VG = min(cost, key=lambda g: sum(cost[g].values()))
    model = sum(paths[cheapest].values(), [cheapest])
    logger.debug(
        "find_minimal_vertex_model: anchor=%s, cost=%.3f, model=%s",
        cheapest,
        sum(cost[cheapest].values()),
        model,
    )
    return model
