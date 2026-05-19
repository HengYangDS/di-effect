"""Import-boundary contract data model."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class ImportBoundarySourceScopeContract:
    """One canonical non-package source scope row."""

    source_scope_id: str
    source_asset_kind: str
    source_surface_role: str
    path_prefix: str
    allowed_target_ids: tuple[str, ...]


@frozen
class ImportBoundaryForbiddenModuleImportContract:
    """One module import that is forbidden outside any explicit owner path prefixes.

    Empty allowed prefixes forbid the module everywhere.
    """

    module: str
    allowed_path_prefixes: tuple[str, ...]
