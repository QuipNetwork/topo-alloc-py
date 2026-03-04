"""
The minor allocator for arbitrary adibatic quantum chip topologies.

The algorithm is inspired by
[Jun Cai, William G. Macready, Aidan Roy (2014)](https://arxiv.org/abs/1406.2741).
"""

from .minor_finder import Embedding, embed

__all__ = ["Embedding", "embed"]
