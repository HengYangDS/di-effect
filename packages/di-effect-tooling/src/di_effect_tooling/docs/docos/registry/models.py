"""DocOS registry data models."""

# ============================================================================
# Imports
# ============================================================================

from attrs import frozen

# ============================================================================
# Types and Constants
# ============================================================================

REGISTRY_DOCUMENT_RELATION_KEYS = (
    'subject',
    'canonical_for',
    'derived_from',
    'supersedes',
    'superseded_by',
    'evidence_refs',
)
REGISTRY_DOCUMENT_ARTIFACT_KEYS = (
    'knowledge_class',
    'authority',
    'render',
    'portal',
    'type',
    *REGISTRY_DOCUMENT_RELATION_KEYS,
)
REGISTRY_DOCUMENT_TOML_KEYS = (
    'doc_id',
    'path',
    'title',
    'type',
    'domain',
    'status',
    'owner',
    'review_after',
    'source_of_truth',
    'knowledge_class',
    'authority',
    'render',
    'portal',
    *REGISTRY_DOCUMENT_RELATION_KEYS,
    'notes',
)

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
