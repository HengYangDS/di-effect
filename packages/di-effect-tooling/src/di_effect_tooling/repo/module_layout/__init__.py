"""Module-layout namespace boundary.

Responsibility: mark module-layout support helpers as one owned namespace.
Usage: import concrete submodules such as `context`, `docstrings`, `targets`, or `namespace_families`.
Boundary: declaration-only package boundary; no same-package imports or internal symbol exposure.
"""

__all__ = []
