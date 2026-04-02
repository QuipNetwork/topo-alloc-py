# Design notes

## Algorithm overview

The implementation follows the Cai--Macready--Roy (CMR) 2014 heuristic
([arXiv:1406.2741](https://arxiv.org/abs/1406.2741)) for finding minor
embeddings of a source graph H into a target hardware graph G.

### Outer loop (`embed`)

`embed(H, G, tries, random_seed)` runs up to `tries` independent attempts.
Each attempt:

1. Initialises `phi[u] = {random G node}` for every H node u.
2. Calls `_refine` to run Gauss-Seidel refinement.
3. Returns the embedding if `_refine` succeeds, or continues to the next
   attempt.

### Inner loop (`_refine`)

Each Gauss-Seidel pass shuffles the H nodes into a random order and calls
`find_minimal_vertex_model` for each.  The overlap counter is updated
incrementally after each node (O(chain size) vs O(total embedding size) for a
full recompute).

Termination: stop when `max_overlap <= 1` (valid embedding), or when the
relevant metric fails to improve for `max_no_improvement` (conflict phase) or
`chainlength_patience` (optimisation phase) consecutive passes (stuck).
A hard cap of 200 inner iterations guards against pathological cases.

### `find_minimal_vertex_model`

For H node u with current chain `phi[u]`:

1. Compute `temp_overlap` = overlap counter with u's chain removed.
2. Assign node weight `w(v) = beta^max(temp_overlap[v], 0)`.
   `beta = diameter(G)` ensures that a node shared by k chains costs
   `beta^k`, which grows faster than the diameter-bounded shortest-path
   distances.
3. Run `nx.multi_source_dijkstra(G, phi[nbr], weight=edge_weight)` for each
   H-neighbour nbr, where `edge_weight(src, dst) = w(dst)` (cost of *entering*
   dst).  This gives the cheapest path from any chain node of nbr to every G
   node.
4. Choose anchor `g* = argmin_{g in V(G)} total_cost(g)` where:
   - `total_cost(g) = sum over nbrs of (w(g) if g in phi[nbr] else dist_j(g))`
   The source-cost correction (bullet above) is needed because multi-source
   Dijkstra initialises source nodes at cost 0, so a g inside a neighbour's
   chain would appear artificially cheap.  Substituting `w(g)` makes the cost
   consistent with non-source nodes (see "Bug: source-zero fixed point" below).
5. Build chain: `{g*}` plus all interior nodes `path[1:-1]` on the path from
   each neighbour model to `g*`.

## Improvements over the basic CMR algorithm

### Priority-First Search variable ordering

In the *conflict phase*, H nodes are processed in Priority-First Search (PFS)
order each pass: the node with the most already-ordered H-neighbours is
processed first (ties broken by a per-pass random shuffle).  Nodes with more
placed neighbours have denser Dijkstra source sets in
``find_minimal_vertex_model``, producing shorter paths and therefore smaller
chains.  The ordering is recomputed fresh each pass because the number of
placed neighbours changes as nodes are placed.

In the *optimisation phase*, nodes are processed longest-chain-first (ties
broken randomly): concentrating pruning effort on the largest chains has the
most impact on total chain size.

This matches minorminer's ``VARORDER_RPFS`` default (Random Priority-First
Search).

### Patience counters (max_no_improvement / chainlength_patience)

Rather than stopping after a single non-improving pass, each phase maintains a
consecutive-failure count against a configurable patience budget (both default
to 10, matching minorminer's defaults).  The conflict phase tracks the best
`max_overlap` seen; the optimisation phase tracks the best `total_size` seen.
A pass resets the counter only when it strictly beats the best seen so far.

This allows the algorithm to escape shallow local minima where a temporarily
worse arrangement subsequently enables better placements in the next pass,
which the original single-pass stop criterion would have missed.

### Keep best across all tries

The original CMR algorithm returns the first valid embedding found.  Here, all
`tries` random initialisations are attempted and the one with the smallest total
chain size is returned.  This is necessary because the algorithm often succeeds
on the very first attempt (the problem is easy), so additional tries would
otherwise be wasted.  By comparing results, we reliably escape bad local minima
that arise from poor random starting positions.

### Optimisation phase

After the conflict phase resolves all overlap, `_refine` switches to an
*optimisation phase*: Gauss-Seidel passes continue until the total chain size
fails to improve for `chainlength_patience` (default 10) consecutive passes.
During this phase, chains are pruned inline after each node update (see below),
so later nodes in the same pass benefit from smaller neighbour chains.

### Inline chain pruning

After every H-node update in the optimisation phase, `_prune_chain` is called
immediately.  This cascades: when node u is pruned, the next node v (a neighbour
of u) sees a smaller ``phi[u]`` and can often find a shorter path to it, further
reducing v's chain.  After all passes complete, `_prune_embedding` does one
final round of pruning.

### Chain pruning algorithm

`_prune_chain(u, H, G, phi)` iterates over chain nodes and greedily removes
each node that satisfies:

1. The remaining chain is still connected in G (checked via
   ``nx.is_connected``).
2. Every H-neighbour still has at least one chain node adjacent to its model.

This is equivalent to finding the minimum Steiner tree within the current chain,
approximated by sequential leaf peeling and inner node removal.

## Key decisions

### `beta = diameter(G)`

The paper uses `D^overlap` where D is the graph diameter.  Computing
`nx.diameter(G)` is O(|G| * BFS) but is done once per `embed` call, which is
acceptable for the hardware graphs we target.

### Convergence check: `max_overlap <= 1`

Each G node may appear in at most one chain in a valid embedding.  The overlap
counter counts chains per G node, so `max(overlap.values()) <= 1` is the valid
condition, not `== 0` (which would require all chains to be empty).

### Incremental overlap update

After re-placing H node u, the overlap counter is updated in O(chain size)
by subtracting the old chain and adding the new one, rather than recomputing
from scratch in O(total embedding size).

### `path[1:-1]` for intermediate chain nodes

`nx.multi_source_dijkstra(G, phi[nbr])` returns a path list where `path[0]`
is the source node (inside phi[nbr]) and `path[-1]` is the target `g*`.
Only the interior slice `path[1:-1]` should be added to the new chain:
- `path[0]` belongs to a neighbour's existing chain -- not ours.
- `path[-1]` = g* is already in the chain set.

## `bin/compare_embeddings` -- quality benchmark script

Compares chain quality between `topoalloc` and `minorminer` across configurable
test cases.  Each case is a (topology, source graph) pair; cases are collected
from three independent sources and then run together:

- **Explicit** -- cross product of all `--topology` / `--graph` arguments.
- **Known presets** (`--known`) -- six fixed cases:
  K5 and K6 on chimera(3), pegasus(2), and zephyr(3).
- **Random Erdos-Renyi graphs** (`--random-count N`) -- N connected G(n, p)
  graphs generated with `nx.gnp_random_graph`.  Graph i uses seed
  `base_seed + i * 1000` to keep the graph-generation seed space separated
  from the per-run embedding seed space.  If the sampled graph is not
  connected, the seed is incremented until a connected sample is found
  (up to 100 retries).  The topology for random cases defaults to `--topology`
  if given, otherwise chimera(3); it can be overridden with `--random-topology`.
- **Random Barabasi-Albert graphs** (`--random-ba-count N`) -- N scale-free
  B(n, m) graphs generated with `nx.barabasi_albert_graph`.  The parameter m
  (`--random-ba-m`, default 2) is the number of edges each new node attaches to
  existing nodes; B(n, m) is always connected for m >= 1, so no retry is
  needed.  Seeds use offset `base_seed + 1_000_000 + i * 1000` to avoid
  collisions with the ER seed space.  Both models share the same
  `--random-topology` / `--random-topology-size` / `--random-nodes` options
  and can be used together in a single run.

### Verbosity levels

| Level | Output |
|-------|--------|
| 0 | Summary table only |
| 1 | Per-case aggregate statistics + ratio (default) |
| 2 | Per-attempt log (seed, OK/FAIL badge, chain list, total) for both algorithms, then aggregate |

The per-attempt log at level 2 is the primary tool for inspecting individual
run behaviour -- it shows whether each algorithm succeeded or failed and what
chain sizes it produced.

### Ratio colouring

The ratio (topoalloc mean / minorminer mean) is coloured in terminal output:
green for <= 1.0, yellow for 1.0--1.1, bright yellow for 1.1--1.2, red for
> 1.2.  Values above 1.2 also trigger a `(!)` marker and a `WARN` status in
the summary table.

## Bug: source-zero fixed point

### Problem

When two chains `phi[u]` and `phi[j]` collapse to the same G node g, and we
try to re-place u:

- `temp_overlap[g] = 1` (j still occupies g)
- Dijkstra from `phi[j] = {g}` gives `dist[g] = 0` (g is a source)
- `total_cost(g) = 0`, making g look free

This creates a fixed point where u keeps choosing g, overlap never resolves.

### Fix

When `g in phi[nbr]`, substitute `w(g)` for `dist_j(g)` in `total_cost`:
- `w(g) = beta^1 = beta >> 1` for a singly-occupied node
- Any adjacent free node g' costs `w(g') = 1`, so g' wins

This is consistent with the non-source case where Dijkstra naturally includes
`w(g*)` as the final step of the path.
