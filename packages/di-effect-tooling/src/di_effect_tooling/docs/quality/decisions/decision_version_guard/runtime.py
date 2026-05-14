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
from pathlib import Path
from typing import Dict
from typing import List
from typing import NamedTuple
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.docs.quality.scan_runtime import emit_findings
from di_effect_tooling.process.commands.execution.run import run_command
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
    r'^docs/(adr|dec)/(accepted|archive)/(adr|dec)-\d{3}-[a-z0-9-]+\.md$'
)
_SEMANTIC_FIELDS = ('Decision Version', 'Decision Change Date')
_REVIEW_FIELD = 'Record Review Date'
_FRONTMATTER_FIELDS = ('decision_version', 'decision_changed', 'record_reviewed')
_LEDGER_COLUMN_COUNT = 5
_AUTO_BASE_REF = 'AUTO'
_LedgerRow = NamedTuple(
    '_LedgerRow',
    [
        ('version', str),
        ('date', str),
        ('change_class', str),
        ('authority_delta', str),
        ('evidence', str),
    ],
)
_Snapshot = NamedTuple(
    '_Snapshot',
    [
        ('fields', Dict[str, str]),
        ('frontmatter', Dict[str, str]),
        ('rows', List[_LedgerRow]),
    ],
)

# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Run the changed-file decision semantic-version guard."""
    root = repo_root()
    requested_base_ref = str(getattr(args, 'base_ref', '') or _AUTO_BASE_REF).strip()
    base_ref = _resolve_base_ref(root, requested_base_ref)
    findings: List[str] = []
    for path in _changed_record_paths(root, base_ref):
        rel = _format_path(root, path)
        old_text = _git_show(root, base_ref, rel)
        new_text = read_text(path, encoding='utf-8') if path.is_file() else ''
        findings.extend(_diff_findings(rel, old_text, new_text))
    return emit_findings(
        'Decision version guard',
        findings,
        success_detail='ADR/DEC semantic diffs have canonical transaction shape',
    )


def diff_findings_for_text(rel: str, old_text: str, new_text: str) -> List[str]:
    """Return guard findings for tests and other in-memory callers."""
    return _diff_findings(rel, old_text, new_text)


# ============================================================================
# Private Helpers
# ============================================================================


def _changed_record_paths(root: Path, base_ref: str) -> List[Path]:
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


def _changed_record_paths_for_ref(root: Path, base_ref: str) -> List[str]:
    tracked = _git_lines(
        root, ['git', 'diff', '--name-only', base_ref, '--', 'docs/adr', 'docs/dec']
    )
    untracked = []
    if base_ref == 'HEAD':
        untracked = _git_lines(
            root,
            ['git', 'ls-files', '--others', '--exclude-standard', '--', 'docs/adr', 'docs/dec'],
        )
    return sorted(rel for rel in {*tracked, *untracked} if _PRIMARY_RECORD_RE.match(rel))


def _git_show(root: Path, base_ref: str, rel: str) -> str:
    try:
        result = run_command(
            ['git', 'show', '{}:{}'.format(base_ref, rel)],
            cwd=str(root),
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
        )
    except OSError:
        return ''
    if result.returncode != 0:
        return ''
    return result.stdout


def _git_lines(root: Path, command: Sequence[str]) -> List[str]:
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
    if result.returncode != 0:
        return []
    return [line.strip() for line in result.stdout.splitlines() if line.strip()]


def _diff_findings(rel: str, old_text: str, new_text: str) -> List[str]:
    old = _snapshot(old_text)
    new = _snapshot(new_text)
    if not old_text:
        return _new_record_findings(rel, new)
    if not _semantic_changed(old, new):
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


