"""Pre-commit helper namespace boundary.

Responsibility: mark the multi-file pre-commit helper concept as one owned namespace.
Usage: import concrete submodules such as `execution`, `flow`, `process`, or `runtime`.
Boundary: declaration-only package boundary; no same-package imports or symbol re-exports.
"""

__all__ = []
