# Benchmarks

Chain quality comparison between `topoalloc` and `minorminer`.
Generated with `bin/compare_embeddings` using `--runs 5 --tries 10`.

## Chain quality (mean chain size)

| Topology        | Source graph | topoalloc mean | minorminer mean | Ratio |
|-----------------|--------------|---------------:|----------------:|------:|
| chimera(3) |V|=72 | K5           |           1.60 |            1.60 |  1.00 |
| chimera(3) |V|=72 | K6           |           2.33 |            2.33 |  1.00 |
| chimera(3) |V|=72 | 3x3 grid     |           1.38 |            1.22 |  1.13 |
| chimera(3) |V|=72 | path P8      |           1.10 |            1.00 |  1.10 |
| pegasus(2) |V|=40 | K5           |           1.20 |            1.20 |  1.00 |
| pegasus(2) |V|=40 | K6           |           1.33 |            1.33 |  1.00 |
| pegasus(2) |V|=40 | 3x3 grid     |           1.00 |            1.00 |  1.00 |

All mean ratios are within the 1.2x target.

## Speed comparison

Run with `uv run pytest tests/bench_embed.py --benchmark-only` to generate
timing data.  Speed is not the primary goal of this project; correctness and
chain quality take priority.

Note: topoalloc is implemented in pure Python and runs all `tries` attempts to
find the best result, so it is expected to be slower than minorminer's C
extension which returns early.
