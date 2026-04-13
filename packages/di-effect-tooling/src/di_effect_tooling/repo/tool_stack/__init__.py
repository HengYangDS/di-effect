"""Tool stack namespace boundary.

Responsibility: mark the multi-file tool-stack concept as one owned namespace.
Usage: import concrete submodules such as `compose_metadata`, `defaults`, `registry`, or `runtime_surface`.
Boundary: declaration-only package boundary; no same-package imports or internal symbol exposure.
"""

__all__ = []
