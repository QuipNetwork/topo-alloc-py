"""
Unit tests for the minor-embedding algorithm against D-Wave hardware topologies.

Reference: Cai, Macready, Roy (2014) https://arxiv.org/abs/1406.2741
"""

import random
from typing import Any

import dwave_networkx as dnx
import networkx as nx
import pytest

from topoalloc import Embedding, embed


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def validate_embedding(H: nx.Graph, G: nx.Graph, phi: Embedding) -> None:
    """Assert that *phi* is a valid minor embedding of H into G."""
    # Every H-node must have a chain
    assert set(phi.keys()) == set(H.nodes()), (
        f"Embedding missing nodes: {set(H.nodes()) - set(phi.keys())}"
    )

    for h, chain in phi.items():
        # Non-empty chain
        assert len(chain) > 0, f"Empty chain for H-node {h!r}"

        # All G-nodes in chain must exist in G
        missing = chain - set(G.nodes())
        assert not missing, f"Chain for {h!r} references non-existent G-nodes: {missing}"

        # Chain must induce a connected subgraph of G
        sub = G.subgraph(chain)
        assert nx.is_connected(sub), (
            f"Chain for H-node {h!r} is not connected: {chain}"
        )

    # Chains must be pairwise disjoint
    chains = list(phi.values())
    for i in range(len(chains)):
        for j in range(i + 1, len(chains)):
            overlap = chains[i] & chains[j]
            assert not overlap, (
                f"Chains overlap at G-nodes {overlap}"
            )

    # Edge coverage: every H-edge must have a corresponding G-edge
    for u, v in H.edges():
        chain_u, chain_v = phi[u], phi[v]
        covered = any(G.has_edge(gu, gv) for gu in chain_u for gv in chain_v)
        assert covered, (
            f"No G-edge between chain({u!r})={chain_u} and chain({v!r})={chain_v}"
        )


def try_embed(
    H: nx.Graph,
    G: nx.Graph,
    *,
    seed: int = 42,
    beta: float = 4.0,
    tries: int = 50,
) -> Embedding | None:
    """Run embed with a fixed RNG seed for reproducibility."""
    return embed(H, G, rng=random.Random(seed), beta=beta, tries=tries)


def assert_embeds(H: nx.Graph, G: nx.Graph, **kwargs: Any) -> Embedding:
    """Embed H into G and assert success; return the embedding."""
    phi = try_embed(H, G, **kwargs)
    assert phi is not None, (
        f"Expected a valid embedding but got None "
        f"(|H|={H.number_of_nodes()} nodes, {H.number_of_edges()} edges; "
        f"|G|={G.number_of_nodes()} nodes, {G.number_of_edges()} edges)"
    )
    validate_embedding(H, G, phi)
    return phi


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def chimera2() -> nx.Graph:
    return dnx.chimera_graph(2)  # 32 nodes, 80 edges


@pytest.fixture(scope="module")
def chimera3() -> nx.Graph:
    return dnx.chimera_graph(3)  # 72 nodes, 204 edges


@pytest.fixture(scope="module")
def pegasus2() -> nx.Graph:
    return dnx.pegasus_graph(2)  # 40 nodes, 164 edges


# ---------------------------------------------------------------------------
# Trivial / edge-case tests
# ---------------------------------------------------------------------------

class TestTrivial:
    def test_single_node_into_chimera(self, chimera2):
        H = nx.Graph()
        H.add_node(0)
        phi = assert_embeds(H, chimera2)
        assert len(phi[0]) == 1

    def test_single_edge_into_chimera(self, chimera2):
        H = nx.path_graph(2)  # K2
        assert_embeds(H, chimera2)

    def test_returns_none_when_h_too_large(self, chimera2):
        # A complete graph with more nodes than G has qubits cannot embed
        H = nx.complete_graph(chimera2.number_of_nodes() + 1)
        phi = try_embed(H, chimera2, tries=5)
        assert phi is None

    def test_path_trivial_embedding(self, chimera2):
        """A path P2 embeds with each node mapped to one qubit."""
        H = nx.path_graph(2)
        phi = assert_embeds(H, chimera2)
        # For a path of 2 nodes the optimal chains are singletons
        assert all(len(c) == 1 for c in phi.values())


