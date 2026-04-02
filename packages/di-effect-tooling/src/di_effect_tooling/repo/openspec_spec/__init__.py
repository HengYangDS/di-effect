"""OpenSpec spec namespace boundary.

Responsibility: mark the OpenSpec spec-validation concept as one owned namespace.
Usage: import concrete submodules such as `delta_audit`, `findings`, `path_audit`, or `validation`.
Boundary: declaration-only package boundary; no same-package imports or symbol re-exports.
"""

__all__ = []
