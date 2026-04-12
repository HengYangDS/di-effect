"""Shared defaults for package build artifact paths.

Responsibility: Provide canonical artifact path constants for package build workflows.
Usage: Import constants instead of hard-coded ``var/artifacts/packages`` strings.
Boundary: Pure constants; no filesystem, process, or network access.
"""

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'PACKAGE_ARTIFACTS_ROOT',
    'PACKAGE_BUILD_MANIFEST_JSON',
]

# ============================================================================
# Types and Constants
# ============================================================================

PACKAGE_ARTIFACTS_ROOT = 'var/artifacts/packages'
PACKAGE_BUILD_MANIFEST_JSON = PACKAGE_ARTIFACTS_ROOT + '/build_manifest.json'
