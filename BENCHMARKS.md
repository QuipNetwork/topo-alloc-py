# Benchmarks

Chain quality comparison between `topoalloc` and `minorminer`.
Generated with `bin/compare_embeddings` using `--runs 5 --tries 10`.

## Chain quality (mean chain size)

Generated with `bin/compare_embeddings --known --topology chimera --size 3 --graph 3x3 --graph p8 --runs 20 --tries 10`.

| Topology        | Source graph | topoalloc mean | minorminer mean | Ratio |
|-----------------|--------------|---------------:|----------------:|------:|
| chimera(3) |V|=72 | K5           |           1.60 |            1.60 |  1.000 |
| chimera(3) |V|=72 | K6           |           2.33 |            2.33 |  1.000 |
| chimera(3) |V|=72 | 3x3 grid     |           1.35 |            1.28 |  1.052 |
| chimera(3) |V|=72 | path P8      |           1.04 |            1.00 |  1.044 |
| pegasus(2) |V|=40 | K5           |           1.20 |            1.20 |  1.000 |
| pegasus(2) |V|=40 | K6           |           1.33 |            1.33 |  1.000 |
| zephyr(3) |V|=336 | K5           |           1.20 |            1.25 |  0.960 |
| zephyr(3) |V|=336 | K6           |           1.33 |            1.38 |  0.964 |

Overall mean ratio: **1.006** -- within the 1.1x target on all cases.

Heuristic history:

| Heuristic | 3x3 grid ratio | P8 ratio |
|---|---:|---:|
| baseline | 1.13 | 1.10 |
| + patience counters | 1.082 | 1.113 |
| + PFS variable ordering | **1.052** | **1.044** |

**Heuristic 3 (neighbour-aware initialisation) -- not adopted.**

A PFS-ordered Dijkstra init pass was benchmarked (single Dijkstra pass over
H nodes before `_refine`).  It showed no measurable quality improvement
(3x3 grid: 1.087 vs 1.052 baseline; within stdev noise) while adding cost of
one extra Dijkstra pass per attempt.  Reverted.

**Heuristic 5 (pairwise joint re-placement) -- not adopted.**

For each H-edge (u, v): re-place u given phi[v], then re-place v given updated
phi[u], accepting the pair if combined chain size decreases.  Benchmarked at
3x3 grid: 1.074, P8: 1.075 vs baseline 1.052 / 1.044 (within noise).  The
reason: once `_refine` converges to a single-node local minimum, re-placing u
given the current phi[v] returns the existing phi[u] unchanged -- the pair-opt
collapses to an extra targeted refinement pass that can't improve a converged
solution.  Reverted.

## Speed comparison

Run with `uv run pytest tests/bench_embed.py --benchmark-only` to generate
timing data.  Speed is not the primary goal of this project; correctness and
chain quality take priority.

Note: topoalloc is implemented in pure Python and runs all `tries` attempts to
find the best result, so it is expected to be slower than minorminer's C
extension which returns early.
