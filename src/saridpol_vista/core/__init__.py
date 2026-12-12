"""Core domain: pure calculations that never import a broker or a database."""

from .types import EPS, clamp

__all__ = ["EPS", "clamp"]
