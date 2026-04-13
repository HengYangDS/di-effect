"""Governance kernel namespace boundary.

Responsibility: mark the multi-file governance-kernel concept as one owned namespace.
Usage: import concrete submodules such as `api`, `coverage`, `graph`, `pivots`, `registry`, or `support`.
Boundary: declaration-only package boundary; no same-package imports or internal symbol exposure.
"""

__all__ = []
