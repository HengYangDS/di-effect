"""Decision-record changelog rendering.

Responsibility: render the generated cross-family ADR/DEC ledger event stream.
Usage: imported by decision artifact planning and decision reporting.
Boundary: changelog artifact only; primary ledger semantics remain in ADR/DEC records.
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
from di_effect_tooling.docs.quality.decisions.decision_automation.models import (
    DecisionArtifactUpdate,
)
from di_effect_tooling.docs.quality.decisions.decision_automation.models import DecisionRecord
from di_effect_tooling.docs.runtime.mdformat import format_strict_markdown_with_runtime_fallback
from di_effect_tooling.docs.runtime.mdformat import resolve_mdformat_config_path

# ============================================================================
# Types and Constants
# ============================================================================

DECISION_CHANGELOG_PATH = Path('docs/_generated/decision-changelog.md')
_MIN_TABLE_COLUMN_WIDTH = 3
_NO_REFERENCES = '-'

# ============================================================================
# Public API
# ============================================================================


@frozen
class DecisionLedgerEvent:
    """One normalized ADR/DEC semantic ledger event."""

    record_id: str
    family: str
    title: str
    status: str
    version: str
    date: str
    change_class: str
    authority_delta: str
    impact: str
    impact_category: str
    evidence: str
    evidence_types: str
    path: Path


def decision_ledger_events_from_records(
    records: Sequence[DecisionRecord],
    *,
    root: Path = Path(),
) -> list[DecisionLedgerEvent]:
    """Return normalized ADR/DEC ledger events from primary decision records."""
    events = []
    for record in records:
        for row in DECISION_RECORDS.ledger_rows(record.text):
            references = ledger_evidence_references(
                root=root,
                record_path=record.path,
                record_text=record.text,
                evidence=row.evidence,
                label=f'{record.record_id}: Decision Change Ledger evidence',
            )
            events.append(
                DecisionLedgerEvent(
                    record_id=record.record_id,
                    family=record.record_id.split('-', 1)[0],
                    title=record.title,
                    status=record.status,
                    version=row.version,
                    date=row.date,
                    change_class=row.change_class,
                    authority_delta=row.authority_delta,
                    impact=row.impact,
                    impact_category=impact_category_summary(
                        row.impact,
                        change_class=row.change_class,
                        authority_delta=row.authority_delta,
                    ),
                    evidence=row.evidence,
                    evidence_types=evidence_type_summary(references),
                    path=record.path,
                )
            )
    return sorted(events, key=lambda item: (item.date, item.record_id, item.version), reverse=True)


def planned_changelog_update(
    root: Path,
    records: Sequence[DecisionRecord],
) -> DecisionArtifactUpdate:
    """Return the generated decision changelog update."""
    path = root / DECISION_CHANGELOG_PATH
    before = read_text(path, encoding='utf-8') if path.is_file() else ''
    after = _render_decision_changelog(root, path, records)
    after = _format_markdown(root, path, after)
    return DecisionArtifactUpdate(path=path, before=before, after=after)


# ============================================================================
# Private Helpers
# ============================================================================


def _render_decision_changelog(
    root: Path,
    changelog_path: Path,
    records: Sequence[DecisionRecord],
) -> str:
    events = decision_ledger_events_from_records(records, root=root)
    latest_date = max((event.date for event in events), default='2026-05-14')
    lines = [
        '---',
        'Status: Generated',
        f'Date: {latest_date}',
        '---',
        '',
        '# Decision Changelog',
        '',
        '- **Status**: Generated',
        f'- **Last Updated**: {latest_date}',
        '- **Scope**: ADR/DEC semantic ledger events with impact text',
        '- **Reference map**: [Decision Record Operating Model][guide-decision-record-operating-model]',
        '',
        'Generated projection from primary ADR/DEC `Decision Change Ledger` rows. Primary record',
        'ledgers remain authoritative; this file is a cross-family review surface for release notes,',
        'trace review, and closeout evidence.',
        '',
        '---',
        '',
        '## Event Stream',
        '',
    ]
    rows = [
        [
            event.date,
            _record_event_link(changelog_path, event),
            event.family,
            event.version,
            event.change_class,
            event.impact_category,
            _escape_cell(event.authority_delta),
            _escape_cell(event.impact),
            event.evidence_types,
            _inline_code(event.evidence),
        ]
        for event in events
    ]
    lines.extend(
        _markdown_table(
            [
                'Date',
                'Record',
                'Family',
                'Version',
                'Class',
                'Impact Category',
                'Authority Delta',
                'Impact',
                'Evidence Types',
                'Evidence',
            ],
            rows,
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
            '- Do not edit this file directly; update primary ADR/DEC ledgers instead.',
            '',
            '[guide-decision-record-operating-model]: ../guides/reference/decision-record-operating-model.md',
            '',
        ]
    )
    return '\n'.join(lines)


def _format_markdown(root: Path, path: Path, text: str) -> str:
    config_path = resolve_mdformat_config_path(root)
    return format_strict_markdown_with_runtime_fallback(
        path,
        text,
        config_dir=config_path.parent if config_path is not None else None,
        config_path=config_path,
    )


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
    padded = [str(cell).ljust(widths[index]) for index, cell in enumerate(cells)]
    return '| {} |'.format(' | '.join(padded))


def _record_event_link(from_path: Path, event: DecisionLedgerEvent) -> str:
    target = os.path.relpath(event.path, from_path.parent).replace(os.sep, '/')
    return f'[{event.record_id}]({target})'


def _escape_cell(value: str) -> str:
    return str(value or '').replace('|', '\\|')


def _inline_code(value: str) -> str:
    token = str(value or '').replace('`', "'").replace('|', '\\|')
    return f'`{token}`' if token else _NO_REFERENCES
