"""Embedding chain statistics."""

import statistics as _stats
from typing import Any


def chain_sizes(embedding: dict[Any, Any]) -> list[int]:
    """Return the list of chain sizes from an embedding."""
    return [len(chain) if hasattr(chain, "__len__") else 1 for chain in embedding.values()]


def summarise(sizes: list[int]) -> dict[str, float]:
    """Compute aggregate statistics for a list of chain sizes."""
    if not sizes:
        return {}
    return {
        "min": min(sizes),
        "max": max(sizes),
        "mean": _stats.mean(sizes),
        "stdev": _stats.stdev(sizes) if len(sizes) > 1 else 0.0,
        "total": sum(sizes),
    }
