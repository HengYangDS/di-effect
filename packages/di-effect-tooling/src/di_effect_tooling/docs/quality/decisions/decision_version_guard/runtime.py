"""Diff-aware decision-record semantic version guard.

Responsibility: reject ADR/DEC semantic metadata or ledger diffs that do not have the canonical
decision-update transaction shape.
Usage: invoked by ``di-effect docs check quality decision-version-guard``.
Boundary: changed-file diff validation only; steady-state record validation lives in metadata checks.
"""

# ============================================================================
# Imports
# ============================================================================

import re
import subprocess
from collections.abc import Sequence
from pathlib import Path

from attrs import frozen

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.docs.decisions.ledger.semantics import initial_ledger_findings
from di_effect_tooling.docs.decisions.ledger.semantics import semantic_version_findings
from di_effect_tooling.docs.quality.scan_runtime import emit_findings
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_ok
from di_effect_tooling.process.commands.results.access import command_stdout
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

_FIELD_RE = re.compile(
    r'^-\s+\*\*(?P<name>[^*]+)\*\*:[ \t]*(?P<value>.*?)[ \t]*$',
    re.MULTILINE,
)
_LEDGER_HEADING = '## Decision Change Ledger'
_LEDGER_ROW_RE = re.compile(r'^\|\s*(?P<version>\d+\.\d+)\s*\|')
_VERSION_RE = re.compile(r'^\d+\.\d+$')
_PRIMARY_RECORD_RE = re.compile(
    r'^docs/decisions/(adr|dec)/(accepted|archive)/(adr|dec)-\d{3}-[a-z0-9-]+\.md$'
)
_SEMANTIC_FIELDS = ('Decision Version', 'Decision Change Date')
_REVIEW_FIELD = 'Record Review Date'
_FRONTMATTER_FIELDS = ('decision_version', 'decision_changed', 'record_reviewed')
_LEDGER_COLUMN_COUNT = 6
_GIT_RENAME_STATUS_FIELD_COUNT = 3
_AUTO_BASE_REF = 'AUTO'

# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Run the changed-file decision semantic-version guard."""
    root = repo_root()
    requested_base_ref = str(getattr(args, 'base_ref', '') or _AUTO_BASE_REF).strip()
    base_ref = _resolve_base_ref(root, requested_base_ref)
    rename_sources = _renamed_record_sources(root, base_ref)
    findings: list[str] = []
    for path in _changed_record_paths(root, base_ref):
        rel = _format_path(root, path)
        old_text = _git_show(root, base_ref, rename_sources.get(rel, rel))
        new_text = read_text(path, encoding='utf-8') if path.is_file() else ''
        findings.extend(_diff_findings(rel, old_text, new_text))
    return emit_findings(
        'Decision version guard',
        findings,
        success_detail='ADR/DEC semantic diffs have canonical transaction shape',
    )


def diff_findings_for_text(rel: str, old_text: str, new_text: str) -> list[str]:
    """Return guard findings for tests and other in-memory callers."""
    return _diff_findings(rel, old_text, new_text)


# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _LedgerRow:
    version: str
    date: str
    change_class: str
    authority_delta: str
    impact: str
    evidence: str


@frozen
class _Snapshot:
    fields: dict[str, str]
    frontmatter: dict[str, str]
    rows: list[_LedgerRow]


def _changed_record_paths(root: Path, base_ref: str) -> list[Path]:
    return [root / rel for rel in _changed_record_paths_for_ref(root, base_ref)]


def _resolve_base_ref(root: Path, requested_base_ref: str) -> str:
    """Resolve AUTO to a worktree or latest-commit decision diff base."""
    token = str(requested_base_ref or '').strip() or _AUTO_BASE_REF
    if token.upper() != _AUTO_BASE_REF:
        return token
    if _changed_record_paths_for_ref(root, 'HEAD'):
        return 'HEAD'
    if _git_lines(root, ['git', 'rev-parse', '--verify', 'HEAD^']) and (
        _changed_record_paths_for_ref(root, 'HEAD^')
    ):
        return 'HEAD^'
    return 'HEAD'


def _changed_record_paths_for_ref(root: Path, base_ref: str) -> list[str]:
    tracked = _git_lines(
        root,
        ['git', 'diff', '--name-only', base_ref, '--', 'docs/decisions/adr', 'docs/decisions/dec'],
    )
    untracked = []
    if base_ref == 'HEAD':
        untracked = _git_lines(
            root,
            [
                'git',
                'ls-files',
                '--others',
                '--exclude-standard',
                '--',
                'docs/decisions/adr',
                'docs/decisions/dec',
            ],
        )
    return sorted(rel for rel in {*tracked, *untracked} if _PRIMARY_RECORD_RE.match(rel))