# ---------------------------------------------------------------------------
# Path graphs
# ---------------------------------------------------------------------------

class TestPathGraphs:
    @pytest.mark.parametrize("n", [3, 4, 5, 8])
    def test_path_into_chimera2(self, chimera2, n):
        H = nx.path_graph(n)
        assert_embeds(H, chimera2)

    def test_path_into_pegasus2(self, pegasus2):
        H = nx.path_graph(6)
        assert_embeds(H, pegasus2)


# ---------------------------------------------------------------------------
# Cycle graphs
# ---------------------------------------------------------------------------

class TestCycleGraphs:
    @pytest.mark.parametrize("n", [3, 4, 5, 6])
    def test_cycle_into_chimera2(self, chimera2, n):
        H = nx.cycle_graph(n)
        assert_embeds(H, chimera2)

    def test_cycle_into_pegasus2(self, pegasus2):
        H = nx.cycle_graph(6)
        assert_embeds(H, pegasus2)


# ---------------------------------------------------------------------------
# Complete graphs  (most demanding — need long chains)
# ---------------------------------------------------------------------------

class TestCompleteGraphs:
    def test_k3_into_chimera2(self, chimera2):
        H = nx.complete_graph(3)
        assert_embeds(H, chimera2)

    def test_k4_into_chimera2(self, chimera2):
        H = nx.complete_graph(4)
        assert_embeds(H, chimera2)

    def test_k4_into_pegasus2(self, pegasus2):
        H = nx.complete_graph(4)
        assert_embeds(H, pegasus2)

    def test_k5_into_chimera3(self, chimera3):
        H = nx.complete_graph(5)
        assert_embeds(H, chimera3)

    def test_k5_into_pegasus2(self, pegasus2):
        H = nx.complete_graph(5)
        assert_embeds(H, pegasus2)


# ---------------------------------------------------------------------------
# Grid / lattice graphs
# ---------------------------------------------------------------------------

class TestGridGraphs:
    def test_2x2_grid_into_chimera2(self, chimera2):
        H = nx.grid_2d_graph(2, 2)
        assert_embeds(H, chimera2)

    def test_2x3_grid_into_chimera2(self, chimera2):
        H = nx.grid_2d_graph(2, 3)
        assert_embeds(H, chimera2)

    def test_2x2_grid_into_pegasus2(self, pegasus2):
        H = nx.grid_2d_graph(2, 2)
        assert_embeds(H, pegasus2)


# ---------------------------------------------------------------------------
# Self-embedding: embed a subgraph of G into G (always feasible)
# ---------------------------------------------------------------------------

class TestSelfEmbedding:
    def test_chimera2_subgraph_into_chimera2(self, chimera2):
        """A subgraph of G should always embed into G with trivial chains."""
        nodes = list(chimera2.nodes())[:6]
        H = chimera2.subgraph(nodes).copy()
        assert_embeds(H, chimera2)

    def test_pegasus2_subgraph_into_pegasus2(self, pegasus2):
        nodes = list(pegasus2.nodes())[:6]
        H = pegasus2.subgraph(nodes).copy()
        assert_embeds(H, pegasus2)


# ---------------------------------------------------------------------------
# Topology-specific tests
# ---------------------------------------------------------------------------

class TestChimeraTopology:
    def test_k4_chain_sizes_reasonable(self, chimera2):
        """Chains should be small relative to the hardware graph."""
        H = nx.complete_graph(4)
        phi = assert_embeds(H, chimera2)
        total_chain = sum(len(c) for c in phi.values())
        # 4 nodes in H; a sane embedding uses at most 4*4=16 qubits
        assert total_chain <= 16, f"Chains too large: {total_chain} qubits"

    def test_chimera3_supports_k6(self, chimera3):
        H = nx.complete_graph(6)
        assert_embeds(H, chimera3)


class TestPegasusTopology:
    def test_k6_into_pegasus2(self, pegasus2):
        H = nx.complete_graph(6)
        assert_embeds(H, pegasus2)

    def test_wheel_into_pegasus2(self, pegasus2):
        """Wheel graph W_5: hub connected to a C4 ring."""
        H = nx.wheel_graph(5)
        assert_embeds(H, pegasus2)
