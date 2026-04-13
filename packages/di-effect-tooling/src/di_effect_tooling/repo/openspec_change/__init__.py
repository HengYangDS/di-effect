"""OpenSpec change namespace boundary.

Responsibility: mark the single-change OpenSpec surface concept as one owned namespace.
Usage: import concrete submodules such as `aggregate`, `audit`, `contract`, `findings`, `routing`, `routing_surface`, `surface`, or `surface_aggregate`.
Boundary: declaration-only package boundary; no same-package imports or internal symbol exposure.
"""

__all__ = []