def _renamed_record_sources(root: Path, base_ref: str) -> dict[str, str]:
    lines = _git_lines(
        root,
        [
            'git',
            'diff',
            '--name-status',
            '--find-renames=40%',
            base_ref,
            '--',
            'docs/adr',
            'docs/dec',
            'docs/decisions/adr',
            'docs/decisions/dec',
        ],
    )
    sources: dict[str, str] = {}
    for line in lines:
        parts = line.split('\t')
        if len(parts) != _GIT_RENAME_STATUS_FIELD_COUNT or not parts[0].startswith('R'):
            continue
        _status, old_rel, new_rel = parts
        if _PRIMARY_RECORD_RE.match(new_rel):
            sources[new_rel] = old_rel
    return sources


def _git_show(root: Path, base_ref: str, rel: str) -> str:
    try:
        result = run_command(
            ['git', 'show', f'{base_ref}:{rel}'],
            cwd=str(root),
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
        )
    except OSError:
        return ''
    if not command_ok(result):
        return ''
    return command_stdout(result)


def _git_lines(root: Path, command: Sequence[str]) -> list[str]:
    try:
        result = run_command(
            list(command),
            cwd=str(root),
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
        )
    except OSError:
        return []
    if not command_ok(result):
        return []
    return [line.strip() for line in command_stdout(result).splitlines() if line.strip()]


def _diff_findings(rel: str, old_text: str, new_text: str) -> list[str]:
    old = _snapshot(old_text)
    new = _snapshot(new_text)
    if not old_text:
        return _new_record_findings(rel, new)
    if not _semantic_changed(old, new):
        return []
    if _ledger_evidence_migration_only(old, new):
        return []
    if _review_only_change(old, new):
        return []
    return _transaction_shape_findings(rel, old, new)


def _snapshot(text: str) -> _Snapshot:
    return _Snapshot(
        fields=_metadata_fields(text),
        frontmatter=_frontmatter_fields(text),
        rows=_ledger_rows(text),
    )


def _semantic_changed(old: _Snapshot, new: _Snapshot) -> bool:
    for field in [*_SEMANTIC_FIELDS, _REVIEW_FIELD]:
        if old.fields.get(field, '') != new.fields.get(field, ''):
            return True
    for field in _FRONTMATTER_FIELDS:
        if old.frontmatter.get(field, '') != new.frontmatter.get(field, ''):
            return True
    return old.rows != new.rows


def _review_only_change(old: _Snapshot, new: _Snapshot) -> bool:
    semantic_same = all(
        old.fields.get(field, '') == new.fields.get(field, '') for field in _SEMANTIC_FIELDS
    )
    frontmatter_same = all(
        old.frontmatter.get(field, '') == new.frontmatter.get(field, '')
        for field in ('decision_version', 'decision_changed')
    )
    rows_same = old.rows == new.rows
    return semantic_same and frontmatter_same and rows_same


def _new_record_findings(rel: str, new: _Snapshot) -> list[str]:
    findings: list[str] = []
    if new.fields.get('Decision Version', '') != '1.0':
        findings.append(f'{rel}: new decision records must start at Decision Version 1.0')
    if not new.rows:
        findings.append(f'{rel}: new decision records must include an initial ledger row')
        return findings
    latest = new.rows[0]
    findings.extend(
        initial_ledger_findings(
            rel,
            version=latest.version,
            change_class=latest.change_class,
        )
    )
    if latest.version != new.fields.get('Decision Version', ''):
        findings.append(f'{rel}: initial ledger row must match Decision Version')
    if latest.date != new.fields.get('Decision Change Date', ''):
        findings.append(f'{rel}: initial ledger row must match Decision Change Date')
    findings.extend(_frontmatter_mirror_findings(rel, new))
    return findings


