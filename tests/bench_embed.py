"""
Benchmarks for the minor_finder module vs. D-Wave's minorminer.

Run with:
    uv run pytest tests/bench_embed.py --benchmark-only -v

Parametrised over:
  - Hardware topology: Chimera(3), Pegasus(2)
  - Source graph type: Barabasi-Albert (sparse random connected),
                       complete graph (dense, hardest case)
  - Source graph size: 4, 8, 12 nodes
"""

import random

import dwave_networkx as dnx
import minorminer
import networkx as nx
import pytest

from topoalloc import embed


# ---------------------------------------------------------------------------
# Shared hardware graphs (built once per session)
# ---------------------------------------------------------------------------

@pytest.fixture(scope="session")
def chimera3() -> nx.Graph:
    return dnx.chimera_graph(3)   # 72 nodes, 204 edges


@pytest.fixture(scope="session")
def pegasus2() -> nx.Graph:
    return dnx.pegasus_graph(2)   # 40 nodes, 164 edges


# ---------------------------------------------------------------------------
# Source-graph factories
# ---------------------------------------------------------------------------

def make_barabasi_albert(n: int, seed: int = 0) -> nx.Graph:
    """Random connected scale-free graph with ~2n edges."""
    return nx.barabasi_albert_graph(n, m=2, seed=seed)


def make_complete(n: int) -> nx.Graph:
    return nx.complete_graph(n)


# ---------------------------------------------------------------------------
# Helper: build a list of (label, H_graph) pairs for parametrize
# ---------------------------------------------------------------------------

_SIZES = [4, 8, 12]

SOURCE_GRAPHS = [
    (f"ba{n}",  make_barabasi_albert(n)) for n in _SIZES
] + [
    (f"k{n}",   make_complete(n))        for n in _SIZES
]

SOURCE_IDS = [label for label, _ in SOURCE_GRAPHS]


# ---------------------------------------------------------------------------
# our embed — Chimera(3)
# ---------------------------------------------------------------------------

@pytest.mark.benchmark(group="chimera3")
@pytest.mark.parametrize("label,H", SOURCE_GRAPHS, ids=SOURCE_IDS)
def bench_ours_chimera3(benchmark, label, H, chimera3):
    G = chimera3

    def setup():
        return (H, G), {"rng": random.Random(42), "beta": 4.0, "tries": 30}

    benchmark.pedantic(embed, setup=setup, rounds=20, warmup_rounds=2)


# ---------------------------------------------------------------------------
# minorminer — Chimera(3)
# ---------------------------------------------------------------------------

@pytest.mark.benchmark(group="chimera3")
@pytest.mark.parametrize("label,H", SOURCE_GRAPHS, ids=SOURCE_IDS)
def bench_minorminer_chimera3(benchmark, label, H, chimera3):
    G = chimera3

    benchmark.pedantic(
        minorminer.find_embedding,
        args=(H, G),
        kwargs={"random_seed": 42, "tries": 30},
        rounds=20,
        warmup_rounds=2,
    )


# ---------------------------------------------------------------------------
# our embed — Pegasus(2)
# ---------------------------------------------------------------------------

@pytest.mark.benchmark(group="pegasus2")
@pytest.mark.parametrize("label,H", SOURCE_GRAPHS, ids=SOURCE_IDS)
def bench_ours_pegasus2(benchmark, label, H, pegasus2):
    G = pegasus2

    def setup():
        return (H, G), {"rng": random.Random(42), "beta": 4.0, "tries": 30}

    benchmark.pedantic(embed, setup=setup, rounds=20, warmup_rounds=2)


# ---------------------------------------------------------------------------
# minorminer — Pegasus(2)
# ---------------------------------------------------------------------------

@pytest.mark.benchmark(group="pegasus2")
@pytest.mark.parametrize("label,H", SOURCE_GRAPHS, ids=SOURCE_IDS)
def bench_minorminer_pegasus2(benchmark, label, H, pegasus2):
    G = pegasus2

    benchmark.pedantic(
        minorminer.find_embedding,
        args=(H, G),
        kwargs={"random_seed": 42, "tries": 30},
        rounds=20,
        warmup_rounds=2,
    )
