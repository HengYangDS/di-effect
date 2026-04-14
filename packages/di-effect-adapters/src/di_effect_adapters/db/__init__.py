"""Database provider package boundary.

Responsibility: Expose database-specific helpers and DI integration points.
Usage: Import explicit database submodules when wiring provider shells.
Boundary: No migrations or provider-neutral adapter primitives at the package root.
"""

# ============================================================================
# Exports
# ============================================================================

__all__ = []
