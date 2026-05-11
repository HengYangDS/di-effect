"""Public-import contract data models."""

# ============================================================================
# Imports
# ============================================================================

from typing import Tuple

from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class PublicImportContract:
    """Tracked canonical import path for one public symbol."""

    symbol: str
    canonical_import: str
    forbidden_from: Tuple[str, ...]


@frozen
class PublicImportModuleContract:
    """Tracked boundary-package module that must not be imported directly."""

    module: str
