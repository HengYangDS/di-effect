"""Distribution metadata helpers.

Responsibility: Provide distribution metadata access for runtime and tooling package inspection.
Usage: Use when reading package metadata or entry point declarations.
Boundary: No network, installation, or environment mutation operations.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib.metadata as metadata

# ============================================================================
# Public API
# ============================================================================

PackageNotFoundError = metadata.PackageNotFoundError
entry_points = metadata.entry_points
