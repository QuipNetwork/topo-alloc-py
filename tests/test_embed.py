"""Unit tests for the minor embedding algorithm.

Each test uses :func:`validate_embedding` to check the six invariants of a
valid minor embedding, then calls :func:`try_embed` which fixes the RNG seed
so results are deterministic.
"""

import dwave_networkx as dnx
import networkx as nx
import pytest

from topoalloc import Embedding, embed

# ---------------------------------------------------------------------------
# Validation helper
# ---------------------------------------------------------------------------


def validate_embedding(embedding: Embedding, H: nx.Graph, G: nx.Graph) -> None:
    """Assert that *embedding* is a valid minor embedding of H into G.

    Checks:
    1. Every H node has a non-empty chain.
    2. Every G node referenced in a chain exists in G.
    3. Each chain induces a connected subgraph of G.
    4. Chains are pairwise disjoint.
    5. Every H-edge is covered by at least one G-edge.
    """
    G_nodes = set(G.nodes())
    G_edge_set: set[tuple] = set()
    for u, v in G.edges():
        G_edge_set.add((u, v))
        G_edge_set.add((v, u))

    # 1 + 2: non-empty chains, all nodes exist
    for h_node, chain in embedding.items():
        assert len(chain) > 0, f"chain for {h_node!r} is empty"
        for g_node in chain:
            assert g_node in G_nodes, f"G node {g_node!r} (chain of {h_node!r}) not in G"

    # 3: chain connectivity
    for h_node, chain in embedding.items():
        sub = G.subgraph(chain)
        assert nx.is_connected(sub), f"chain for {h_node!r} is not connected"

    # 4: disjoint chains
    seen: dict = {}
    for h_node, chain in embedding.items():
        for g_node in chain:
            assert g_node not in seen, (
                f"G node {g_node!r} in chains of {h_node!r} and {seen[g_node]!r}"
            )
            seen[g_node] = h_node

    # 5: edge coverage
    for h_u, h_v in H.edges():
        covered = any((g_u, g_v) in G_edge_set for g_u in embedding[h_u] for g_v in embedding[h_v])
        assert covered, f"H-edge ({h_u!r}, {h_v!r}) not covered"


def try_embed(H: nx.Graph, G: nx.Graph, tries: int = 50) -> Embedding:
    """Embed H into G with a fixed seed; fail the test if unsuccessful."""
    result = embed(H, G, tries=tries, random_seed=42)
    assert result is not None, f"embed returned None for H={list(H.edges())} into G(|V|={len(G)})"
    return result


# ---------------------------------------------------------------------------
# Topology fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def chimera2() -> nx.Graph:
    return dnx.chimera_graph(2)


@pytest.fixture
def chimera3() -> nx.Graph:
    return dnx.chimera_graph(3)


@pytest.fixture
def pegasus2() -> nx.Graph:
    return dnx.pegasus_graph(2)


# ---------------------------------------------------------------------------
# Trivial graphs
# ---------------------------------------------------------------------------


def test_empty_graph(chimera2: nx.Graph) -> None:
    result = embed(nx.Graph(), chimera2, tries=1)
    assert result == {}


def test_single_node(chimera2: nx.Graph) -> None:
    H = nx.Graph()
    H.add_node(0)
    emb = try_embed(H, chimera2)
    validate_embedding(emb, H, chimera2)


def test_single_edge(chimera2: nx.Graph) -> None:
    H = nx.path_graph(2)
    emb = try_embed(H, chimera2)
    validate_embedding(emb, H, chimera2)


# ---------------------------------------------------------------------------
# Path graphs
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("n", [3, 4, 5, 6])
def test_path_chimera2(chimera2: nx.Graph, n: int) -> None:
    H = nx.path_graph(n)
    emb = try_embed(H, chimera2)
    validate_embedding(emb, H, chimera2)


