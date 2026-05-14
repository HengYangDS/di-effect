"""ADR/DEC new-record rendering.

Responsibility: render canonical starter Markdown for new primary decision records.
Usage: imported by decision authoring workflows and focused tests.
Boundary: initial record text only; existing-record mutation lives in ``docs.decisions.records``.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from typing import List
from typing import Sequence

from di_effect_tooling.docs.decisions.records.codec import DECISION_RECORDS

# ============================================================================
# Types and Constants
# ============================================================================

SLUG_TOKEN_RE = re.compile(r'[a-z0-9]+')

# ============================================================================
# Public API
# ============================================================================


def render_new_record(  # noqa: PLR0913
    *,
    record_id: str,
    title: str,
    date: str,
    review_date: str,
    summary: str,
    decision_makers: str,
    owner: str,
    scope: str,
    supersedes: Sequence[str] = (),
    priority: str = 'P1',
    constraints: str = 'See [Constraints](#constraints)',
) -> str:
    """Render a canonical accepted ADR or DEC record."""
    normalized = DECISION_RECORDS.normalize_record_id(record_id)
    kind = normalized.split('-', 1)[0]
    supersedes_text = ', '.join(DECISION_RECORDS.normalize_record_id(item) for item in supersedes)
    lines = [
        '---',
        'id: {}-{}'.format(normalized, _slugify(title)),
        'kind: {}'.format(kind),
        'status: accepted',
        'owner: {}'.format(owner or 'architecture-committee'),
        'date: {}'.format(date),
        'decision_version: 1.0',
        'decision_changed: {}'.format(date),
        'record_reviewed: {}'.format(review_date),
        'summary: {}'.format(_quote_yaml(summary or title)),
        _frontmatter_line('supersedes', supersedes_text),
        'superseded_by:',
        'links:',
        '---',
        '',
        '# {}: {}'.format(normalized, title),
        '',
        '- **Decision Makers**: {}'.format(decision_makers),
    ]
    if kind == 'ADR':
        lines.append('- **Priority**: {}'.format(priority))
    lines.extend(
        [
            '- **Status**: Accepted',
            '- **Decision Date**: {}'.format(date),
            '- **Decision Version**: 1.0',
            '- **Decision Change Date**: {}'.format(date),
            '- **Record Review Date**: {}'.format(review_date),
            '- **Scope**: {}'.format(scope),
        ]
    )
    if kind == 'ADR':
        lines.append('- **Constraints**: {}'.format(constraints))
    if supersedes_text:
        lines.append('- **Supersedes**: {}'.format(supersedes_text))
    lines.extend(
        [
            '- **Reference map**: [{} Index](../{}-index.md)'.format(kind, kind.lower()),
            '',
            'Reference maps:',
            '',
            '- [Decision Record Operating Model](../../guides/reference/decision-record-operating-model.md)',
        ]
    )
    if kind == 'ADR':
        lines.append('- [DEC Index](../../dec/dec-index.md)')
    else:
        lines.append('- [ADR Index](../../adr/adr-index.md)')
    lines.extend(['', '---', ''])
    lines.extend(_record_body_lines(kind))
    return '\n'.join(lines).rstrip() + '\n'


def replace_initial_ledger_date(text: str, date: str) -> str:
    """Replace the starter ``YYYY-MM-DD`` ledger date in a newly rendered record."""
    return text.replace(
        '| 1.0     | YYYY-MM-DD | Accepted', '| 1.0     | {} | Accepted'.format(date)
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _record_body_lines(kind: str) -> List[str]:
    """Return the canonical starter body for one record family."""
    if kind == 'ADR':
        return [
            '## Context',
            '',
            'Describe the architecture pressure, invariant, or boundary that requires this decision.',
            '',
            '---',
            '',
            '## Constraints',
            '',
            '- State the architecture constraints this decision must preserve.',
            '',
            '---',
            '',
            '## Decision',
            '',
            'State the architecture ruling and the boundary it creates.',
            '',
            '---',
            '',
            '## Consequences',
            '',
            'Describe what becomes easier, harder, or explicitly out of scope.',
            '',
            '---',
            '',
            '## Alternatives Considered',
            '',
            '| Alternative | Pros | Cons | Why Rejected |',
            '| ----------- | ---- | ---- | ------------ |',
            '| Option A    | ...  | ...  | ...          |',
            '',
            '---',
            '',
            '## Decision Change Ledger',
            '',
            '| Version | Date       | Change Class | Authority Delta | Evidence                                    |',
            '| ------- | ---------- | ------------ | --------------- | ------------------------------------------- |',
            '| 1.0     | YYYY-MM-DD | Accepted     | Initial ruling  | [Context](#context) + [Decision](#decision) |',
        ]
    return [
        '## Context',
        '',
        'Describe the tooling, process, collaboration, or control-plane pressure.',
        '',
        '---',
        '',
        '## Decision',
        '',
        'State the operational or tooling ruling and the authority boundary it creates.',
        '',
        '---',
        '',
        '## Consequences',
        '',
        '### Positive',
        '',
        '- ...',
        '',
        '### Negative',
        '',
        '- ...',
        '',
        '### Neutral',
        '',
        '- ...',
        '',
        '---',
        '',
        '## Alternatives Considered',
        '',
        '| Alternative | Pros | Cons | Why Rejected |',
        '| ----------- | ---- | ---- | ------------ |',
        '| Option A    | ...  | ...  | ...          |',
        '',
        '---',
        '',
        '## Implementation Notes',
        '',
        'List the command, registry, OpenSpec, workflow, or generated-artifact changes.',
        '',
        '---',
        '',
        '## Decision Change Ledger',
        '',
        '| Version | Date       | Change Class | Authority Delta | Evidence                                    |',
        '| ------- | ---------- | ------------ | --------------- | ------------------------------------------- |',
        '| 1.0     | YYYY-MM-DD | Accepted     | Initial ruling  | [Context](#context) + [Decision](#decision) |',
    ]


def _slugify(value: str) -> str:
    """Return a stable lower-kebab slug for a decision title."""
    tokens = SLUG_TOKEN_RE.findall(str(value or '').lower())
    return '-'.join(tokens) or 'decision'


def _quote_yaml(value: str) -> str:
    """Render a single-quoted YAML scalar."""
    token = str(value or '').strip().replace("'", "''")
    return "'{}'".format(token)


def _frontmatter_line(field: str, value: str) -> str:
    """Render one top-level frontmatter scalar line."""
    token = str(value or '').strip()
    if not token:
        return '{}:'.format(field)
    return '{}: {}'.format(field, token)
