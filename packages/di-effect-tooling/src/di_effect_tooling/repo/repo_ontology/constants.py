"""Repo ontology path and plane constants.

Responsibility: define tracked RepoOS paths and canonical plane tokens.
Usage: import from RepoOS loading, validation, and rendering helpers.
Boundary: pure constant declarations; no filesystem access or validation logic.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'REPO_ASSET_KINDS_PATH',
    'REPO_AUTHORITY_CONTRACTS_PATH',
    'REPO_META_ROOT',
    'REPO_ONTOLOGY_OUTPUT_JSON_PATH',
    'REPO_ONTOLOGY_SUMMARY_MD_PATH',
    'REPO_PLANES',
    'REPO_PROJECTION_CONTRACTS_PATH',
    'REPO_RELATION_TYPES_PATH',
    'REPO_SURFACE_ROLES_PATH',
]

# ============================================================================
# Types and Constants
# ============================================================================

REPO_META_ROOT = Path('.config/tooling/repo/meta')
REPO_ASSET_KINDS_PATH = REPO_META_ROOT / 'asset_kinds.toml'
REPO_RELATION_TYPES_PATH = REPO_META_ROOT / 'relation_types.toml'
REPO_SURFACE_ROLES_PATH = REPO_META_ROOT / 'surface_roles.toml'
REPO_PROJECTION_CONTRACTS_PATH = REPO_META_ROOT / 'projection_contracts.toml'
REPO_AUTHORITY_CONTRACTS_PATH = REPO_META_ROOT / 'authority_contracts.toml'

REPO_ONTOLOGY_OUTPUT_JSON_PATH = Path('var/artifacts/repo/repo_ontology.json')
REPO_ONTOLOGY_SUMMARY_MD_PATH = Path('docs/_generated/repo_ontology_summary.md')

REPO_PLANES = ('truth', 'rule', 'realization', 'proof', 'state')
