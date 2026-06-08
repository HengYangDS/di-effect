"""DocOS semantic audit report generation.

Responsibility: compose existing DocOS fact owners into one derived semantic-audit report.
Usage: import from documentation governance checks that need repeatable DocOS audit evidence.
Boundary: Derived reporting only; registry, fact-ledger, freshness, and relation checks own facts.
"""

# ============================================================================
# Imports
# ============================================================================

from collections import Counter
from collections.abc import Mapping
from pathlib import Path
from typing import Any
from typing import cast

from di_effect_tooling.docs.artifacts.catalog import build_catalog_payload
from di_effect_tooling.docs.artifacts.fact_ledger import build_fact_ledger_payload
from di_effect_tooling.docs.docos.reporting.markdown import render_markdown_table
from di_effect_tooling.docs.governance.registry.relation_integrity import check_relation_integrity
from di_effect_tooling.docs.quality.signals.freshness import DEFAULT_GOVERNANCE
from di_effect_tooling.docs.quality.signals.freshness import collect_freshness_report_rows
from di_effect_tooling.repo.docs.governance.registry.validation import validate_registry
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path
from di_effect_tooling.runtime.shape import mapping_sequence

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_REGISTRY = Path('docs/_meta/registry.toml')
DEFAULT_REPORT = Path('var/reports/docos/semantic-audit.md')
REPORT_SCHEMA_VERSION = 'di-effect.docos-semantic-audit.v1'

# ============================================================================
# Public API
# ============================================================================


def build_semantic_audit_payload(
    root: Path,
    *,
    registry_path: Path = DEFAULT_REGISTRY,
    governance_config: Path = DEFAULT_GOVERNANCE,
) -> dict[str, Any]:
    """Build the derived semantic-audit payload for one repository root."""
    catalog = build_catalog_payload(root, registry_path=registry_path)
    ledger = build_fact_ledger_payload(root, registry_path=registry_path)
    entries = mapping_sequence(catalog.get('entries'))
    ledger_entries = mapping_sequence(ledger.get('entries'))
    freshness_rows = collect_freshness_report_rows(root, governance_config=governance_config)
    registry_issues = validate_registry('docs', registry_path, repo=root)
    relation_issues = check_relation_integrity(root, registry_path=registry_path)
    uniqueness_issues = _uniqueness_issues(ledger_entries)
    authority_issues = _authority_issues(ledger_entries)
    archive_candidates = list(freshness_rows)
    ledger_issues = mapping_sequence(ledger.get('issues'))
    payload: dict[str, Any] = {
        'schema_version': REPORT_SCHEMA_VERSION,
        'report_type': 'docos_semantic_audit',
        'authority': 'derived_view',
        'source_surfaces': [
            'docs/_meta/registry.toml',
            'docs/_meta/catalog.json',
            'docs/_meta/fact_ledger.json',
            'di-effect docs check governance registry-validation',
            'di-effect docs check governance relation-integrity',
            'di-effect docs check quality freshness',
        ],
        'summary': {
            'registry_documents': len(entries),
            'existing_documents': sum(1 for entry in entries if entry.get('exists', False)),
            'missing_documents': sum(1 for entry in entries if not entry.get('exists', False)),
            'registry_issue_count': len(registry_issues),
            'relation_issue_count': len(relation_issues),
            'ledger_issue_count': len(ledger_issues),
            'freshness_candidate_count': len(freshness_rows),
            'archive_candidate_count': len(archive_candidates),
            'uniqueness_issue_count': len(uniqueness_issues),
            'authority_issue_count': len(authority_issues),
        },
        'findings': {
            'registry': registry_issues,
            'relation': relation_issues,
            'ledger': ledger_issues,
            'freshness': freshness_rows,
            'archive_candidates': archive_candidates,
            'uniqueness': uniqueness_issues,
            'authority': authority_issues,
        },
    }
    return payload


def semantic_audit_issues(payload: dict[str, Any]) -> list[str]:
    """Return actionable issue messages from one semantic-audit payload."""
    findings = payload.get('findings', {})
    if not isinstance(findings, dict):
        return ['semantic-audit payload has no findings mapping']
    issues: list[str] = []
    issues.extend(_string_findings('registry', findings.get('registry')))
    issues.extend(_string_findings('relation', findings.get('relation')))
    issues.extend(_mapping_findings('ledger', findings.get('ledger'), key='kind'))
    issues.extend(_mapping_findings('freshness', findings.get('freshness'), key='issue'))
    issues.extend(_mapping_findings('uniqueness', findings.get('uniqueness'), key='kind'))
    issues.extend(_mapping_findings('authority', findings.get('authority'), key='kind'))
    return sorted(issues)


