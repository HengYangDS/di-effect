"""Decision-record coverage matrix rendering.

Responsibility: render a generated ADR/DEC coverage matrix across ledger, evidence, impact, and graph.
Usage: imported by decision artifact planning and closeout reporting.
Boundary: generated Markdown projection only; primary authority remains in ADR/DEC records.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from collections.abc import Sequence
from pathlib import Path

from attrs import frozen

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.docs.decisions.ledger.evidence import evidence_type_summary
from di_effect_tooling.docs.decisions.ledger.impact import impact_category_summary
from di_effect_tooling.docs.decisions.ledger.references import ledger_evidence_references
from di_effect_tooling.docs.decisions.records.codec import DECISION_RECORDS
from di_effect_tooling.docs.quality.decisions.decision_automation.graph import DecisionGraphEdge
from di_effect_tooling.docs.quality.decisions.decision_automation.models import (
    DecisionArtifactUpdate,
)
from di_effect_tooling.docs.quality.decisions.decision_automation.models import DecisionRecord
from di_effect_tooling.docs.runtime.mdformat import format_strict_markdown_with_runtime_fallback
from di_effect_tooling.docs.runtime.mdformat import resolve_mdformat_config_path

# ============================================================================
# Types and Constants
# ============================================================================

DECISION_COVERAGE_MATRIX_PATH = Path('docs/_generated/decision-coverage-matrix.md')
_MIN_TABLE_COLUMN_WIDTH = 3
_NO_REFERENCES = '-'

# ============================================================================
# Public API
# ============================================================================


@frozen
class DecisionCoverageRow:
    """One generated ADR/DEC coverage row."""

    record_id: str
    status: str
    version: str
    reviewed: str
    ledger_classes: str
    evidence_types: str
    impact_categories: str
    edge_types: str
    coverage: str
    path: Path


def planned_coverage_matrix_update(
    root: Path,
    records: Sequence[DecisionRecord],
    edges: Sequence[DecisionGraphEdge],
) -> DecisionArtifactUpdate:
    """Return the generated coverage matrix update."""
    path = root / DECISION_COVERAGE_MATRIX_PATH
    before = read_text(path, encoding='utf-8') if path.is_file() else ''
    after = _render_coverage_matrix(root, path, records, edges)
    after = _format_markdown(root, path, after)
    return DecisionArtifactUpdate(path=path, before=before, after=after)


def decision_coverage_rows(
    root: Path,
    records: Sequence[DecisionRecord],
    edges: Sequence[DecisionGraphEdge],
) -> list[DecisionCoverageRow]:
    """Return coverage rows for reports without rendering Markdown."""
    edge_types = _edge_types_by_record(edges)
    rows: list[DecisionCoverageRow] = []
    for record in sorted(records, key=lambda item: item.record_id):
        ledger_classes, evidence_types, impact_categories = _ledger_coverage(root, record)
        row_edge_types = _list_or_dash(edge_types.get(record.record_id, []))
        rows.append(
            DecisionCoverageRow(
                record_id=record.record_id,
                status=record.status,
                version=record.decision_version,
                reviewed=record.record_reviewed,
                ledger_classes=ledger_classes,
                evidence_types=evidence_types,
                impact_categories=impact_categories,
                edge_types=row_edge_types,
                coverage=_coverage_state(
                    ledger_classes,
                    evidence_types,
                    impact_categories,
                    row_edge_types,
                ),
                path=record.path,
            )
        )
    return rows


# ============================================================================
# Private Helpers
# ============================================================================


def _render_coverage_matrix(
    root: Path,
    matrix_path: Path,
    records: Sequence[DecisionRecord],
    edges: Sequence[DecisionGraphEdge],
) -> str:
    rows = decision_coverage_rows(root, records, edges)
    latest_change = max((record.decision_changed for record in records), default='2026-05-14')
    lines = [
        '---',
        'Status: Generated',
        f'Date: {latest_change}',
        '---',
        '',
        '# Decision Coverage Matrix',
        '',
        '- **Status**: Generated',
        f'- **Last Updated**: {latest_change}',
        '- **Scope**: ADR/DEC ledger, evidence, impact, and graph coverage',
        '- **Reference map**: [Decision Record Operating Model][guide-decision-record-operating-model]',
        '',
        'Generated projection from primary ADR/DEC records, typed ledger evidence, impact',
        'categories, and the derived decision graph. This matrix is a review surface only; primary',
        'decision authority remains in the source records and registries.',
        '',
        '---',
        '',
        '## Matrix',
        '',
    ]
    lines.extend(
        _markdown_table(
            [
                'Record',
                'Status',
                'Version',
                'Reviewed',
                'Ledger Classes',
                'Evidence Types',
                'Impact Categories',
                'Graph Edge Types',
                'Coverage',
            ],
            [_row_cells(matrix_path, row) for row in rows],
        )
    )
    lines.extend(
        [
            '',
            '---',
            '',
            '## Maintenance',
            '',
            '- Regenerate with `di-effect docs decision refresh`.',
            '- Do not edit this file directly; update primary ADR/DEC records instead.',
            '',
            '[guide-decision-record-operating-model]: ../guides/reference/decision-record-operating-model.md',
            '',
        ]
    )
    return '\n'.join(lines)


def _ledger_coverage(root: Path, record: DecisionRecord) -> tuple:
    classes = []
    evidence = []
    impact = []
    for row in DECISION_RECORDS.ledger_rows(record.text):
        classes.append(row.change_class)
        references = ledger_evidence_references(
            root=root,
            record_path=record.path,
            record_text=record.text,
            evidence=row.evidence,
            label=f'{record.record_id}: Decision Change Ledger evidence',
        )
        evidence.append(evidence_type_summary(references))
        impact.append(
            impact_category_summary(
                row.impact,
                change_class=row.change_class,
                authority_delta=row.authority_delta,
            )
        )
    return (
        _list_or_dash(_unique(classes)),
        _list_or_dash(_unique(_split_summaries(evidence))),
        _list_or_dash(_unique(impact)),
    )


def _coverage_state(
    ledger_classes: str,
    evidence_types: str,
    impact_categories: str,
    edge_types: str,
) -> str:
    if _NO_REFERENCES in {ledger_classes, evidence_types, impact_categories, edge_types}:
        return 'review'
    return 'complete'


def _edge_types_by_record(edges: Sequence[DecisionGraphEdge]) -> dict[str, list[str]]:
    grouped: dict[str, list[str]] = {}
    for edge in edges:
        grouped.setdefault(edge.source, [])
        if edge.edge_type not in grouped[edge.source]:
            grouped[edge.source].append(edge.edge_type)
    return {key: sorted(value) for key, value in grouped.items()}


def _row_cells(matrix_path: Path, row: DecisionCoverageRow) -> list[str]:
    return [
        _record_link(matrix_path, row),
        row.status,
        row.version,
        row.reviewed,
        row.ledger_classes,
        row.evidence_types,
        row.impact_categories,
        row.edge_types,
        row.coverage,
    ]


def _split_summaries(values: Sequence[str]) -> list[str]:
    parts: list[str] = []
    for value in values:
        for part in str(value or '').split(','):
            token = part.strip()
            if token and token != _NO_REFERENCES:
                parts.append(token)
    return parts


def _unique(values: Sequence[str]) -> list[str]:
    return sorted({str(value or '').strip() for value in values if str(value or '').strip()})


def _list_or_dash(items: Sequence[str]) -> str:
    return ', '.join(items) if items else _NO_REFERENCES


def _markdown_table(headers: Sequence[str], rows: Sequence[Sequence[str]]) -> list[str]:
    all_rows = [list(headers), *[list(row) for row in rows]]
    widths = [
        max(_MIN_TABLE_COLUMN_WIDTH, *(len(row[index]) for row in all_rows))
        for index in range(len(headers))
    ]
    lines = [
        _markdown_table_row(headers, widths),
        _markdown_table_row(['-' * width for width in widths], widths),
    ]
    lines.extend(_markdown_table_row(row, widths) for row in rows)
    return lines


def _markdown_table_row(cells: Sequence[str], widths: Sequence[int]) -> str:
    padded = [
        str(cell).replace('|', '\\|').ljust(widths[index]) for index, cell in enumerate(cells)
    ]
    return '| {} |'.format(' | '.join(padded))


def _record_link(from_path: Path, row: DecisionCoverageRow) -> str:
    target = os.path.relpath(row.path, from_path.parent).replace(os.sep, '/')
    return f'[{row.record_id}]({target})'


def _format_markdown(root: Path, path: Path, text: str) -> str:
    config_path = resolve_mdformat_config_path(root)
    return format_strict_markdown_with_runtime_fallback(
        path,
        text,
        config_dir=config_path.parent if config_path is not None else None,
        config_path=config_path,
    )