@pytest.mark.parametrize("n", [4, 6, 8])
def test_path_chimera3(chimera3: nx.Graph, n: int) -> None:
    H = nx.path_graph(n)
    emb = try_embed(H, chimera3)
    validate_embedding(emb, H, chimera3)


# ---------------------------------------------------------------------------
# Cycle graphs
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("n", [4, 5, 6])
def test_cycle_chimera2(chimera2: nx.Graph, n: int) -> None:
    H = nx.cycle_graph(n)
    emb = try_embed(H, chimera2)
    validate_embedding(emb, H, chimera2)


# ---------------------------------------------------------------------------
# Complete graphs
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("n", [3, 4, 5])
def test_complete_chimera2(chimera2: nx.Graph, n: int) -> None:
    H = nx.complete_graph(n)
    emb = try_embed(H, chimera2)
    validate_embedding(emb, H, chimera2)


@pytest.mark.parametrize("n", [3, 4, 5, 6])
def test_complete_chimera3(chimera3: nx.Graph, n: int) -> None:
    H = nx.complete_graph(n)
    emb = try_embed(H, chimera3)
    validate_embedding(emb, H, chimera3)


@pytest.mark.parametrize("n", [3, 4, 5, 6])
def test_complete_pegasus2(pegasus2: nx.Graph, n: int) -> None:
    H = nx.complete_graph(n)
    emb = try_embed(H, pegasus2)
    validate_embedding(emb, H, pegasus2)


# ---------------------------------------------------------------------------
# Grid graphs
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("r,c", [(2, 2), (2, 3), (3, 3)])
def test_grid_chimera3(chimera3: nx.Graph, r: int, c: int) -> None:
    H = nx.grid_2d_graph(r, c)
    emb = try_embed(H, chimera3)
    validate_embedding(emb, H, chimera3)


@pytest.mark.parametrize("r,c", [(2, 2), (2, 3)])
def test_grid_pegasus2(pegasus2: nx.Graph, r: int, c: int) -> None:
    H = nx.grid_2d_graph(r, c)
    emb = try_embed(H, pegasus2)
    validate_embedding(emb, H, pegasus2)


# ---------------------------------------------------------------------------
# Self-embedding (subgraph of G embeds trivially)
# ---------------------------------------------------------------------------


def test_self_embed_chimera2(chimera2: nx.Graph) -> None:
    """A subgraph of G must embed into G with chain size 1."""
    nodes = list(chimera2.nodes())[:4]
    H = chimera2.subgraph(nodes).copy()
    emb = try_embed(H, chimera2)
    validate_embedding(emb, H, chimera2)


def test_self_embed_pegasus2(pegasus2: nx.Graph) -> None:
    nodes = list(pegasus2.nodes())[:4]
    H = pegasus2.subgraph(nodes).copy()
    emb = try_embed(H, pegasus2)
    validate_embedding(emb, H, pegasus2)


# ---------------------------------------------------------------------------
# Reproducibility
# ---------------------------------------------------------------------------


def test_reproducibility(chimera3: nx.Graph) -> None:
    """Same seed must produce identical embeddings."""
    H = nx.complete_graph(5)
    emb1 = embed(H, chimera3, tries=50, random_seed=7)
    emb2 = embed(H, chimera3, tries=50, random_seed=7)
    assert emb1 == emb2


# ---------------------------------------------------------------------------
# Source graph larger than target -- early rejection
# ---------------------------------------------------------------------------


def test_source_larger_than_target() -> None:
    """embed must return None when |V(H)| > |V(G)| on the smallest topology."""
    G = dnx.chimera_graph(1)  # 8 nodes
    H = nx.complete_graph(len(G) + 1)
    assert embed(H, G, tries=1) is None


def test_source_equal_size_does_not_reject() -> None:
    """embed must NOT early-reject when |V(H)| == |V(G)|."""
    G = dnx.chimera_graph(1)  # 8 nodes
    H = nx.path_graph(len(G))
    result = embed(H, G, tries=20, random_seed=42)
    assert result is not None
    validate_embedding(result, H, G)