def render_semantic_audit_markdown(payload: dict[str, Any]) -> str:
    """Render a semantic-audit payload as Markdown."""
    summary = payload.get('summary', {})
    if not isinstance(summary, dict):
        summary = {}
    findings = payload.get('findings', {})
    if not isinstance(findings, dict):
        findings = {}
    lines = [
        '# DocOS Semantic Audit',
        '',
        'Authority: Derived view. Registry, fact ledger, freshness, and relation checks own facts.',
        '',
        '## Summary',
        '',
        render_markdown_table(
            ['Metric', 'Value'],
            [(key, summary.get(key, 0)) for key in sorted(summary)],
        ).rstrip(),
        '',
        '## Source Surfaces',
        '',
    ]
    lines.extend(f'- `{surface}`' for surface in payload.get('source_surfaces', []))
    lines.extend(
        [
            '',
            '## Findings',
            '',
            _render_finding_count('Registry issues', findings.get('registry')),
            _render_finding_count('Relation issues', findings.get('relation')),
            _render_finding_count('Ledger issues', findings.get('ledger')),
            _render_finding_count('Freshness candidates', findings.get('freshness')),
            _render_finding_count('Uniqueness issues', findings.get('uniqueness')),
            _render_finding_count('Authority issues', findings.get('authority')),
            '',
        ]
    )
    issues = semantic_audit_issues(payload)
    if issues:
        lines.extend(['## Actionable Findings', ''])
        lines.extend(f'- {issue}' for issue in issues)
        lines.append('')
    else:
        lines.extend(['No actionable semantic audit findings.', ''])
    return '\n'.join(lines)


def generate_semantic_audit_report(
    root: Path,
    *,
    registry_path: Path = DEFAULT_REGISTRY,
    governance_config: Path = DEFAULT_GOVERNANCE,
    output_path: Path = DEFAULT_REPORT,
) -> dict[str, Any]:
    """Build and write the semantic-audit report."""
    payload = build_semantic_audit_payload(
        root,
        registry_path=registry_path,
        governance_config=governance_config,
    )
    destination = output_path if output_path.is_absolute() else root / output_path
    write_text_path(
        destination,
        render_semantic_audit_markdown(payload),
        encoding='utf-8',
        newline='\n',
    )
    return payload


# ============================================================================
# Private Helpers
# ============================================================================


def _uniqueness_issues(entries: list[dict[str, object]]) -> list[dict[str, object]]:
    doc_ids = Counter(str(entry.get('doc_id', '')).strip() for entry in entries)
    paths = Counter(str(entry.get('path', '')).strip() for entry in entries)
    issues: list[dict[str, object]] = []
    issues.extend(
        {'kind': 'duplicate_doc_id', 'value': value, 'count': count}
        for value, count in sorted(doc_ids.items())
        if value and count > 1
    )
    issues.extend(
        {'kind': 'duplicate_path', 'value': value, 'count': count}
        for value, count in sorted(paths.items())
        if value and count > 1
    )
    return issues


def _authority_issues(entries: list[dict[str, object]]) -> list[dict[str, object]]:
    issues: list[dict[str, object]] = []
    for entry in entries:
        if entry.get('source_of_truth') is not True:
            continue
        path = str(entry.get('path', '')).strip()
        authority = str(entry.get('authority', '')).strip().lower()
        if authority != 'derived' and not path.startswith('_generated/'):
            continue
        kind = 'derived_source_of_truth' if authority == 'derived' else 'generated_source_of_truth'
        issues.append(
            {
                'kind': kind,
                'path': path,
                'claim': 'source_of_truth=true',
                'authority': authority,
            }
        )
    issues.sort(key=lambda item: str(item.get('path', '')))
    return issues


def _string_findings(category: str, values: object) -> list[str]:
    if not isinstance(values, list):
        return []
    return [f'{category}: {value}' for value in values if str(value).strip()]


def _mapping_findings(category: str, values: object, *, key: str) -> list[str]:
    if not isinstance(values, list):
        return []
    issues: list[str] = []
    for item in values:
        if not isinstance(item, Mapping):
            continue
        item_map = cast('Mapping[str, object]', item)
        kind = str(item_map.get(key, 'finding')).strip() or 'finding'
        path_value = ''
        for path_key in ('path', 'value', 'source'):
            if path_key in item_map:
                path_value = str(item_map[path_key])
                break
        path = path_value.strip()
        suffix = f': {path}' if path else ''
        issues.append(f'{category}: {kind}{suffix}')
    return issues


def _render_finding_count(label: str, values: object) -> str:
    count = len(values) if isinstance(values, list) else 0
    return f'- {label}: {count}'
