"""Decision-record creation runtime.

Responsibility: create one ADR/DEC primary record with canonical metadata and ledger shape.
Usage: invoked by ``di-effect docs decision create``.
Boundary: initial primary-record scaffold and derived artifact refresh only; decision prose quality
remains a review responsibility.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Dict
from typing import List
from typing import NamedTuple
from typing import Optional
from typing import Sequence

from di_effect_tooling.docs.decisions.ledger.semantics import default_impact
from di_effect_tooling.docs.decisions.ledger.semantics import impact_quality_findings
from di_effect_tooling.docs.decisions.lifecycle.transaction import TextUpdate
from di_effect_tooling.docs.decisions.lifecycle.transaction import apply_text_updates
from di_effect_tooling.docs.decisions.lifecycle.transaction import emit_text_plan_report
from di_effect_tooling.docs.decisions.records.codec import DECISION_RECORDS
from di_effect_tooling.docs.quality.decisions._decision_ledger import (
    decision_change_ledger_findings,
)
from di_effect_tooling.docs.quality.decisions.decision_automation.artifacts import (
    plan_decision_artifact_updates,
)
from di_effect_tooling.docs.quality.scan_runtime import emit_findings
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

_DATE_RE = re.compile(r'^\d{4}-\d{2}-\d{2}$')
_FIELD_RE = re.compile(
    r'^-\s+\*\*(?P<name>[^*]+)\*\*:[ \t]*(?P<value>.*?)[ \t]*$',
    re.MULTILINE,
)

# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Create one ADR or DEC primary record and refresh derived decision artifacts."""
    root = repo_root()
    kind = str(getattr(args, 'kind', '') or '').strip().upper()
    title = str(getattr(args, 'title', '') or '').strip()
    validation = _input_validation(args, kind, title, root=root)
    if validation.findings:
        return emit_findings('Decision create', validation.findings)
    record_id = _record_id(root, kind, getattr(args, 'record_id', None))
    slug = _slug(str(getattr(args, 'slug', '') or title))
    spec = DECISION_RECORDS.family_spec_for_prefix(kind, root=root)
    if spec is None:
        return emit_findings('Decision create', ['--kind must be a registered decision family'])
    path = root / spec.accepted_root / f'{record_id.lower()}-{slug}.md'
    if path.exists():
        return emit_findings('Decision create', [f'{_format_path(root, path)} already exists'])
    text = _render_record(
        _RecordDraft(
            kind=kind,
            record_id=record_id,
            slug=slug,
            title=title,
            owner=str(getattr(args, 'owner', '') or 'architecture-committee').strip(),
            decision_date=validation.decision_date,
            review_date=validation.review_date,
            summary=str(getattr(args, 'summary', '') or title).strip(),
            scope=str(getattr(args, 'scope', '') or _default_scope(kind)).strip(),
            decision_makers=str(
                getattr(args, 'decision_makers', '')
                or 'Architecture Committee | Repository Steward'
            ).strip(),
            priority=str(getattr(args, 'priority', '') or 'P1').strip(),
            authority_delta=str(
                getattr(args, 'authority_delta', '') or f'Initial accepted {kind} ruling.'
            ).strip(),
            impact=str(getattr(args, 'impact', '') or '').strip(),
        )
    )
    ledger_findings = _generated_ledger_findings(root, path, record_id, text)
    if ledger_findings:
        return emit_findings('Decision create', ledger_findings)
    artifact_updates = []
    if bool(getattr(args, 'refresh_derived', True)):
        artifact_updates, artifact_findings = plan_decision_artifact_updates(
            record_overrides={path.resolve(): text}
        )
        if artifact_findings:
            return emit_findings('Decision create', artifact_findings)
    updates = [
        TextUpdate(path=path, before='', after=text),
        *[
            TextUpdate(path=update.path, before=update.before, after=update.after)
            for update in artifact_updates
        ],
    ]
    updates = [update for update in updates if update.before != update.after]
    if bool(getattr(args, 'dry_run', False)):
        emit_text_plan_report(
            'Decision create dry-run',
            root=root,
            updates=updates,
            rows=[
                ('Record', record_id),
                ('Kind', kind),
                ('Path', _format_path(root, path)),
                ('Derived Refresh', _refresh_label(args, artifact_updates)),
            ],
            preflight_bullets=_preflight_bullets(root, artifact_updates),
            report_type='decision_create_dry_run',
        )
        return emit_findings(
            'Decision create',
            [],
            success_detail=f'{record_id} dry-run: {_format_path(root, path)}; precheck: {len(updates)} file(s) planned',
        )
    apply_text_updates(updates)
    return emit_findings(
        'Decision create',
        [],
        success_detail=f'{record_id} created at {_format_path(root, path)}; precheck: {len(artifact_updates)} derived artifact(s) planned',
    )


