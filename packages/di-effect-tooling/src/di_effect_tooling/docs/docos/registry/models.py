"""DocOS registry data models."""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class RegistryScaffoldRequest:
    """Input payload for creating one governed documentation file."""

    title: str
    domain: str = 'GUIDE'
    doc_type: Optional[str] = None
    owner: Optional[str] = None
    status: str = 'Draft'
    rel_path: Optional[str] = None
    ssot_root: str = 'docs'
    taxonomy: str = 'docs/_meta/taxonomy.toml'
    registry: str = 'docs/_meta/registry.toml'
    dry_run: bool = False
    force: bool = False
