"""DocOS registry rendering helpers."""

# ============================================================================
# Imports
# ============================================================================

from collections import defaultdict
from collections.abc import Mapping
from collections.abc import Sequence

from di_effect_stdlib.config.loaders.formats.json.dump import dump_json_document
from di_effect_tooling.docs.docos.registry.models import REGISTRY_DOCUMENT_RELATION_KEYS
from di_effect_tooling.docs.docos.registry.models import REGISTRY_DOCUMENT_TOML_KEYS
from di_effect_tooling.docs.docos.runtime.clock import utc_today_iso
from di_effect_tooling.runtime.shape import mapping_or_empty
from di_effect_tooling.runtime.shape import mapping_sequence
from di_effect_tooling.runtime.shape import string_sequence

# ============================================================================
# Types and Constants
# ============================================================================

_META_KEYS = ('version', 'status', 'owner', 'updated', 'source')
_TOML_COLUMN_WIDTH = 100
_REGISTRY_GUIDE_DOCS_DIR = 'operations'

# ============================================================================
# Public API
# ============================================================================


def render_registry_toml(
    *,
    documents: Sequence[Mapping[str, object]],
    domains: Sequence[Mapping[str, object]],
    updated: str | None = None,
) -> str:
    """Render the machine registry TOML payload."""
    payload = {
        'meta': {
            'version': 1,
            'status': 'active',
            'owner': 'architecture-committee',
            'updated': updated or utc_today_iso(),
            'source': 'docos',
        },
        'domains': [_registry_domain(item) for item in domains],
        'documents': [dict(item) for item in documents],
    }
    return _render_registry_toml_payload(payload)


def render_registry_md(
    *,
    documents: Sequence[Mapping[str, object]],
    domains: Sequence[Mapping[str, object]],
    updated: str | None = None,
) -> str:
    """Render the human registry guide Markdown."""
    today = updated or utc_today_iso()
    registry_rows = [dict(item) for item in documents]
    domain_rows = [_registry_domain(item) for item in domains]
    lines = [
        '# REGISTRY - Document Registry (SSOT)',
        '',
        f'- **Last Updated**: {today}',
        '- **Status**: Active',
        '- **Role**: SSOT registry view',
        '- **Owner**: Architecture Committee',
        '- **Reference map**: [SSOT Index](../README.md)',
        '',
        '## Purpose',
        '',
        '> **Section Goal**: Provide a single human-readable registry view for SSOT docs.',
        '',
        'The canonical machine-readable source of truth is',
        '[`docs/_meta/registry.toml`](../_meta/registry.toml). `REGISTRY.md` is a derived view generated from',
        'that registry and must not be edited by hand.',
        '',
        '---',
        '',
        '## Doc ID Scheme',
        '',
        '> **Section Goal**: Define stable identifiers that do not change on rename.',
        '',
        '| Code | Domain | Example | Notes |',
        '| --- | --- | --- | --- |',
    ]
    for domain in domain_rows:
        code = str(domain.get('code', 'ROOT'))
        lines.append(
            '| {0} | {1} | `DOC-{0}-001` | Path/domain mapping from taxonomy |'.format(
                code,
                domain.get('name', code),
            )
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
            '| --- | --- | --- |',
        ]
    )
    for domain in domain_rows:
        code = str(domain.get('code', 'ROOT'))
        for prefix in _domain_prefixes(domain):
            example = _domain_example(prefix, registry_rows)
            lines.append(
                '| {} | {} | {} |'.format(
                    code,
                    prefix or '(root)',
                    _markdown_path_link(example) if example else '',
                )
            )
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
            '- Prefer linking to canonical files; use [`docs/_meta/redirects.toml`](../_meta/redirects.toml) for',
            '  migration compatibility.',
            '- Status values in this view are derived from the canonical registry records.',
            '',
            '---',
            '',
            '## Registry',
            '',
        ]
    )
    by_domain = _documents_by_domain(registry_rows)
    for domain in domain_rows:
        code = str(domain.get('code', 'ROOT'))
        rows = by_domain.get(code, [])
        if not rows:
            continue
        lines.append('### {}'.format(domain.get('name', code)))
        lines.append('')
        lines.append('| Doc ID | Path | Role | Status | Notes |')
        lines.append('| --- | --- | --- | --- | --- |')
        lines.extend(
            '| {} | {} | {} | {} | {} |'.format(
                row.get('doc_id', ''),
                _markdown_path_link(str(row.get('path', ''))),
                _display_role_label(str(row.get('type', '')), str(row.get('domain', ''))),
                _display_label(str(row.get('status', ''))),
                row.get('notes', ''),
            )
            for row in rows
        )
        lines.append('')
    lines.extend(
        [
            '---',
            '',
            '## Version History',
            '',
            '| Version | Date | Summary |',
            '| --- | --- | --- |',
            f'| 1.0 | {today} | Regenerated from [`docs/_meta/registry.toml`](../_meta/registry.toml) and [`docs/_meta/taxonomy.toml`](../_meta/taxonomy.toml). |',
        ]
    )
    return '\n'.join(lines) + '\n'


