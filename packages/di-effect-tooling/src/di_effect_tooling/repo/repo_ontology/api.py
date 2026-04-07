"""Repo ontology public facade.

Responsibility: expose the stable RepoOS API from focused internal helper modules.
Usage: import from generators, validators, and policy helpers that need RepoOS access.
Boundary: facade assignments only; implementation lives in concrete submodules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Tuple

import di_effect_tooling.repo.repo_ontology.loading as loading_module
import di_effect_tooling.repo.repo_ontology.validation as validation_module
import di_effect_tooling.repo.repo_ontology.view as view_module
from di_effect_tooling.repo.repo_ontology.contracts import RepoOntology

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'compile_repo_ontology_view',
    'load_repo_ontology',
    'load_repo_ontology_strict',
    'render_repo_ontology_summary',
    'validate_repo_ontology',
]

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
    return loading_module.load_repo_ontology(root)


def load_repo_ontology_strict(root: Optional[Path] = None) -> RepoOntology:
    """Load RepoOS records and raise when semantic validation fails.

    Args:
        root (Optional[Path]): Repository root override.

    Returns:
        RepoOntology: Loaded and validated RepoOS records.
    """
    return loading_module.load_repo_ontology_strict(root)


def validate_repo_ontology(
    ontology: Optional[RepoOntology] = None,
    *,
    root: Optional[Path] = None,
) -> Tuple[str, ...]:
    """Return semantic RepoOS validation issues.

    Args:
        ontology (Optional[RepoOntology]): Preloaded RepoOS payload.
        root (Optional[Path]): Repository root override used when ontology is not supplied.

    Returns:
        Tuple[str, ...]: Semantic RepoOS issues.
    """
    return validation_module.validate_repo_ontology(ontology, root=root)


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
    return view_module.compile_repo_ontology_view(ontology, root=root)


def render_repo_ontology_summary(payload: Mapping[str, object]) -> str:
    """Render one markdown summary from a compiled RepoOS view.

    Args:
        payload (Mapping[str, object]): Compiled RepoOS view.

    Returns:
        str: Markdown summary.
    """
    return view_module.render_repo_ontology_summary(payload)
