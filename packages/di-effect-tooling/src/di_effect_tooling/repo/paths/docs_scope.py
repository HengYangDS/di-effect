"""Repository documentation-scope path helpers.

Responsibility: define canonical docs-root and SSOT scope rules shared across repo tooling.
Usage: import from repo tooling or DocOS runtime when only docs path semantics are needed.
Boundary: path normalization and directory resolution only; no filesystem scans.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional
from typing import Tuple

from di_effect_tooling.repo.layout.workspace import DOCS_DIRNAME
from di_effect_tooling.repo.paths.strings import normalize_repo_path
from di_effect_tooling.repo.runtime.paths.root import repo_root as repo_root_source

# ============================================================================
# Types and Constants
# ============================================================================

_SSOT_DOMAIN_DIRNAMES = ('architecture', 'guides', 'adr', 'dec', 'planning')

# ============================================================================
# Public API
# ============================================================================


def resolve_docs_root(root_value: str, *, repo_root: Optional[Path] = None) -> Path:
    """Resolve a docs root relative to the repository."""
    base = repo_root or repo_root_source()
    candidate = Path(root_value)
    if candidate.is_absolute():
        return candidate
    return (base / candidate).resolve()


def ssot_domain_prefixes(*, docs_dirname: str = DOCS_DIRNAME) -> Tuple[str, ...]:
    """Return repo-relative prefixes that belong to the governed SSOT doc surface."""
    return tuple(f'{docs_dirname}/{name}/' for name in _SSOT_DOMAIN_DIRNAMES)


def is_ssot_doc_path(path: str, *, docs_dirname: str = DOCS_DIRNAME) -> bool:
    """Return whether a repo-relative path belongs to the governed SSOT doc surface."""
    normalized = normalize_repo_path(path)
    return normalized.startswith(ssot_domain_prefixes(docs_dirname=docs_dirname))


def resolve_ssot_roots(
    *, repo_root: Optional[Path] = None, docs_root: Optional[Path] = None
) -> Tuple[Path, ...]:
    """Resolve the current SSOT root directories under the docs surface."""
    resolved_docs_root = docs_root or resolve_docs_root(DOCS_DIRNAME, repo_root=repo_root)
    roots = [
        (resolved_docs_root / name).resolve()
        for name in _SSOT_DOMAIN_DIRNAMES
        if (resolved_docs_root / name).is_dir()
    ]
    return tuple(roots)
