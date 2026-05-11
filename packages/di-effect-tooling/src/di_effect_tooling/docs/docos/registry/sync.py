"""DocOS registry synchronization runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple

from di_effect_stdlib.config.loaders.formats.toml import load_optional_toml_mapping
from di_effect_tooling.docs.docos.control_plane import iter_registry_documents
from di_effect_tooling.docs.docos.control_plane import load_redirect_entries
from di_effect_tooling.docs.docos.registry.documents import load_registry_md
from di_effect_tooling.docs.docos.registry.documents import sync_documents
from di_effect_tooling.docs.runtime.paths import resolve_doc_paths
from di_effect_tooling.repo.paths.strings import normalize_rel_path
from di_effect_tooling.runtime.shape import mapping_sequence

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_SSOT_ROOT = 'docs'
DEFAULT_TAXONOMY = 'docs/_meta/taxonomy.toml'
DEFAULT_REGISTRY = 'docs/_meta/registry.toml'
DEFAULT_REGISTRY_MD = 'docs/operations/registry-guide.md'
DEFAULT_REDIRECTS = 'docs/_meta/redirects.toml'
DEFAULT_SOURCE = 'filesystem'

# ============================================================================
# Public API
# ============================================================================


def resolve_registry_sync_paths(
    root: Path,
    *,
    ssot_root: str = DEFAULT_SSOT_ROOT,
    taxonomy: str = DEFAULT_TAXONOMY,
    registry: str = DEFAULT_REGISTRY,
    registry_md: str = DEFAULT_REGISTRY_MD,
    redirects: str = DEFAULT_REDIRECTS,
) -> Tuple[Path, Path, Path, Path, Path]:
    """Resolve all registry-sync paths from repo-relative defaults."""
    return (
        _resolve(root, ssot_root),
        _resolve(root, taxonomy),
        _resolve(root, registry),
        _resolve(root, registry_md),
        _resolve(root, redirects),
    )


def collect_paths(root: Path, docs_root: Path) -> List[Path]:
    """Collect Markdown files that belong to the DocOS registry."""
    return resolve_doc_paths(docs_root, repo_root=root)


def resolve_scope_state(
    root: Path,
    docs_root: Path,
    paths: Optional[Sequence[Path]],
) -> Tuple[List[Path], List[str], Set[str]]:
    """Resolve scoped registry-sync inputs, preserving missing requested docs."""
    if not paths:
        current_paths = collect_paths(root, docs_root)
        current_rel_paths = {_to_docs_rel_path(root, docs_root, path) for path in current_paths}
        return current_paths, [], current_rel_paths
    scope_rel_paths = [_scope_rel_path(root, docs_root, path) for path in paths]
    current_paths = [docs_root / rel_path for rel_path in scope_rel_paths]
    current_paths = [path for path in current_paths if path.is_file()]
    current_rel_paths = collect_existing_scope_rel_paths(docs_root, scope_rel_paths)
    return sorted(current_paths), scope_rel_paths, current_rel_paths


def collect_existing_scope_rel_paths(docs_root: Path, scope_rel_paths: Sequence[str]) -> Set[str]:
    """Return existing docs-relative paths from a requested sync scope."""
    existing = set()
    for rel_path in scope_rel_paths:
        if (docs_root / rel_path).is_file():
            existing.add(rel_path)
    return existing


def synchronize_registry(
    ssot_root: Path,
    current_paths: Sequence[Path],
    *,
    taxonomy_path: Path,
    registry_path: Path,
    registry_md_path: Path,
    redirects_path: Path,
    source: str,
    prune: bool,
    scope_rel_paths: Optional[Sequence[str]] = None,
    current_rel_paths: Optional[Set[str]] = None,
) -> Tuple[List[dict], List[dict]]:
    """Return synchronized registry documents and taxonomy domains."""
    domains = load_domains(taxonomy_path)
    existing = load_existing_registry(
        registry_path=registry_path,
        registry_md_path=registry_md_path,
        source=source,
    )
    redirects = load_redirect_entries(redirects_path)
    documents = sync_documents(
        existing=existing,
        current_paths=current_paths,
        domains=domains,
        ssot_root=ssot_root,
        prune=prune,
        redirects=redirects,
        scope_rel_paths=scope_rel_paths,
        current_rel_paths=current_rel_paths,
    )
    return documents, domains


def load_domains(path: Path) -> List[dict]:
    """Load taxonomy domains with a root fallback."""
    payload = load_optional_toml_mapping(path)
    domains = [dict(item) for item in mapping_sequence(payload.get('domains'))]
    if domains:
        return domains
    return [{'code': 'ROOT', 'name': 'Root', 'prefixes': ['']}]


def load_existing_registry(
    *,
    registry_path: Path,
    registry_md_path: Path,
    source: str,
) -> dict:
    """Load existing registry rows from machine TOML or Markdown guide."""
    if source == 'registry-md':
        return load_registry_md(registry_md_path)
    payload = load_optional_toml_mapping(registry_path)
    documents = iter_registry_documents(payload)
    if documents:
        return {normalize_rel_path(str(item.get('path', ''))): item for item in documents}
    return load_registry_md(registry_md_path)


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve(root: Path, value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else root / path


def _scope_rel_path(root: Path, docs_root: Path, path: Path) -> str:
    raw = normalize_rel_path(path.as_posix())
    if path.is_absolute():
        try:
            return path.resolve().relative_to(docs_root.resolve()).as_posix()
        except ValueError:
            return raw
    docs_prefix = normalize_rel_path(docs_root.relative_to(root).as_posix()) + '/'
    return raw[len(docs_prefix) :] if raw.startswith(docs_prefix) else raw


def _to_docs_rel_path(root: Path, docs_root: Path, path: Path) -> str:
    _ = root
    try:
        return path.resolve().relative_to(docs_root.resolve()).as_posix()
    except ValueError:
        return normalize_rel_path(path.as_posix())
