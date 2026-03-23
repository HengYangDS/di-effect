"""Shared defaults for e2e artifact paths.

Responsibility: Provide canonical e2e artifact path constants.
Usage: Import constants instead of hard-coded e2e artifact strings.
Boundary: Pure constants; no filesystem, process, or network access.
"""

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'E2E_AIRFLOW_ARTIFACTS_DIR',
    'E2E_ARTIFACTS_ROOT',
]

# ============================================================================
# Types and Constants
# ============================================================================

E2E_ARTIFACTS_ROOT = 'var/artifacts/e2e'
E2E_AIRFLOW_ARTIFACTS_DIR = E2E_ARTIFACTS_ROOT + '/airflow'
