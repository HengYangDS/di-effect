"""Public-import contract data models."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class PublicImportContract:
    """Tracked canonical import path for one public symbol."""

    symbol: str
    canonical_import: str
    forbidden_from: tuple[str, ...]


@frozen
class PublicImportModuleContract:
    """Tracked boundary-package module that must not be imported directly."""

    module: str
