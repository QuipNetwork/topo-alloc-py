# quip-topo-alloc

A Python library for finding **minor embeddings** of graphs into D-Wave quantum
annealer hardware topologies (Chimera, Pegasus, Zephyr).

A *minor embedding* maps each vertex of a source graph H to a connected chain
of hardware qubits such that chains are disjoint and every edge of H is covered
by a qubit-coupler edge between the corresponding chains.

## Algorithm

The implementation follows the heuristic by Cai, Macready, and Roy (2014),
[arXiv:1406.2741](https://arxiv.org/abs/1406.2741).

Each attempt starts from a random single-qubit initialisation and iteratively
improves the embedding using a Gauss-Seidel pass: for every H node in random
order, it finds the G anchor that minimises the total weighted path cost to all
neighbouring chains, then rebuilds the chain from that anchor.  Edge weights are
:math:`\beta^{\\text{overlap}}` (where :math:`\\beta` = graph diameter),
penalising qubits already used by other chains.  Attempts restart from a fresh
random initialisation when stuck.

See `DESIGN.md` for a detailed description of implementation decisions.

## Installation

```bash
uv sync
```

## Usage

```python
import networkx as nx
import dwave_networkx as dnx
from topoalloc import embed

G = dnx.chimera_graph(3)      # hardware topology
H = nx.complete_graph(5)      # graph to embed

embedding = embed(H, G, tries=20, random_seed=42)
# embedding: {h_node: {g_node, ...}, ...}  or None if failed
```

## Utility scripts

### Compare chain quality against minorminer

Run preset known cases across all three topologies:

```bash
uv run bin/compare_embeddings --known
```

Run a specific topology and source graph:

```bash
uv run bin/compare_embeddings --topology chimera --size 3 --graph k5 --graph k6
uv run bin/compare_embeddings --topology pegasus --size 2 --graph k6 --runs 20
```

Test against random graphs -- Erdos-Renyi G(n, p) or Barabasi-Albert B(n, m):

```bash
uv run bin/compare_embeddings --topology chimera --size 3 --random-count 5 --random-nodes 8
uv run bin/compare_embeddings --random-topology pegasus --random-count 10 --random-edge-prob 0.5
uv run bin/compare_embeddings --topology chimera --size 3 --random-ba-count 5 --random-ba-m 2
```

Both `--random-count` and `--random-ba-count` can be combined in one run.

Verbosity levels control output detail:

- `--verbosity 0` -- summary table only
- `--verbosity 1` -- per-case chain statistics (default)
- `--verbosity 2` -- per-attempt log with chain lists and pass/fail status

```bash
uv run bin/compare_embeddings --known --verbosity 2
uv run bin/compare_embeddings --known --verbosity 0 --histogram
```

### Visualise an embedding

```bash
uv run bin/visualise_embedding --topology chimera --size 2 --graph k4
uv run bin/visualise_embedding --graph 3x3 --output grid.png
```

## Running tests

```bash
uv run pytest tests/test_embed.py
```

## Running benchmarks

```bash
uv run pytest tests/bench_embed.py --benchmark-only
```

See `BENCHMARKS.md` for recorded results.
