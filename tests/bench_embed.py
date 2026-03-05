"""Benchmarks comparing topoalloc vs minorminer on D-Wave topologies.

Run with:
    uv run pytest tests/bench_embed.py --benchmark-only

Chain quality metrics are reported separately via bin/compare_embeddings.
"""

import itertools

import dwave_networkx as dnx
import minorminer
import networkx as nx
import pytest

from topoalloc import embed

# ---------------------------------------------------------------------------
# Benchmark fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def chimera3() -> nx.Graph:
    return dnx.chimera_graph(3)


@pytest.fixture(scope="module")
def pegasus2() -> nx.Graph:
    return dnx.pegasus_graph(2)


@pytest.fixture(scope="module")
def k5() -> nx.Graph:
    return nx.complete_graph(5)


@pytest.fixture(scope="module")
def k6() -> nx.Graph:
    return nx.complete_graph(6)


@pytest.fixture(scope="module")
def grid3x3() -> nx.Graph:
    return nx.grid_2d_graph(3, 3)


# ---------------------------------------------------------------------------
# topoalloc benchmarks
# ---------------------------------------------------------------------------


def bench_embed_k5_chimera3(benchmark, chimera3, k5):
    benchmark(embed, k5, chimera3, tries=10, random_seed=0)


def bench_embed_k6_chimera3(benchmark, chimera3, k6):
    benchmark(embed, k6, chimera3, tries=10, random_seed=0)


def bench_embed_grid_chimera3(benchmark, chimera3, grid3x3):
    benchmark(embed, grid3x3, chimera3, tries=10, random_seed=0)


def bench_embed_k5_pegasus2(benchmark, pegasus2, k5):
    benchmark(embed, k5, pegasus2, tries=10, random_seed=0)


def bench_embed_k6_pegasus2(benchmark, pegasus2, k6):
    benchmark(embed, k6, pegasus2, tries=10, random_seed=0)


def bench_embed_er_chimera3(benchmark, chimera3):
    seed = itertools.count()
    benchmark.pedantic(
        embed,
        setup=lambda: (
            (nx.erdos_renyi_graph(10, 0.4, seed=next(seed)), chimera3),
            {"tries": 10, "random_seed": 0},
        ),
        rounds=10,
    )


def bench_embed_er_pegasus2(benchmark, pegasus2):
    seed = itertools.count()
    benchmark.pedantic(
        embed,
        setup=lambda: (
            (nx.erdos_renyi_graph(10, 0.4, seed=next(seed)), pegasus2),
            {"tries": 10, "random_seed": 0},
        ),
        rounds=10,
    )


def bench_embed_ba_chimera3(benchmark, chimera3):
    seed = itertools.count()
    benchmark.pedantic(
        embed,
        setup=lambda: (
            (nx.barabasi_albert_graph(10, 2, seed=next(seed)), chimera3),
            {"tries": 10, "random_seed": 0},
        ),
        rounds=10,
    )


def bench_embed_ba_pegasus2(benchmark, pegasus2):
    seed = itertools.count()
    benchmark.pedantic(
        embed,
        setup=lambda: (
            (nx.barabasi_albert_graph(10, 2, seed=next(seed)), pegasus2),
            {"tries": 10, "random_seed": 0},
        ),
        rounds=10,
    )


# ---------------------------------------------------------------------------
# minorminer baselines
# ---------------------------------------------------------------------------


def bench_minorminer_k5_chimera3(benchmark, chimera3, k5):
    benchmark(minorminer.find_embedding, k5, chimera3, random_seed=0)


def bench_minorminer_k6_chimera3(benchmark, chimera3, k6):
    benchmark(minorminer.find_embedding, k6, chimera3, random_seed=0)


def bench_minorminer_grid_chimera3(benchmark, chimera3, grid3x3):
    benchmark(minorminer.find_embedding, grid3x3, chimera3, random_seed=0)


def bench_minorminer_k5_pegasus2(benchmark, pegasus2, k5):
    benchmark(minorminer.find_embedding, k5, pegasus2, random_seed=0)


def bench_minorminer_k6_pegasus2(benchmark, pegasus2, k6):
    benchmark(minorminer.find_embedding, k6, pegasus2, random_seed=0)


def bench_minorminer_er_chimera3(benchmark, chimera3):
    seed = itertools.count()
    benchmark.pedantic(
        minorminer.find_embedding,
        setup=lambda: (
            (nx.erdos_renyi_graph(10, 0.4, seed=next(seed)), chimera3),
            {"random_seed": 0},
        ),
        rounds=10,
    )


def bench_minorminer_er_pegasus2(benchmark, pegasus2):
    seed = itertools.count()
    benchmark.pedantic(
        minorminer.find_embedding,
        setup=lambda: (
            (nx.erdos_renyi_graph(10, 0.4, seed=next(seed)), pegasus2),
            {"random_seed": 0},
        ),
        rounds=10,
    )


def bench_minorminer_ba_chimera3(benchmark, chimera3):
    seed = itertools.count()
    benchmark.pedantic(
        minorminer.find_embedding,
        setup=lambda: (
            (nx.barabasi_albert_graph(10, 2, seed=next(seed)), chimera3),
            {"random_seed": 0},
        ),
        rounds=10,
    )


def bench_minorminer_ba_pegasus2(benchmark, pegasus2):
    seed = itertools.count()
    benchmark.pedantic(
        minorminer.find_embedding,
        setup=lambda: (
            (nx.barabasi_albert_graph(10, 2, seed=next(seed)), pegasus2),
            {"random_seed": 0},
        ),
        rounds=10,
    )
