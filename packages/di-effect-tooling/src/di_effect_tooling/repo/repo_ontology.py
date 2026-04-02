"""Repo ontology public facade.

Responsibility: expose the stable RepoOS API from focused internal helper modules.
Usage: import from generators, validators, and policy helpers that need RepoOS access.
Boundary: facade assignments only; implementation lives in split helper modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Mapping
from typing import Optional

from di_effect_tooling.repo import repo_ontology_loading
from di_effect_tooling.repo import repo_ontology_validation
from di_effect_tooling.repo import repo_ontology_view
from di_effect_tooling.repo.repo_ontology_catalog_models import RepoAssetKind  # noqa: F401
from di_effect_tooling.repo.repo_ontology_catalog_models import RepoRelationType  # noqa: F401
from di_effect_tooling.repo.repo_ontology_contract_models import RepoAuthorityContract
from di_effect_tooling.repo.repo_ontology_contract_models import RepoOntology
from di_effect_tooling.repo.repo_ontology_surface_models import RepoProjectionContract  # noqa: F401
from di_effect_tooling.repo.repo_ontology_surface_models import RepoSurfaceRole  # noqa: F401

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'REPO_AUTHORITY_CONTRACTS_PATH',
    'REPO_META_ROOT',
    'REPO_ONTOLOGY_OUTPUT_JSON_PATH',
    'REPO_ONTOLOGY_SUMMARY_MD_PATH',
    'REPO_PLANES',
    'RepoAuthorityContract',
    'RepoOntology',
    'compile_repo_ontology_view',
    'load_repo_ontology',
    'load_repo_ontology_strict',
    'render_repo_ontology_summary',
    'validate_repo_ontology',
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

# ============================================================================
# Public API
# ============================================================================


def load_repo_ontology(root: Optional[Path] = None) -> RepoOntology:
    """Load canonical RepoOS records from tracked RepoOS inputs.

    Args:
        root (Optional[Path]): Repository root override.

    Returns:
        RepoOntology: Loaded RepoOS records.
    """
    return repo_ontology_loading.load_repo_ontology(root)


def load_repo_ontology_strict(root: Optional[Path] = None) -> RepoOntology:
    """Load RepoOS records and raise when semantic validation fails.

    Args:
        root (Optional[Path]): Repository root override.

    Returns:
        RepoOntology: Loaded and validated RepoOS records.
    """
    return repo_ontology_loading.load_repo_ontology_strict(root)


def validate_repo_ontology(
    ontology: Optional[RepoOntology] = None,
    *,
    root: Optional[Path] = None,
) -> tuple[str, ...]:
    """Return semantic RepoOS validation issues.

    Args:
        ontology (Optional[RepoOntology]): Preloaded RepoOS payload.
        root (Optional[Path]): Repository root override used when ontology is not supplied.

    Returns:
        tuple[str, ...]: Semantic RepoOS issues.
    """
    return repo_ontology_validation.validate_repo_ontology(ontology, root=root)


def compile_repo_ontology_view(
    ontology: Optional[RepoOntology] = None,
    *,
    root: Optional[Path] = None,
) -> Dict[str, object]:
    """Compile RepoOS records into a JSON-ready view.

    Args:
        ontology (Optional[RepoOntology]): Preloaded RepoOS payload.
        root (Optional[Path]): Repository root override used when ontology is not supplied.

    Returns:
        Dict[str, object]: JSON-ready RepoOS view.
    """
    return repo_ontology_view.compile_repo_ontology_view(ontology, root=root)


def render_repo_ontology_summary(view: Mapping[str, object]) -> str:
    """Render one markdown summary from a compiled RepoOS view.

    Args:
        view (Mapping[str, object]): Compiled RepoOS view.

    Returns:
        str: Markdown summary.
    """
    return repo_ontology_view.render_repo_ontology_summary(view)
