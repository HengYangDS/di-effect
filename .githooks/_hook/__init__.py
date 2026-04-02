"""Shared hook helper namespace boundary.

Responsibility: mark the multi-file shared hook helper concept as one owned namespace.
Usage: import concrete submodules such as `env`, `perf`, `repo_loaders`, or `steps`.
Boundary: declaration-only package boundary; no same-package imports or symbol re-exports.
"""

__all__ = []