def _new_record_findings(rel: str, new: _Snapshot) -> List[str]:
    findings: List[str] = []
    if new.fields.get('Decision Version', '') != '1.0':
        findings.append('{}: new decision records must start at Decision Version 1.0'.format(rel))
    if not new.rows:
        findings.append('{}: new decision records must include an initial ledger row'.format(rel))
        return findings
    latest = new.rows[0]
    if latest.version != new.fields.get('Decision Version', ''):
        findings.append('{}: initial ledger row must match Decision Version'.format(rel))
    if latest.date != new.fields.get('Decision Change Date', ''):
        findings.append('{}: initial ledger row must match Decision Change Date'.format(rel))
    findings.extend(_frontmatter_mirror_findings(rel, new))
    return findings


def _transaction_shape_findings(rel: str, old: _Snapshot, new: _Snapshot) -> List[str]:
    findings: List[str] = []
    old_version = old.fields.get('Decision Version', '')
    new_version = new.fields.get('Decision Version', '')
    if not (_VERSION_RE.match(old_version) and _VERSION_RE.match(new_version)):
        findings.append('{}: Decision Version diff must use major.minor values'.format(rel))
    elif _parse_version(new_version) <= _parse_version(old_version):
        findings.append(
            '{}: Decision Version diff must advance from {} to a greater version'.format(
                rel,
                old_version,
            )
        )
    if len(new.rows) != len(old.rows) + 1 or new.rows[1:] != old.rows:
        findings.append(
            '{}: Decision Change Ledger edits must prepend exactly one new row and preserve history'.format(
                rel
            )
        )
    elif new.rows[0].version != new_version:
        findings.append('{}: new ledger row must match new Decision Version'.format(rel))
    elif new.rows[0].date != new.fields.get('Decision Change Date', ''):
        findings.append('{}: new ledger row must match new Decision Change Date'.format(rel))
    if old.rows and old.rows[0].version != old_version:
        findings.append('{}: old latest ledger row did not match old Decision Version'.format(rel))
    findings.extend(_frontmatter_mirror_findings(rel, new))
    return findings


def _frontmatter_mirror_findings(rel: str, snapshot: _Snapshot) -> List[str]:
    mirrors = (
        ('decision_version', 'Decision Version'),
        ('decision_changed', 'Decision Change Date'),
        ('record_reviewed', 'Record Review Date'),
    )
    findings: List[str] = []
    for frontmatter_field, body_field in mirrors:
        if snapshot.frontmatter.get(frontmatter_field, '') != snapshot.fields.get(body_field, ''):
            findings.append(
                '{}: frontmatter {} must mirror {}'.format(
                    rel,
                    frontmatter_field,
                    body_field,
                )
            )
    return findings


def _metadata_fields(text: str) -> Dict[str, str]:
    fields: Dict[str, str] = {}
    for match in _FIELD_RE.finditer(text):
        fields.setdefault(match.group('name').strip(), match.group('value').strip())
    return fields


def _frontmatter_fields(text: str) -> Dict[str, str]:
    if not text.startswith('---\n'):
        return {}
    _start, remainder = text.split('---\n', 1)
    if '---\n' not in remainder:
        return {}
    block, _body = remainder.split('---\n', 1)
    fields: Dict[str, str] = {}
    for line in block.splitlines():
        if line.startswith((' ', '\t')) or ':' not in line:
            continue
        name, value = line.split(':', 1)
        fields[name.strip()] = value.strip().strip('\'"')
    return fields


def _ledger_rows(text: str) -> List[_LedgerRow]:
    if _LEDGER_HEADING not in text:
        return []
    rows: List[_LedgerRow] = []
    for line in text.split(_LEDGER_HEADING, 1)[1].splitlines():
        if line.startswith('## '):
            break
        if not _LEDGER_ROW_RE.match(line):
            continue
        cells = [cell.strip() for cell in line.strip().strip('|').split('|')]
        if len(cells) < _LEDGER_COLUMN_COUNT or cells[0].lower() == 'version':
            continue
        rows.append(
            _LedgerRow(
                version=cells[0],
                date=cells[1],
                change_class=cells[2],
                authority_delta=cells[3],
                evidence=cells[4],
            )
        )
    return rows


def _parse_version(value: str) -> Tuple[int, int]:
    major, minor = value.split('.', 1)
    return int(major), int(minor)


def _format_path(root: Path, path: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()
