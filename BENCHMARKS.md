# Benchmarks

Chain quality comparison between `topoalloc` and `minorminer`.
Generated with `bin/compare_embeddings` using `--runs 5 --tries 10`.

## Chain quality (mean chain size)

Generated with `bin/compare_embeddings --known --topology chimera --size 3 --graph 3x3 --graph p8 --runs 20 --tries 10`.

| Topology        | Source graph | topoalloc mean | minorminer mean | Ratio |
|-----------------|--------------|---------------:|----------------:|------:|
| chimera(3) |V|=72 | K5           |           1.60 |            1.60 |  1.000 |
| chimera(3) |V|=72 | K6           |           2.33 |            2.33 |  1.000 |
| chimera(3) |V|=72 | 3x3 grid     |           1.39 |            1.28 |  1.082 |
| chimera(3) |V|=72 | path P8      |           1.11 |            1.00 |  1.113 |
| pegasus(2) |V|=40 | K5           |           1.20 |            1.20 |  1.000 |
| pegasus(2) |V|=40 | K6           |           1.33 |            1.33 |  1.000 |
| zephyr(3) |V|=336 | K5           |           1.20 |            1.25 |  0.960 |
| zephyr(3) |V|=336 | K6           |           1.33 |            1.38 |  0.964 |

All mean ratios are within the 1.2x target.  The 3x3 grid improved from 1.13
to 1.08 after adding patience counters (`max_no_improvement=10`,
`chainlength_patience=10`).  The path P8 shows high variance due to random
initialisation -- minorminer consistently achieves chain size 1 while ours
occasionally requires length-2 chains.

## Speed comparison

Run with `uv run pytest tests/bench_embed.py --benchmark-only` to generate
timing data.  Speed is not the primary goal of this project; correctness and
chain quality take priority.

Note: topoalloc is implemented in pure Python and runs all `tries` attempts to
find the best result, so it is expected to be slower than minorminer's C
extension which returns early.