# ============================================================================
# Private Helpers
# ============================================================================


class _InputValidation(NamedTuple):
    findings: List[str]
    decision_date: str
    review_date: str


class _RecordDraft(NamedTuple):
    kind: str
    record_id: str
    slug: str
    title: str
    owner: str
    decision_date: str
    review_date: str
    summary: str
    scope: str
    decision_makers: str
    priority: str
    authority_delta: str
    impact: str


def _required_date(args: object, attr: str, option: str, findings: List[str]) -> str:
    value = _date_arg(args, attr)
    if not value:
        findings.append(f'{option} is required')
    elif not _DATE_RE.match(value):
        findings.append(f'{option} must use YYYY-MM-DD')
    return value


def _input_validation(args: object, kind: str, title: str, *, root: Path) -> _InputValidation:
    findings: List[str] = []
    if DECISION_RECORDS.family_spec_for_prefix(kind, root=root) is None:
        findings.append('--kind must be a registered decision family')
    explicit_id = str(getattr(args, 'record_id', '') or '').strip()
    if explicit_id:
        normalized = DECISION_RECORDS.normalize_record_id(explicit_id)
        explicit_kind = normalized.split('-', 1)[0] if '-' in normalized else ''
        if explicit_kind and kind and explicit_kind != kind:
            findings.append('--record-id family must match --kind')
    if not title:
        findings.append('--title is required')
    decision_date = _required_date(args, 'decision_date', '--decision-date', findings)
    review_date = _date_arg(args, 'review_date') or decision_date
    if review_date and not _DATE_RE.match(review_date):
        findings.append('--review-date must use YYYY-MM-DD')
    if decision_date and review_date and review_date < decision_date:
        findings.append('--review-date must not be earlier than --decision-date')
    impact = str(getattr(args, 'impact', '') or '').strip()
    if impact:
        findings.extend(impact_quality_findings('--impact', impact))
    return _InputValidation(
        findings=findings,
        decision_date=decision_date,
        review_date=review_date,
    )


def _date_arg(args: object, attr: str) -> str:
    return str(getattr(args, attr, '') or '').strip()


def _generated_ledger_findings(root: Path, path: Path, record_id: str, text: str) -> List[str]:
    ledger_findings = decision_change_ledger_findings(
        _format_path(root, path),
        text,
        _metadata_fields(text),
        root=root,
        record_path=path,
    )
    if not ledger_findings:
        return []
    return [
        f'{record_id}: generated initial ledger would violate decision-ledger quality',
        *ledger_findings,
    ]


def _metadata_fields(text: str) -> Dict[str, str]:
    fields: Dict[str, str] = {}
    for match in _FIELD_RE.finditer(text):
        fields.setdefault(match.group('name').strip(), match.group('value').strip())
    return fields


def _record_id(root: Path, kind: str, explicit: Optional[str]) -> str:
    value = str(explicit or '').strip().upper()
    if value:
        return DECISION_RECORDS.normalize_record_id(value)
    next_id = DECISION_RECORDS.next_record_id(root, kind)
    if next_id is None:
        return f'{kind}-001'
    return next_id