# ============================================================================
# Private Helpers
# ============================================================================


def _registry_domain(domain: Mapping[str, object]) -> dict[str, object]:
    prefixes = _domain_prefixes(domain)
    return {
        'code': str(domain.get('code', 'ROOT')),
        'name': str(domain.get('name', domain.get('code', 'ROOT'))),
        'prefixes': prefixes,
    }


def _domain_prefixes(domain: Mapping[str, object]) -> list[str]:
    prefixes = string_sequence(domain.get('prefixes', ['']))
    return prefixes or ['']


def _domain_example(prefix: str, documents: Sequence[Mapping[str, object]]) -> str:
    for row in documents:
        path = str(row.get('path', ''))
        if prefix == '':
            if path == 'README.md':
                return path
            continue
        if path.startswith(prefix):
            return path
    return ''


def _documents_by_domain(documents: Sequence[Mapping[str, object]]) -> dict[str, list[dict]]:
    by_domain: dict[str, list[dict]] = defaultdict(list)
    for row in documents:
        by_domain[str(row.get('domain', 'ROOT'))].append(dict(row))
    for rows in by_domain.values():
        rows.sort(key=lambda item: str(item.get('path', '')))
    return dict(by_domain)


def _markdown_path_link(path: str) -> str:
    if not path:
        return ''
    return f'[`{path}`]({_registry_guide_link_target(path)})'


def _registry_guide_link_target(path: str) -> str:
    guide_dir_prefix = f'{_REGISTRY_GUIDE_DOCS_DIR}/'
    if path.startswith(guide_dir_prefix):
        return path.removeprefix(guide_dir_prefix)
    return f'../{path}'


def _display_label(value: str) -> str:
    explicit_labels = {
        'plan': 'Planning',
    }
    if value in explicit_labels:
        return explicit_labels[value]
    text = value.replace('-', ' ').strip()
    return text.title() if text else ''


def _display_role_label(value: str, domain: str) -> str:
    normalized = value.strip().lower()
    if normalized == 'decision':
        domain_code = domain.strip().upper()
        if domain_code in {'ADR', 'DEC'}:
            return domain_code
        return 'Decision'
    return _display_label(normalized)


def _render_registry_toml_payload(payload: Mapping[str, object]) -> str:
    lines: list[str] = []
    _extend_meta_toml(lines, payload.get('meta', {}))
    for domain in mapping_sequence(payload.get('domains')):
        _extend_domain_toml(lines, domain)
    for document in mapping_sequence(payload.get('documents')):
        _extend_document_toml(lines, document)
    return '\n'.join(lines).rstrip() + '\n'


def _extend_meta_toml(lines: list[str], meta: object) -> None:
    meta_mapping = mapping_or_empty(meta)
    if not meta_mapping:
        return
    lines.append('[meta]')
    for key in _META_KEYS:
        if key in meta_mapping:
            _extend_toml_assignment(lines, key, meta_mapping[key])
    lines.append('')


def _extend_domain_toml(lines: list[str], domain: object) -> None:
    domain_mapping = mapping_or_empty(domain)
    if not domain_mapping:
        return
    lines.append('[[domains]]')
    for key in ('code', 'name'):
        _extend_toml_assignment(lines, key, domain_mapping.get(key, ''))
    prefixes = string_sequence(domain_mapping.get('prefixes'))
    _extend_toml_assignment(lines, 'prefixes', prefixes)
    lines.append('')


def _extend_document_toml(lines: list[str], document: object) -> None:
    document_mapping = mapping_or_empty(document)
    if not document_mapping:
        return
    lines.append('[[documents]]')
    for key in REGISTRY_DOCUMENT_TOML_KEYS:
        if key in REGISTRY_DOCUMENT_RELATION_KEYS and not _has_toml_value(
            document_mapping.get(key)
        ):
            continue
        _extend_toml_assignment(lines, key, document_mapping.get(key, ''))
    lines.append('')


def _extend_toml_assignment(lines: list[str], key: str, value: object) -> None:
    rendered = _toml_value(value)
    if _should_expand_toml_array(key, rendered, value):
        lines.append(f'{key} = [')
        lines.extend(f'  {_toml_value(item)},' for item in _toml_sequence(value))
        lines.append(']')
        return
    lines.append(f'{key} = {rendered}')


def _toml_value(value: object) -> str:
    if isinstance(value, bool):
        return 'true' if value else 'false'
    if isinstance(value, int):
        return str(value)
    if isinstance(value, Sequence) and not isinstance(value, str):
        return '[{}]'.format(', '.join(_toml_value(item) for item in value))
    return dump_json_document(str(value), indent=None, ensure_ascii=True)


def _should_expand_toml_array(key: str, rendered: str, value: object) -> bool:
    return bool(_toml_sequence(value) and len(f'{key} = {rendered}') > _TOML_COLUMN_WIDTH)


def _toml_sequence(value: object) -> tuple[object, ...]:
    if isinstance(value, Sequence) and not isinstance(value, str):
        return tuple(value)
    return ()


def _has_toml_value(value: object) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, Sequence):
        return bool(value)
    return True
