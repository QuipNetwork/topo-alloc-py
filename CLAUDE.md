# A minor embedder project

You're a senior software engineer and your task is to write a graph minor embedder. 
A result of embedding is a function called a *model*.

## Goal

Let $G, H$ be undirected graphs. 
Write an algorithm to find a model $\phi : V(H) \to 2^{V(G)}$ that finds a subgraph of G that H is a minor of the G subgraph.
The definition of a model can be found in [1406.2741].

## Requirements

In regards of implementing algorithm:
- The algorithm should follow [1406.2741] and the [minorminer] source code. Make this as faithful implementation as possible.
  If the paper of [minorminer] repository says about certain improvements, try to implement them as well.
- The algorithm should pass unit tests on known D-Wave topologies (Chimera, Zephyr, Pegasus). Use [dwave-networkx] library
  to generate test cases.
- The algorithm should have similiar chain quality output to [minorminer]. Write a script that would allow to compare
  that (chain sizes - minimum, maximum, average, stdev, and other qualities that would allow to compare this aspect). 
  The outcome shouldn't be worse than `1.2` times from [minorminer]. 
  You may add your improvements, but every of them should be benchmarked and proven they really improve chains quality.
- There should be a benchmark that checks how fast implemented algorithm is in comparison to [minorminer]. Although,
  this is not the primary goal of this project, so just implement the benchmarks for further considerations.
- Add logging to the algorithm for debugging purposes and use already existing library for that.
- Write utility script that allows to show the embedding in action. Use [graphviz] to render these embeddings.
  
In regards of code style and project architecture:
- The algorithm should be written entirely in Python 3.13 and should use already existing libraries and algorithms from [networkx].
  Write custom algorithms by yourself only if necessary.
- Use `uv` as a project and package manager. Keep dependencies sorted: 
  - `dev` group for script dependencies and other ones;
  - `test` for test libraries;
  - default group for the algorithm dependencies.
- Put the library sources into `topoalloc` module.
- Put unit tests and time benchmarks in `test/` directory. Use [pytest] and [pytest-benchmark] libraries.
- Put utility scripts to `bin/` directory. Use [click] for CLI parsing and printing.
- Try to use type hints in function signatures and other places as much as possible. 
  Fix type errors if they appear.
  Use type error ignoring comments sparsely and only if necessary.

In regards of documentation:
- Prefer not to use em-dash. Use `--` instead.
- For math formulas use the following syntax.  See the documentation of [this file](https://github.com/dwavesystems/minorminer/blob/main/minorminer/_minorminer.pyx) for comparison.
  ``` 
  :math:`<formula here>`
  ``` 
- Be consise about comments put in source files. Indicate bigger stages or steps 
  instead of commenting every single line of code.
- Make the brief description in `README.md` without going too technical. Use `DESIGN.md`
  for technical descriptions.
- Summarize the benchmark outcomes in `BENCHMARKS.md` file in the project root.

## Workflow

1. Write a change. Changes should be small and commited often.
    - If there are no unit tests, write them.
    - If there are no performance tests, write them. 
      Focus on the output quality.
2. Run test cases and check if there are no regessions. Fix regressions if they appear.
3. Run benchmarks and check if the performance is acceptable. Fix performance issues if they appear.
    - If the performance trade-off is inevitable, 
      indicate that to me asking if we should go further.
4. Update the `README.md` file.
5. Update the `DESIGN.md` file if the change requires a design note.
6. Create a commit with consise message.
7. If change requires few commits, create a branch and commit changes there. 
   If finished, ask me to review and merge the branch.

[1406.2741]: https://arxiv.org/pdf/1406.2741
[minorminer]: https://github.com/dwavesystems/minorminer/tree/main
[dwave-networkx]: https://github.com/dwavesystems/dwave-networkx
[networkx]: https://github.com/networkx/networkx
[click]: https://github.com/pallets/click
[pytest]: https://pypi.org/project/pytest
[pytest-benchmark]: https://pypi.org/project/pytest-benchmark
[graphviz]: https://pypi.org/project/graphviz/