def _render_record(draft: _RecordDraft) -> str:
    impact = draft.impact or default_impact('Accepted', draft.authority_delta)
    lines = [
        '---',
        f'id: {draft.record_id}-{draft.slug}',
        f'kind: {draft.kind}',
        'status: accepted',
        f'owner: {draft.owner}',
        f'date: {draft.decision_date}',
        'decision_version: 1.0',
        f'decision_changed: {draft.decision_date}',
        f'record_reviewed: {draft.review_date}',
        "summary: '{}'".format(draft.summary.replace("'", "''")),
        'supersedes:',
        'superseded_by:',
        'links:',
        '---',
        '',
        f'# {draft.record_id}: {draft.title}',
        '',
        f'- **Decision Makers**: {draft.decision_makers}',
    ]
    if draft.kind == 'ADR':
        lines.append(f'- **Priority**: {draft.priority}')
    lines.extend(
        [
            '- **Status**: Accepted',
            f'- **Decision Date**: {draft.decision_date}',
            '- **Decision Version**: 1.0',
            f'- **Decision Change Date**: {draft.decision_date}',
            f'- **Record Review Date**: {draft.review_date}',
            f'- **Scope**: {draft.scope}',
        ]
    )
    if draft.kind == 'ADR':
        lines.append('- **Constraints**: See [Constraints](#constraints)')
    lines.extend(
        [
            f'- **Reference map**: [{draft.kind} Index](../{draft.kind.lower()}-index.md)',
            '',
            '---',
            '',
        ]
    )
    lines.extend(_body_sections(draft))
    lines.extend(
        [
            '## Decision Change Ledger',
            '',
            '| Version | Date       | Change Class | Authority Delta | Impact | Evidence                                                        |',
            '| ------- | ---------- | ------------ | --------------- | ------ | --------------------------------------------------------------- |',
            '| 1.0     | {} | Accepted     | {} | {} | {} |'.format(
                draft.decision_date,
                _escape_table_cell(draft.authority_delta),
                _escape_table_cell(impact),
                _initial_evidence(draft.kind),
            ),
            '',
        ]
    )
    return '\n'.join(lines)


def _body_sections(draft: _RecordDraft) -> List[str]:
    if draft.kind == 'ADR':
        sections = [
            ('Background', draft.summary),
            (
                'Problem Statement',
                f'{draft.title} needs an explicit architecture ruling inside {draft.scope}.',
            ),
            (
                'Constraints',
                'Changes to this ruling must use the governed ADR/DEC semantic ledger path.',
            ),
            ('Decision', draft.authority_delta),
            (
                'Rationale',
                'Recording the ruling as an ADR keeps cross-cutting architecture authority reviewable.',
            ),
            (
                'Impact Assessment',
                'Concrete implementation, specification, registry, and proof links must be added '
                'when the ruling binds those surfaces.',
            ),
            (
                'Alternatives',
                'Rejected alternatives belong in this section when they materially affect the ruling.',
            ),
            (
                'References',
                'Primary evidence for the initial ruling is the problem statement and decision body.',
            ),
        ]
    else:
        sections = [
            ('Context', draft.summary),
            ('Decision', draft.authority_delta),
            (
                'Consequences',
                f'{draft.title} now governs {draft.scope} and later changes must use semantic decision updates.',
            ),
            (
                'References',
                'Primary evidence for the initial ruling is the decision and consequences body.',
            ),
        ]
    lines: List[str] = []
    for heading, body in sections:
        lines.extend(
            [
                f'## {heading}',
                '',
                body,
                '',
            ]
        )
    return lines


def _initial_evidence(kind: str) -> str:
    if kind == 'ADR':
        return '[Problem Statement](#problem-statement) + [Decision](#decision)'
    return '[Consequences](#consequences) + [Decision](#decision)'


def _escape_table_cell(value: str) -> str:
    return str(value or '').replace('|', '\\|')


def _default_scope(kind: str) -> str:
    if kind == 'ADR':
        return 'Architecture boundary'
    return 'Tooling and process authority'


def _refresh_label(args: object, artifact_updates: Sequence[object]) -> str:
    if not bool(getattr(args, 'refresh_derived', True)):
        return 'disabled'
    return f'{len(artifact_updates)} artifact update(s) planned'


def _preflight_bullets(root: Path, artifact_updates: Sequence[object]) -> List[str]:
    bullets = [
        'review generated artifact plan before rerunning without --dry-run',
        'add implementation-link impact text when this decision binds code, commands, specs, or configs',
        'keep ledger evidence concrete and repository-local before accepting the record',
    ]
    if artifact_updates:
        bullets.extend(
            'planned derived artifact: {}'.format(
                _format_path(root, getattr(update, 'path', Path('unknown')))
            )
            for update in artifact_updates
        )
    else:
        bullets.append('no derived artifact changes are planned')
    return bullets


def _slug(value: str) -> str:
    slug = re.sub(r'[^a-z0-9]+', '-', value.lower()).strip('-')
    return slug or 'decision'


def _format_path(root: Path, path: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()