def _transaction_shape_findings(rel: str, old: _Snapshot, new: _Snapshot) -> list[str]:
    findings: list[str] = []
    old_version = old.fields.get('Decision Version', '')
    new_version = new.fields.get('Decision Version', '')
    ledger_transition_valid = False
    if not (_VERSION_RE.match(old_version) and _VERSION_RE.match(new_version)):
        findings.append(f'{rel}: Decision Version diff must use major.minor values')
    elif _parse_version(new_version) <= _parse_version(old_version):
        findings.append(
            f'{rel}: Decision Version diff must advance from {old_version} to a greater version'
        )
    if len(new.rows) != len(old.rows) + 1 or new.rows[1:] != old.rows:
        findings.append(
            f'{rel}: Decision Change Ledger edits must prepend exactly one new row and preserve history'
        )
    elif new.rows[0].version != new_version:
        findings.append(f'{rel}: new ledger row must match new Decision Version')
    elif new.rows[0].date != new.fields.get('Decision Change Date', ''):
        findings.append(f'{rel}: new ledger row must match new Decision Change Date')
    else:
        ledger_transition_valid = True
    if ledger_transition_valid:
        findings.extend(
            semantic_version_findings(
                rel,
                current_version=old_version,
                next_version=new_version,
                change_class=new.rows[0].change_class,
                bump=_detected_bump(old_version, new_version),
            )
        )
    if old.rows and old.rows[0].version != old_version:
        findings.append(f'{rel}: old latest ledger row did not match old Decision Version')
    findings.extend(_frontmatter_mirror_findings(rel, new))
    return findings


def _frontmatter_mirror_findings(rel: str, snapshot: _Snapshot) -> list[str]:
    mirrors = (
        ('decision_version', 'Decision Version'),
        ('decision_changed', 'Decision Change Date'),
        ('record_reviewed', 'Record Review Date'),
    )
    findings: list[str] = []
    for frontmatter_field, body_field in mirrors:
        if snapshot.frontmatter.get(frontmatter_field, '') != snapshot.fields.get(body_field, ''):
            findings.append(f'{rel}: frontmatter {frontmatter_field} must mirror {body_field}')
    return findings


def _metadata_fields(text: str) -> dict[str, str]:
    fields: dict[str, str] = {}
    for match in _FIELD_RE.finditer(text):
        fields.setdefault(match.group('name').strip(), match.group('value').strip())
    return fields


def _frontmatter_fields(text: str) -> dict[str, str]:
    if not text.startswith('---\n'):
        return {}
    _start, remainder = text.split('---\n', 1)
    if '---\n' not in remainder:
        return {}
    block, _body = remainder.split('---\n', 1)
    fields: dict[str, str] = {}
    for line in block.splitlines():
        if line.startswith((' ', '\t')) or ':' not in line:
            continue
        name, value = line.split(':', 1)
        fields[name.strip()] = value.strip().strip('\'"')
    return fields


def _ledger_rows(text: str) -> list[_LedgerRow]:
    if _LEDGER_HEADING not in text:
        return []
    rows: list[_LedgerRow] = []
    for line in text.split(_LEDGER_HEADING, 1)[1].splitlines():
        if line.startswith('## '):
            break
        if not _LEDGER_ROW_RE.match(line):
            continue
        cells = [cell.strip() for cell in line.strip().strip('|').split('|')]
        if len(cells) < _LEDGER_COLUMN_COUNT or cells[0].lower() == 'version':
            continue
        rows.append(_ledger_row_from_cells(cells))
    return rows


def _ledger_evidence_migration_only(old: _Snapshot, new: _Snapshot) -> bool:
    semantic_same = all(
        old.fields.get(field, '') == new.fields.get(field, '') for field in _SEMANTIC_FIELDS
    )
    review_same = old.fields.get(_REVIEW_FIELD, '') == new.fields.get(_REVIEW_FIELD, '')
    frontmatter_same = old.frontmatter == new.frontmatter
    if not (semantic_same and review_same and frontmatter_same):
        return False
    if len(old.rows) != len(new.rows):
        return False
    changed = False
    for old_row, new_row in zip(old.rows, new.rows, strict=False):
        if _ledger_row_without_evidence(old_row) != _ledger_row_without_evidence(new_row):
            return False
        if old_row.evidence != new_row.evidence:
            changed = True
    return changed


def _ledger_row_without_evidence(row: _LedgerRow) -> tuple[str, str, str, str, str]:
    return (row.version, row.date, row.change_class, row.authority_delta, row.impact)


def _ledger_row_from_cells(cells: Sequence[str]) -> _LedgerRow:
    return _LedgerRow(
        version=cells[0],
        date=cells[1],
        change_class=cells[2],
        authority_delta=cells[3],
        impact=cells[4],
        evidence=cells[5],
    )


def _detected_bump(old_version: str, new_version: str) -> str:
    if not (_VERSION_RE.match(old_version or '') and _VERSION_RE.match(new_version or '')):
        return 'minor'
    old_major, _old_minor = _parse_version(old_version)
    new_major, new_minor = _parse_version(new_version)
    if new_major == old_major + 1 and new_minor == 0:
        return 'major'
    return 'minor'


def _parse_version(value: str) -> tuple[int, int]:
    major, minor = value.split('.', 1)
    return int(major), int(minor)


def _format_path(root: Path, path: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()
