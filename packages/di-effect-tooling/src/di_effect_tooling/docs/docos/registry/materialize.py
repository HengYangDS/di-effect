"""DocOS registry materialization runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple

import di_effect_tooling.docs.docos.registry.cache as registry_sync_cache
import di_effect_tooling.docs.docos.registry.render as registry_render
import di_effect_tooling.docs.docos.registry.sync as registry_sync
from di_effect_compat.runtime.attrs import field
from di_effect_compat.runtime.attrs import frozen
from di_effect_stdlib.config.loaders.formats.toml import load_optional_toml_mapping
from di_effect_stdlib.io.text import read_lines
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.docs.runtime.mdformat import format_strict_markdown
from di_effect_tooling.docs.runtime.mdformat import resolve_mdformat_config_dir
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path
from di_effect_tooling.runtime.shape import mapping_or_empty
from di_effect_tooling.runtime.shape import optional_text

# ============================================================================
# Types and Constants
# ============================================================================

_REGISTRY_MD_LAST_UPDATED_PREFIX = '- **Last Updated**:'

# ============================================================================
# Public API
# ============================================================================


def materialize_registry(
    root: Path,
    *,
    ssot_root: str = registry_sync.DEFAULT_SSOT_ROOT,
    taxonomy: str = registry_sync.DEFAULT_TAXONOMY,
    registry: str = registry_sync.DEFAULT_REGISTRY,
    registry_md: str = registry_sync.DEFAULT_REGISTRY_MD,
    redirects: str = registry_sync.DEFAULT_REDIRECTS,
    source: str = registry_sync.DEFAULT_SOURCE,
    prune: bool = True,
    check: bool = False,
    paths: Optional[Sequence[Path]] = None,
) -> Dict[str, object]:
    """Synchronize and materialize the machine and human registry outputs."""
    root = root.resolve()
    (
        docs_root,
        taxonomy_path,
        registry_path,
        registry_md_path,
        redirects_path,
    ) = registry_sync.resolve_registry_sync_paths(
        root,
        ssot_root=ssot_root,
        taxonomy=taxonomy,
        registry=registry,
        registry_md=registry_md,
        redirects=redirects,
    )
    current_paths, scope_rel_paths, current_rel_paths = registry_sync.resolve_scope_state(
        root,
        docs_root,
        paths,
    )
    cache_context = _resolve_cache_context(
        root,
        current_paths=current_paths,
        scope_rel_paths=scope_rel_paths,
        current_rel_paths=current_rel_paths,
        taxonomy_path=taxonomy_path,
        redirects_path=redirects_path,
        registry_path=registry_path,
        registry_md_path=registry_md_path,
        source=source,
        prune=prune,
        check=check,
    )
    if cache_context.hit:
        return _summary(cached=True, document_count=0)

    documents, domains = registry_sync.synchronize_registry(
        docs_root,
        current_paths,
        taxonomy_path=taxonomy_path,
        registry_path=registry_path,
        registry_md_path=registry_md_path,
        redirects_path=redirects_path,
        source=source,
        prune=prune,
        scope_rel_paths=scope_rel_paths,
        current_rel_paths=current_rel_paths,
    )
    existing_updated = _existing_registry_updated(
        registry_path=registry_path,
        registry_md_path=registry_md_path,
    )
    registry_content, registry_md_content = _render_registry_outputs(
        root,
        documents=documents,
        domains=domains,
        registry_md_path=registry_md_path,
        updated=existing_updated,
    )
    if not _outputs_match(
        registry_path=registry_path,
        registry_content=registry_content,
        registry_md_path=registry_md_path,
        registry_md_content=registry_md_content,
    ):
        registry_content, registry_md_content = _render_registry_outputs(
            root,
            documents=documents,
            domains=domains,
            registry_md_path=registry_md_path,
            updated=None,
        )

    registry_changed, registry_written = _write_or_check(
        registry_path, registry_content, check=check
    )
    registry_md_changed, registry_md_written = _write_or_check(
        registry_md_path,
        registry_md_content,
        check=check,
    )
    changed_outputs = [
        path.as_posix()
        for changed, path in (
            (registry_changed, registry_written),
            (registry_md_changed, registry_md_written),
        )
        if changed
    ]
    if check and not changed_outputs:
        _update_cache_after_success(cache_context)
    return _summary(
        cached=False,
        document_count=len(documents),
        changed_outputs=changed_outputs,
        registry_changed=registry_changed,
        registry_md_changed=registry_md_changed,
    )


# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _CacheContext:
    enabled: bool
    hit: bool
    cache_path: Optional[Path] = None
    entries: Dict[str, object] = field(factory=dict)
    registry_path: Optional[Path] = None
    registry_md_path: Optional[Path] = None
    source: str = ''
    prune: bool = True
    scope_rel_paths: Tuple[str, ...] = ()
    fingerprint: Optional[str] = None


def _resolve_cache_context(  # noqa: PLR0913
    root: Path,
    *,
    current_paths: Sequence[Path],
    scope_rel_paths: Sequence[str],
    current_rel_paths: Set[str],
    taxonomy_path: Path,
    redirects_path: Path,
    registry_path: Path,
    registry_md_path: Path,
    source: str,
    prune: bool,
    check: bool,
) -> _CacheContext:
    if not check or not registry_sync_cache.resolve_cache_enabled():
        return _CacheContext(enabled=False, hit=False)
    fingerprint = registry_sync_cache.compute_fingerprint(
        root,
        current_paths=current_paths,
        scope_rel_paths=scope_rel_paths,
        current_rel_paths=current_rel_paths,
        taxonomy_path=taxonomy_path,
        redirects_path=redirects_path,
        registry_md_input_path=None,
        source=source,
        prune=prune,
    )
    output_fingerprints = registry_sync_cache.compute_output_fingerprints(
        [registry_path, registry_md_path]
    )
    cache_path = registry_sync_cache.resolve_cache_path(root)
    entries = registry_sync_cache.load_entries(cache_path)
    key = registry_sync_cache.cache_key(
        registry_path=registry_path,
        registry_md_path=registry_md_path,
        source=source,
        prune=prune,
        scope_rel_paths=scope_rel_paths,
    )
    hit = False
    if fingerprint and output_fingerprints is not None:
        entry = entries.get(key)
        if isinstance(entry, dict):
            entry_map = mapping_or_empty(entry)
            hit = (
                entry_map.get('fingerprint') == fingerprint
                and entry_map.get('outputs') == output_fingerprints
            )
    return _CacheContext(
        enabled=True,
        hit=hit,
        cache_path=cache_path,
        entries=entries,
        registry_path=registry_path,
        registry_md_path=registry_md_path,
        source=source,
        prune=prune,
        scope_rel_paths=tuple(scope_rel_paths),
        fingerprint=fingerprint,
    )


def _update_cache_after_success(context: _CacheContext) -> None:
    if not context.enabled or not context.fingerprint:
        return
    registry_path = context.registry_path
    registry_md_path = context.registry_md_path
    if not isinstance(registry_path, Path) or not isinstance(registry_md_path, Path):
        return
    cache_path = context.cache_path
    if cache_path is None:
        return
    output_fingerprints = registry_sync_cache.compute_output_fingerprints(
        [registry_path, registry_md_path]
    )
    if output_fingerprints is None:
        return
    registry_sync_cache.update_cache(
        cache_path,
        context.entries,
        registry_path=registry_path,
        registry_md_path=registry_md_path,
        source=context.source,
        prune=context.prune,
        scope_rel_paths=context.scope_rel_paths,
        fingerprint=context.fingerprint,
        output_fingerprints=output_fingerprints,
    )


def _render_registry_outputs(
    root: Path,
    *,
    documents: Sequence[dict],
    domains: Sequence[dict],
    registry_md_path: Path,
    updated: Optional[str],
) -> Tuple[str, str]:
    registry_content = registry_render.render_registry_toml(
        documents=documents,
        domains=domains,
        updated=updated,
    )
    registry_md_content = registry_render.render_registry_md(
        documents=documents,
        domains=domains,
        updated=updated,
    )
    return (
        registry_content,
        format_strict_markdown(
            registry_md_path,
            registry_md_content,
            config_dir=resolve_mdformat_config_dir(root),
        ),
    )


def _outputs_match(
    *,
    registry_path: Path,
    registry_content: str,
    registry_md_path: Path,
    registry_md_content: str,
) -> bool:
    return (
        _current_text(registry_path) == registry_content
        and _current_text(registry_md_path) == registry_md_content
    )


def _existing_registry_updated(
    *,
    registry_path: Path,
    registry_md_path: Path,
) -> Optional[str]:
    payload = load_optional_toml_mapping(registry_path)
    meta = mapping_or_empty(payload.get('meta'))
    updated = optional_text(meta.get('updated'))
    if updated:
        return updated
    if not registry_md_path.is_file():
        return None
    for line in read_lines(registry_md_path, encoding='utf-8'):
        if line.startswith(_REGISTRY_MD_LAST_UPDATED_PREFIX):
            return optional_text(line[len(_REGISTRY_MD_LAST_UPDATED_PREFIX) :])
    return None


def _write_or_check(path: Path, content: str, *, check: bool) -> Tuple[bool, Path]:
    current = _current_text(path)
    changed = current != content
    if not check and changed:
        write_text_path(path, content, encoding='utf-8')
        return False, path
    return changed, path


def _current_text(path: Path) -> str:
    return read_text(path, encoding='utf-8') if path.is_file() else ''


def _summary(
    *,
    cached: bool,
    document_count: int,
    changed_outputs: Optional[Sequence[str]] = None,
    registry_changed: bool = False,
    registry_md_changed: bool = False,
) -> Dict[str, object]:
    return {
        'cached': cached,
        'document_count': document_count,
        'changed_outputs': list(changed_outputs or []),
        'registry_changed': registry_changed,
        'registry_md_changed': registry_md_changed,
    }
