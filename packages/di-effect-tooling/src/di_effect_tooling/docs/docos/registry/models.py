"""DocOS registry data models."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class RegistryScaffoldRequest:
    """Input payload for creating one governed documentation file."""

    title: str
    domain: str = 'GUIDE'
    doc_type: str | None = None
    owner: str | None = None
    status: str = 'Draft'
    rel_path: str | None = None
    ssot_root: str = 'docs'
    taxonomy: str = 'docs/_meta/taxonomy.toml'
    registry: str = 'docs/_meta/registry.toml'
    dry_run: bool = False
    force: bool = False
