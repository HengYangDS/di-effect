#!/usr/bin/env python
"""Sync SSOT control-plane registry from the canonical filesystem source."""

# ============================================================================
# Imports
# ============================================================================

import re
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple

import di_effect_tooling.docs.registry_sync_cache as registry_sync_cache
from di_effect_compat.toml import tomllib
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.check_reporting import emit_check_skip
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.docs.control_plane import load_redirect_entries
from di_effect_tooling.docs.control_plane import resolve_redirect_target
from di_effect_tooling.docs.control_plane import resolve_repo_path
from di_effect_tooling.docs.control_plane import utc_today
from di_effect_tooling.docs.control_plane import utc_today_iso
from di_effect_tooling.docs.mdformat import format_markdown
from di_effect_tooling.docs.mdformat import resolve_mdformat_config_dir
from di_effect_tooling.docs.paths import is_translation_backup
from di_effect_tooling.docs.paths import resolve_doc_paths
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.paths.output import ensure_output_file
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DOC_REGISTRY_SYNC_CACHE_ENV = registry_sync_cache.DOC_REGISTRY_SYNC_CACHE_ENV
DEFAULT_SSOT_ROOT = 'docs'
DEFAULT_TAXONOMY = 'docs/_meta/taxonomy.toml'
DEFAULT_REGISTRY = 'docs/_meta/registry.toml'
DEFAULT_REGISTRY_MD = 'docs/operations/registry-guide.md'
DEFAULT_REDIRECTS = 'docs/_meta/redirects.toml'
DOC_ID_RE = re.compile(r'^DOC-([A-Z]+)-(\d+)$')

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Sync SSOT control-plane registry from the canonical filesystem source.',
    add_completion=False,
)

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Markdown files or directories to sync incrementally.',
)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    paths: List[Path] = PATHS_ARGUMENT,
    ssot_root: str = typer.Option(DEFAULT_SSOT_ROOT, '--ssot-root', help='SSOT root.'),
    taxonomy: str = typer.Option(DEFAULT_TAXONOMY, '--taxonomy', help='Taxonomy TOML path.'),
    registry: str = typer.Option(DEFAULT_REGISTRY, '--registry', help='Registry TOML path.'),
    registry_md: str = typer.Option(
        DEFAULT_REGISTRY_MD,
        '--registry-md',
        help='Legacy REGISTRY markdown path.',
    ),
    redirects: str = typer.Option(
        DEFAULT_REDIRECTS,
        '--redirects',
        help='Redirect TOML path used to preserve registry identity across path moves.',
    ),
    source: str = typer.Option(
        'filesystem',
        '--source',
        help='Sync source: filesystem (default) or registry-md compatibility mode.',
    ),
    prune: bool = typer.Option(True, '--prune/--no-prune', help='Prune missing entries.'),
    check: bool = typer.Option(False, '--check', help='Check mode (no writes).'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run control-plane sync."""
    args = SimpleNamespace(
        ssot_root=ssot_root,
        taxonomy=taxonomy,
        registry=registry,
        registry_md=registry_md,
        redirects=redirects,
        source=source,
        prune=prune,
        check=check,
        paths=paths,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace) -> int:
    """Run registry synchronization from the selected source."""
    root = repo_root()
    config_dir = resolve_mdformat_config_dir(root)
    ssot_root = resolve_repo_path(root, args.ssot_root)
    taxonomy_path = resolve_repo_path(root, args.taxonomy)
    registry_path = resolve_repo_path(root, args.registry)
    registry_md_path = resolve_repo_path(root, args.registry_md)
    redirects_path = resolve_repo_path(root, getattr(args, 'redirects', DEFAULT_REDIRECTS))

    if args.source not in {'registry-md', 'filesystem'}:
        emit_line('source must be registry-md or filesystem', file=sys.stderr)
        return 2
    if not taxonomy_path.exists():
        emit_line('taxonomy not found: {0}'.format(taxonomy_path), file=sys.stderr)
        return 2

    scope = _resolve_scope(root, ssot_root, getattr(args, 'paths', None))
    if scope is None:
        current_paths = _collect_paths(ssot_root)
        scope_rel_paths: List[str] = []
        current_rel_paths = {path.relative_to(ssot_root).as_posix() for path in current_paths}
    else:
        current_paths, scope_rel_paths = scope
        current_rel_paths = _collect_existing_scope_rel_paths(ssot_root, scope_rel_paths)

    cache_path: Optional[Path] = None
    cache_entries = None
    fingerprint: Optional[str] = None
    output_fingerprints: Optional[Dict[str, str]] = None
    registry_md_input_path = registry_md_path if args.source == 'registry-md' else None
    if args.check and registry_sync_cache.resolve_cache_enabled():
        cache_path = registry_sync_cache.resolve_cache_path(root)
        cache_entries = registry_sync_cache.load_entries(cache_path)
        fingerprint = registry_sync_cache.compute_fingerprint(
            root,
            current_paths=current_paths,
            scope_rel_paths=scope_rel_paths,
            current_rel_paths=current_rel_paths,
            taxonomy_path=taxonomy_path,
            redirects_path=redirects_path,
            registry_md_input_path=registry_md_input_path,
            source=args.source,
            prune=args.prune,
        )
        output_fingerprints = registry_sync_cache.compute_output_fingerprints(
            [registry_path, registry_md_path]
        )
        cached = (
            cache_entries.get(
                registry_sync_cache.cache_key(
                    registry_path=registry_path,
                    registry_md_path=registry_md_path,
                    source=args.source,
                    prune=args.prune,
                    scope_rel_paths=scope_rel_paths,
                ),
                {},
            )
            if fingerprint
            else {}
        )
        if (
            fingerprint
            and output_fingerprints is not None
            and isinstance(cached, dict)
            and cached.get('fingerprint') == fingerprint
            and cached.get('outputs') == output_fingerprints
        ):
            emit_check_skip('DocOS registry sync', reason='cache hit')
            return 0

    taxonomy = tomllib.loads(read_text(taxonomy_path, encoding='utf-8'))
    domains = _load_domains(taxonomy)
    existing = _load_existing_registry(registry_path)
    if args.source == 'registry-md' and registry_md_path.exists():
        existing.update(_load_registry_md(registry_md_path))
    redirects = load_redirect_entries(redirects_path) if redirects_path.is_file() else []

    if scope_rel_paths:
        documents = _sync_documents(
            existing,
            current_paths,
            domains,
            prune=args.prune,
            redirects=redirects,
            scope_rel_paths=scope_rel_paths,
            current_rel_paths=current_rel_paths,
        )
    else:
        documents = _sync_documents(
            existing,
            current_paths,
            domains,
            prune=args.prune,
            redirects=redirects,
        )
    toml_output = _render_registry_toml(documents, domains)
    md_output = _render_registry_md(documents, domains)
    md_output = format_markdown(registry_md_path, md_output, config_dir=config_dir)
    registry_changed = _write_or_check(registry_path, toml_output, check=args.check)
    registry_md_changed = _write_or_check(registry_md_path, md_output, check=args.check)
    if args.check and (registry_changed or registry_md_changed):
        return 1
    if (
        args.check
        and cache_path is not None
        and cache_entries is not None
        and fingerprint
        and output_fingerprints is not None
    ):
        registry_sync_cache.update_cache(
            cache_path,
            cache_entries,
            registry_path=registry_path,
            registry_md_path=registry_md_path,
            source=args.source,
            prune=args.prune,
            scope_rel_paths=scope_rel_paths,
            fingerprint=fingerprint,
            output_fingerprints=output_fingerprints,
        )
    emit_line('DocOS registry sync complete: {0} entries'.format(len(documents)))
    return 0


def _load_domains(payload: dict) -> List[dict]:
    """Load domain definitions from taxonomy payload."""
    domains = []
    for item in payload.get('domains', []):
        if not isinstance(item, dict):
            continue
        code = str(item.get('code', '')).strip()
        if not code:
            continue
        prefixes = item.get('prefixes', [])
        if not isinstance(prefixes, list):
            prefixes = []
        domains.append(
            {
                'code': code,
                'name': str(item.get('name', code)),
                'prefixes': [str(prefix) for prefix in prefixes],
            }
        )
    return domains


def _load_existing_registry(path: Path) -> Dict[str, dict]:
    """Load existing registry TOML entries keyed by relative path."""
    if not path.exists():
        return {}
    payload = tomllib.loads(read_text(path, encoding='utf-8'))
    data: Dict[str, dict] = {}
    for item in payload.get('documents', []):
        if not isinstance(item, dict):
            continue
        rel = str(item.get('path', '')).strip().replace('\\', '/')
        if rel:
            data[rel] = dict(item)
    return data


def _load_registry_md(path: Path) -> Dict[str, dict]:
    """Load legacy registry markdown rows as document entries."""
    entries: Dict[str, dict] = {}
    for line in read_text(path, encoding='utf-8-sig').splitlines():
        if not line.startswith('|'):
            continue
        parts = [part.strip() for part in line.strip().strip('|').split('|')]
        if len(parts) < 5:
            continue
        if parts[0] in {'Doc ID', '---'} or parts[0].startswith('---'):
            continue
        doc_id, rel_path, role, status, notes = parts[:5]
        rel = _extract_registry_rel_path(rel_path)
        if not rel:
            continue
        entries[rel] = {
            'doc_id': doc_id,
            'path': rel,
            'type': _normalize_type(role),
            'status': status.lower(),
            'owner': 'architecture-committee',
            'notes': notes,
        }
    return entries


def _redirected_existing_documents(
    existing: Mapping[str, dict],
    redirects: Sequence[dict],
) -> Dict[str, dict]:
    """Return existing registry rows re-keyed through redirect rules.

    This preserves document identity when a canonical path changes but the old path is still
    represented in the tracked redirect inventory.
    """
    aliased: Dict[str, dict] = {}
    for rel, entry in existing.items():
        redirected = resolve_redirect_target(rel, redirects)
        normalized = str(redirected or '').strip().replace('\\', '/')
        if not normalized or normalized == rel:
            continue
        aliased.setdefault(normalized, dict(entry))
    return aliased


def _normalize_type(value: str) -> str:
    """Normalize legacy role/type strings to registry type values."""
    raw = value.strip().lower()
    mapping = {
        'index': 'index',
        'spec': 'spec',
        'appendix': 'appendix',
        'planning': 'plan',
        'template': 'template',
        'audit': 'report',
        'registry': 'reference',
        'adr': 'decision',
        'notice': 'reference',
    }
    return mapping.get(raw, raw or 'reference')


def _collect_paths(ssot_root: Path) -> List[Path]:
    """Collect markdown document paths under SSOT root."""
    return sorted(resolve_doc_paths(ssot_root, repo_root=repo_root()))


def _collect_rel_paths(ssot_root: Path) -> Set[str]:
    """Collect docs-root-relative markdown paths under SSOT root."""
    return {path.relative_to(ssot_root).as_posix() for path in _collect_paths(ssot_root)}


def _collect_existing_scope_rel_paths(ssot_root: Path, rel_paths: Sequence[str]) -> Set[str]:
    """Collect existing docs-root-relative markdown paths for one scoped request set."""
    existing: Set[str] = set()
    for rel in rel_paths:
        normalized = str(rel or '').strip().replace('\\', '/')
        if not normalized:
            continue
        if (ssot_root / normalized).is_file():
            existing.add(normalized)
    return existing


def _resolve_scope(
    repo: Path,
    ssot_root: Path,
    paths: Optional[Sequence[Path]],
) -> Optional[Tuple[List[Path], List[str]]]:
    """Resolve scoped sync inputs to existing files plus explicit relative paths."""
    requested = [Path(item) for item in (paths or [])]
    if not requested:
        return None
    resolved = sorted(resolve_doc_paths(ssot_root, paths=requested, repo_root=repo))
    rel_paths: List[str] = []
    seen = set()
    for item in requested:
        rel_path = _normalize_scope_rel_path(repo, ssot_root, item)
        if not rel_path or rel_path in seen:
            continue
        seen.add(rel_path)
        rel_paths.append(rel_path)
    for path in resolved:
        rel_path = path.relative_to(ssot_root).as_posix()
        if rel_path in seen:
            continue
        seen.add(rel_path)
        rel_paths.append(rel_path)
    return resolved, rel_paths


def _normalize_scope_rel_path(repo: Path, ssot_root: Path, value: Path) -> Optional[str]:
    """Normalize one repo-relative or docs-root-relative scope input to docs-root-relative."""
    raw = str(value or '').strip().replace('\\', '/')
    if not raw:
        return None
    repo_rel = raw.lstrip('./')
    repo_prefix = ssot_root.relative_to(repo).as_posix().strip('/')
    if Path(raw).is_absolute():
        absolute = Path(raw).resolve()
        try:
            repo_rel = absolute.relative_to(repo.resolve()).as_posix()
        except ValueError:
            try:
                return absolute.relative_to(ssot_root.resolve()).as_posix()
            except ValueError:
                return None
    if repo_rel == repo_prefix:
        return None
    if repo_rel.startswith(repo_prefix + '/'):
        repo_rel = repo_rel[len(repo_prefix) + 1 :]
    if not repo_rel.lower().endswith('.md'):
        return None
    rel_path = Path(repo_rel)
    if is_translation_backup(rel_path):
        return None
    return rel_path.as_posix()


def _build_document_record(
    rel: str,
    path: Path,
    current: Optional[dict],
    domains: Sequence[dict],
    max_ids: Dict[str, int],
) -> dict:
    """Build one synchronized registry record for a current markdown document."""
    record = dict(current or {})
    domain = _resolve_domain(rel, domains)
    doc_id = str(record.get('doc_id', '')).strip()
    if not _is_reusable_doc_id(doc_id, domain):
        doc_id = _allocate_doc_id(domain, max_ids)
    return {
        'doc_id': doc_id,
        'path': rel,
        'title': _extract_title(path),
        'type': str(record.get('type') or _infer_type(rel)).lower(),
        'domain': domain,
        'status': str(record.get('status') or 'active').lower(),
        'owner': str(record.get('owner') or _infer_owner(domain)),
        'review_after': str(record.get('review_after') or _default_review_date()),
        'source_of_truth': bool(record.get('source_of_truth', True)),
        'notes': str(record.get('notes', '')),
    }


def _sync_documents(
    existing: Dict[str, dict],
    current_paths: Sequence[Path],
    domains: Sequence[dict],
    *,
    prune: bool,
    redirects: Sequence[dict] = (),
    scope_rel_paths: Optional[Sequence[str]] = None,
    current_rel_paths: Optional[Set[str]] = None,
) -> List[dict]:
    """Build synchronized document records from current filesystem state."""
    root = resolve_repo_path(repo_root(), DEFAULT_SSOT_ROOT)
    max_ids = _max_ids(existing.values())
    redirected_existing = _redirected_existing_documents(existing, redirects)
    if scope_rel_paths is None:
        docs: Dict[str, dict] = {}
        for path in current_paths:
            rel = path.relative_to(root).as_posix()
            docs[rel] = _build_document_record(
                rel,
                path,
                existing.get(rel) or redirected_existing.get(rel),
                domains,
                max_ids,
            )
        if not prune:
            for rel, value in existing.items():
                if rel not in docs:
                    docs[rel] = dict(value)
        return [docs[key] for key in sorted(docs.keys())]

    docs = {rel: dict(value) for rel, value in existing.items()}
    current_path_map = {path.relative_to(root).as_posix(): path for path in current_paths}
    known_current_rel_paths = set(current_rel_paths or current_path_map.keys())
    for rel in scope_rel_paths:
        if rel in known_current_rel_paths:
            path = current_path_map.get(rel)
            if path is None:
                path = root / rel
            docs[rel] = _build_document_record(
                rel,
                path,
                existing.get(rel) or redirected_existing.get(rel),
                domains,
                max_ids,
            )
            continue
        if prune:
            docs.pop(rel, None)

    return [docs[key] for key in sorted(docs.keys())]


def _allocate_doc_id(domain: str, max_ids: Dict[str, int]) -> str:
    """Allocate the next numeric doc id for a domain."""
    next_id = max_ids.get(domain, 0) + 1
    max_ids[domain] = next_id
    return 'DOC-{0}-{1:03d}'.format(domain, next_id)


def _max_ids(entries: Sequence[dict]) -> Dict[str, int]:
    """Return highest numeric doc id per domain code."""
    result: Dict[str, int] = {}
    for item in entries:
        match = DOC_ID_RE.match(str(item.get('doc_id', '')).strip())
        if not match:
            continue
        code, number = match.groups()
        num = int(number)
        if num > result.get(code, 0):
            result[code] = num
    return result


def _is_reusable_doc_id(doc_id: str, domain: str) -> bool:
    """Return whether an existing doc id can be reused for the resolved domain."""
    match = DOC_ID_RE.match(doc_id)
    if not match:
        return False
    code, _number = match.groups()
    return code == domain


def _resolve_domain(rel_path: str, domains: Sequence[dict]) -> str:
    """Resolve domain code for a relative path using prefix specificity."""
    best: Tuple[int, str] = (-1, 'ROOT')
    for item in domains:
        code = str(item.get('code', 'ROOT'))
        for prefix in item.get('prefixes', []):
            value = str(prefix)
            if value and rel_path.startswith(value) and len(value) > best[0]:
                best = (len(value), code)
            if not value and best[0] < 0:
                best = (0, code)
    return best[1]


def _extract_title(path: Path) -> str:
    """Extract document title from first H1 heading, or filename stem."""
    for line in read_text(path, encoding='utf-8-sig').splitlines():
        text = line.strip()
        if text.startswith('# '):
            return text[2:].strip()
    return path.stem


def _infer_type(rel_path: str) -> str:
    """Infer document type from path conventions."""
    rel = rel_path.lower()
    name = Path(rel_path).name
    if name == 'README.md':
        return 'index'
    if '/planning/' in rel:
        return 'plan'
    if '/reports/' in rel:
        return 'report'
    if '/templates/' in rel:
        return 'template'
    if '/guides/' in rel:
        return 'guide'
    if '/adr/' in rel and name.startswith('ADR-'):
        return 'decision'
    return 'spec'


def _infer_owner(domain: str) -> str:
    """Infer default owner from domain code."""
    if domain == 'CORE':
        return 'core-maintainers'
    if domain == 'GUIDE':
        return 'docs-maintainers'
    if domain == 'DATA':
        return 'data-platform-maintainers'
    return 'architecture-committee'


def _default_review_date() -> str:
    """Return default review date at year end."""
    return '{0}-12-31'.format(utc_today().year)


def _render_registry_toml(documents: Sequence[dict], domains: Sequence[dict]) -> str:
    """Render registry payload as normalized TOML text."""
    lines: List[str] = [
        '[meta]',
        'version = 1',
        'status = "active"',
        'owner = "architecture-committee"',
        'updated = "{0}"'.format(utc_today_iso()),
        'source = "docos"',
        '',
    ]
    for item in domains:
        lines.extend(
            [
                '[[domains]]',
                'code = "{0}"'.format(_escape(str(item.get('code', 'ROOT')))),
                'name = "{0}"'.format(_escape(str(item.get('name', '')))),
                'prefixes = {0}'.format(_render_list(item.get('prefixes', []))),
                '',
            ]
        )
    for doc in documents:
        lines.extend(
            [
                '[[documents]]',
                'doc_id = "{0}"'.format(_escape(str(doc.get('doc_id', '')))),
                'path = "{0}"'.format(_escape(str(doc.get('path', '')))),
                'title = "{0}"'.format(_escape(str(doc.get('title', '')))),
                'type = "{0}"'.format(_escape(str(doc.get('type', 'spec')))),
                'domain = "{0}"'.format(_escape(str(doc.get('domain', 'ROOT')))),
                'status = "{0}"'.format(_escape(str(doc.get('status', 'active')))),
                'owner = "{0}"'.format(_escape(str(doc.get('owner', 'architecture-committee')))),
                'review_after = "{0}"'.format(_escape(str(doc.get('review_after', '')))),
                'source_of_truth = {0}'.format(
                    'true' if doc.get('source_of_truth', True) else 'false'
                ),
                'notes = "{0}"'.format(_escape(str(doc.get('notes', '')))),
                '',
            ]
        )
    return '\n'.join(lines).rstrip() + '\n'


def _render_registry_md(documents: Sequence[dict], domains: Sequence[dict]) -> str:
    """Render a human-readable registry markdown view from canonical TOML data."""
    lines: List[str] = [
        '# REGISTRY - Document Registry (SSOT)',
        '',
        '- **Last Updated**: {0}'.format(utc_today_iso()),
        '- **Status**: Active',
        '- **Role**: SSOT registry view',
        '- **Owner**: Architecture Committee',
        '- **Reference map**: [SSOT Index](../README.md)',
        '',
        '## Purpose',
        '',
        '> **Section Goal**: Provide a single human-readable registry view for SSOT docs.',
        '',
        'The canonical machine-readable source of truth is [`docs/_meta/registry.toml`](../_meta/registry.toml).',
        '`REGISTRY.md` is a derived view generated from that registry and must not be edited by hand.',
        '',
        '---',
        '',
        '## Doc ID Scheme',
        '',
        '> **Section Goal**: Define stable identifiers that do not change on rename.',
        '',
        '| Code | Domain | Example | Notes |',
        '| ---- | ------ | ------- | ----- |',
    ]
    for item in domains:
        code = str(item.get('code', 'ROOT'))
        name = str(item.get('name', code))
        lines.append(
            '| {0} | {1} | `DOC-{0}-001` | Path/domain mapping from taxonomy |'.format(code, name)
        )
    lines.extend(
        [
            '',
            'Rules:',
            '',
            '- Doc IDs are stable; never reuse or renumber them.',
            '- File names may change, but Doc IDs remain fixed.',
            '- Update the TOML registry and regenerate this view instead of editing tables manually.',
            '',
            '---',
            '',
            '## Domain Map (Path Prefixes)',
            '',
            '> **Section Goal**: Provide a single SSOT map from path prefixes to domains.',
            '',
            '| Code | Path Prefix | Example |',
            '| ---- | ----------- | ------- |',
        ]
    )
    for item in domains:
        code = str(item.get('code', 'ROOT'))
        prefixes = item.get('prefixes', [])
        if not isinstance(prefixes, list) or not prefixes:
            prefixes = ['']
        example = _domain_example(prefixes[0], documents)
        for prefix in prefixes:
            display_prefix = str(prefix or '').strip() or '(root)'
            lines.append('| {0} | {1} | {2} |'.format(code, display_prefix, example))
    lines.extend(
        [
            '',
            'Rules:',
            '',
            '- Longest prefix wins when multiple prefixes match.',
            '- Domain ownership and prefixes are defined in [`docs/_meta/taxonomy.toml`](../_meta/taxonomy.toml).',
            '',
            '---',
            '',
            '## Governance',
            '',
            '> **Section Goal**: Enforce SSOT, MECE, and deterministic updates.',
            '',
            '- Every active managed document in the governed docs surface must appear in the TOML registry.',
            '- Index files are views; they must not introduce new sources of truth.',
            '- Prefer linking to canonical files; use [`docs/_meta/redirects.toml`](../_meta/redirects.toml) for migration compatibility.',
            '- Status values in this view are derived from the canonical registry records.',
            '',
            '---',
            '',
            '## Registry',
            '',
        ]
    )
    grouped = _group_documents_by_domain(documents)
    for item in domains:
        code = str(item.get('code', 'ROOT'))
        docs = grouped.get(code, [])
        if not docs:
            continue
        lines.extend(
            [
                '### {0}'.format(str(item.get('name', code))),
                '',
                '| Doc ID | Path | Role | Status | Notes |',
                '| ------ | ---- | ---- | ------ | ----- |',
            ]
        )
        for doc in docs:
            lines.append(
                '| {0} | {1} | {2} | {3} | {4} |'.format(
                    _escape_md_cell(str(doc.get('doc_id', ''))),
                    _render_registry_doc_link(str(doc.get('path', ''))),
                    _escape_md_cell(_display_role(str(doc.get('type', 'reference')))),
                    _escape_md_cell(_display_status(str(doc.get('status', 'active')))),
                    _escape_md_cell(str(doc.get('notes', ''))),
                )
            )
        lines.append('')
    lines.extend(
        [
            '---',
            '',
            '## Version History',
            '',
            '| Version | Date | Summary |',
            '| ------- | ---- | ------- |',
            '| 1.0 | {0} | Regenerated from [`docs/_meta/registry.toml`](../_meta/registry.toml) and [`docs/_meta/taxonomy.toml`](../_meta/taxonomy.toml). |'.format(
                utc_today_iso()
            ),
        ]
    )
    return '\n'.join(lines).rstrip() + '\n'


def _render_list(values: Sequence[str]) -> str:
    """Render a TOML array of escaped string values."""
    items = ['"{0}"'.format(_escape(str(value))) for value in values]
    return '[{0}]'.format(', '.join(items))


def _escape(value: str) -> str:
    """Escape TOML string content for quotes and backslashes."""
    return value.replace('\\', '\\\\').replace('"', '\\"')


def _display_role(value: str) -> str:
    """Return display label for registry type/role."""
    mapping = {
        'appendix': 'Appendix',
        'checklist': 'Checklist',
        'decision': 'ADR',
        'guide': 'Guide',
        'index': 'Index',
        'plan': 'Planning',
        'reference': 'Reference',
        'report': 'Audit',
        'spec': 'Spec',
        'template': 'Template',
    }
    raw = str(value).strip().lower()
    return mapping.get(raw, raw.title() if raw else 'Reference')


def _display_status(value: str) -> str:
    """Return title-cased registry status label."""
    raw = str(value).strip()
    return raw[:1].upper() + raw[1:] if raw else 'Active'


def _domain_example(prefix: str, documents: Sequence[dict]) -> str:
    """Return a representative example path for one domain prefix."""
    normalized = str(prefix or '').strip()
    for doc in documents:
        path = str(doc.get('path', '')).strip()
        if normalized and path.startswith(normalized):
            return _render_registry_doc_link(path)
        if not normalized and '/' not in path:
            return _render_registry_doc_link(path)
    return ''


def _group_documents_by_domain(documents: Sequence[dict]) -> Dict[str, List[dict]]:
    """Group registry documents by domain code."""
    grouped: Dict[str, List[dict]] = {}
    for item in documents:
        domain = str(item.get('domain', 'ROOT')).strip() or 'ROOT'
        grouped.setdefault(domain, []).append(item)
    return grouped


def _escape_md_cell(value: str) -> str:
    """Escape markdown table cell content."""
    return value.replace('|', '\\|').replace('\n', ' ')


def _render_registry_doc_link(value: str) -> str:
    """Render one docs-root-relative path as a markdown link from registry-guide.md."""
    raw = str(value).strip().replace('\\', '/')
    if not raw:
        return ''
    target = '../{0}'.format(raw.lstrip('/'))
    return '[`{0}`]({1})'.format(_escape_md_cell(raw), target)


def _extract_registry_rel_path(value: str) -> str:
    """Extract docs-root-relative path text from a plain or linked registry table cell."""
    raw = str(value).strip()
    match = re.match(r'^\[(?P<label>.+?)\]\((?P<target>.+?)\)$', raw)
    if not match:
        return raw.replace('\\', '/').strip()
    label = match.group('label').strip().strip('`').replace('\\', '/')
    if label.endswith('.md'):
        return label
    target = match.group('target').strip().replace('\\', '/')
    if target.startswith('../'):
        return target[3:].strip()
    return target.strip()


def _write_or_check(path: Path, content: str, *, check: bool) -> bool:
    """Write content or report drift when running in check mode."""
    target = ensure_output_file(path)
    if check:
        existing = read_text(target, encoding='utf-8') if target.exists() else ''
        if existing == content:
            return False
        emit_line('Out of date: {0}'.format(target))
        return True
    write_text(target, content, encoding='utf-8', newline='\n')
    return False


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run CLI."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
