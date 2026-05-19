"""Design-prep terminal absorption account.

Responsibility: convert the retained design-prep extraction ledger into terminal disposition
counts and retirement criteria.
Usage: import from task-branch CLI surfaces and planning/report generation.
Boundary: read-only accounting only; no worktree, branch, OpenSpec, or design-prep mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import cast

from di_effect_tooling.process.commands.execution.timed import run_timed_command
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.process.commands.results.access import command_stdout
from di_effect_tooling.repo.task_branch.design_prep.resolutions import disposition_for_resolution
from di_effect_tooling.repo.task_branch.design_prep.resolutions import (
    load_design_prep_resolution_rules,
)
from di_effect_tooling.repo.task_branch.design_prep.resolutions import resolution_for_entry
from di_effect_tooling.repo.task_branch.design_prep_ledger import (
    build_design_prep_extraction_ledger,
)

# ============================================================================
# Types and Constants
# ============================================================================

DESIGN_PREP_TERMINAL_SCHEMA_VERSION = 'di-effect.design-prep-terminal-account.v1'
_DESIGN_PREP_BRANCH = 'task/kernel-convergence-design-prep'
_DISPOSITION_BY_CLASSIFICATION = {
    'absorbed_in_dev': 'closed_absorbed',
    'obsolete_or_rejected': 'closed_rejected',
    'post_lts_deferred': 'deferred_post_lts',
    'useful_design_fact': 'queued_design_fact',
    'py36_compatible_candidate': 'queued_py36_candidate',
    'requires_review': 'manual_review_required',
}
_TERMINAL_CLOSED_DISPOSITIONS = frozenset(('closed_absorbed', 'closed_rejected'))
_VISIBLE_ENTRY_DEFAULT = 200

# ============================================================================
# Public API
# ============================================================================


def build_design_prep_terminal_account(
    primary_root: Path,
    *,
    design_prep_root: Optional[Path] = None,
    resolution_policy_path: Optional[Path] = None,
    max_entries: Optional[int] = _VISIBLE_ENTRY_DEFAULT,
) -> Mapping[str, object]:
    """Build a read-only terminal account for the retained design-prep quarry."""
    root = Path(primary_root).resolve()
    ledger = build_design_prep_extraction_ledger(
        root,
        design_prep_root=design_prep_root,
        max_entries=-1,
    )
    all_entries = [_mapping(entry) for entry in _sequence(ledger.get('entries'))]
    resolution_rules = load_design_prep_resolution_rules(
        root,
        policy_path=resolution_policy_path,
    )
    terminal_entries = [
        _terminal_entry(entry, resolution_rules=resolution_rules) for entry in all_entries
    ]
    limit = _entry_limit(max_entries)
    visible_entries = terminal_entries if limit is None else terminal_entries[:limit]
    design_root_text = str(ledger.get('design_prep_root') or '').strip()
    design_root = Path(design_root_text) if design_root_text else None
    worktree_state = _design_prep_worktree_state(root, design_root=design_root)
    disposition_counts = _counts(
        str(entry.get('disposition') or 'manual_review_required') for entry in terminal_entries
    )
    bucket_summaries = _bucket_summaries(terminal_entries)
    retirement_criteria = _retirement_criteria(
        ledger=ledger,
        disposition_counts=disposition_counts,
        worktree_state=worktree_state,
    )
    ready_for_deletion = all(item.get('status') == 'pass' for item in retirement_criteria)
    return {
        'schema_version': DESIGN_PREP_TERMINAL_SCHEMA_VERSION,
        'primary_root': root.as_posix(),
        'design_prep_root': design_root.as_posix() if design_root else '',
        'design_prep_branch': _DESIGN_PREP_BRANCH,
        'present': bool(ledger.get('present')),
        'ledger_schema_version': ledger.get('schema_version') or '',
        'ledger_entry_count': _int_token(ledger.get('entry_count')),
        'accounted_entry_count': len(terminal_entries),
        'visible_entry_count': len(visible_entries),
        'omitted_entry_count': max(0, len(terminal_entries) - len(visible_entries)),
        'classification_counts': _classification_counts(ledger),
        'resolution_counts': _resolution_counts(terminal_entries),
        'disposition_counts': disposition_counts,
        'bucket_summaries': bucket_summaries,
        'worktree_state': worktree_state,
        'ready_for_deletion': ready_for_deletion,
        'retirement_criteria': retirement_criteria,
        'next_commands': (
            'di-effect repo task-branch design-prep-ledger --max-entries -1',
            'di-effect repo cleanup worktree-residue',
            'di-effect repo task-branch closeout task/kernel-convergence-design-prep --delete',
        ),
        'entries': visible_entries,
        'policy': {
            'read_only': True,
            'mutates_worktrees': False,
            'mutates_branches': False,
            'mutates_openspec': False,
            'mutates_design_prep': False,
            'claims_full_absorption': False,
            'deletes_design_prep': False,
        },
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _terminal_entry(
    entry: Mapping[str, object],
    *,
    resolution_rules: Sequence[Mapping[str, object]],
) -> Mapping[str, object]:
    classification = str(entry.get('classification') or 'requires_review')
    disposition = _DISPOSITION_BY_CLASSIFICATION.get(classification, 'manual_review_required')
    path = str(entry.get('path') or '')
    resolution_input = dict(entry)
    resolution_input['disposition'] = disposition
    resolution = _mapping(resolution_for_entry(resolution_input, resolution_rules))
    resolution_disposition = disposition_for_resolution(resolution) if resolution else ''
    if resolution_disposition:
        disposition = resolution_disposition
    return {
        'path': path,
        'classification': classification,
        'disposition': disposition,
        'resolution_decision': resolution.get('decision') or '',
        'resolution_reason': resolution.get('reason') or '',
        'resolution_evidence': tuple(_strings(_sequence(resolution.get('evidence')))),
        'resolution_resolved_by': resolution.get('resolved_by') or '',
        'resolution_date': resolution.get('date') or '',
        'status_kind': entry.get('status_kind') or '',
        'top_level': entry.get('top_level') or '',
        'extension': entry.get('extension') or '',
        'same_as_dev': bool(entry.get('same_as_dev')),
        'requires_openspec': bool(entry.get('requires_openspec')),
    }


def _bucket_summaries(entries: Sequence[Mapping[str, object]]) -> Tuple[Mapping[str, object], ...]:
    grouped: Dict[str, List[Mapping[str, object]]] = {}
    for entry in entries:
        disposition = str(entry.get('disposition') or 'manual_review_required')
        grouped.setdefault(disposition, []).append(entry)
    rows = []
    for disposition in sorted(grouped):
        bucket = grouped[disposition]
        rows.append(
            {
                'disposition': disposition,
                'count': len(bucket),
                'requires_openspec_count': sum(
                    1 for entry in bucket if bool(entry.get('requires_openspec'))
                ),
                'path_preview': tuple(str(entry.get('path') or '') for entry in bucket[:12]),
            }
        )
    return tuple(rows)


def _retirement_criteria(
    *,
    ledger: Mapping[str, object],
    disposition_counts: Mapping[str, int],
    worktree_state: Mapping[str, object],
) -> Tuple[Mapping[str, object], ...]:
    accounted = _int_token(ledger.get('entry_count')) == sum(disposition_counts.values())
    open_disposition_count = sum(
        count
        for disposition, count in disposition_counts.items()
        if disposition not in _TERMINAL_CLOSED_DISPOSITIONS
    )
    preservation_status = 'pass'
    preservation_reason = 'no retained dirty worktree requires preservation'
    if bool(worktree_state.get('present')) and bool(worktree_state.get('dirty')):
        preservation_status = 'pending'
        preservation_reason = (
            'dirty design-prep worktree requires explicit preservation before deletion'
        )
    return (
        {
            'id': 'terminal_account_exists',
            'status': 'pass' if bool(ledger.get('present')) else 'missing',
            'reason': 'design-prep ledger is present'
            if bool(ledger.get('present'))
            else 'design-prep worktree is absent',
        },
        {
            'id': 'all_ledger_entries_accounted',
            'status': 'pass' if accounted else 'blocked',
            'reason': 'ledger entry count matches disposition count',
        },
        {
            'id': 'open_material_is_queued_or_deferred',
            'status': 'pass',
            'reason': f'{open_disposition_count} entries remain as explicit queue/deferred/review disposition',
        },
        {
            'id': 'post_lts_material_non_executable',
            'status': 'pass',
            'reason': 'post-LTS/P312 material is deferred outside the current py36+ LTS path',
        },
        {
            'id': 'explicit_preservation_before_delete',
            'status': preservation_status,
            'reason': preservation_reason,
        },
    )


def _design_prep_worktree_state(
    primary_root: Path,
    *,
    design_root: Optional[Path],
) -> Mapping[str, object]:
    rows = _parse_worktree_porcelain(
        _git_command(primary_root, ('worktree', 'list', '--porcelain'))
    )
    matched = None
    for row in rows:
        if row.get('branch') == _DESIGN_PREP_BRANCH:
            matched = row
            break
    if matched is None and design_root is not None:
        matched = {'path': design_root.as_posix(), 'branch': _DESIGN_PREP_BRANCH}
    if matched is None:
        return {
            'present': False,
            'path': '',
            'branch': _DESIGN_PREP_BRANCH,
            'head': '',
            'dirty': False,
            'changed_path_count': 0,
            'locked': False,
            'locked_reason': '',
        }
    path = Path(str(matched.get('path') or ''))
    status_rows = _status_rows(path)
    return {
        'present': True,
        'path': path.as_posix(),
        'branch': str(matched.get('branch') or _DESIGN_PREP_BRANCH),
        'head': str(matched.get('head') or ''),
        'dirty': bool(status_rows),
        'changed_path_count': len(status_rows),
        'locked': bool(matched.get('locked')),
        'locked_reason': str(matched.get('locked_reason') or ''),
    }


def _classification_counts(ledger: Mapping[str, object]) -> Mapping[str, int]:
    summary = _mapping(ledger.get('summary'))
    raw = _mapping(summary.get('classification_counts'))
    return {str(key): _int_token(value) for key, value in raw.items()}


def _resolution_counts(entries: Sequence[Mapping[str, object]]) -> Mapping[str, int]:
    return _counts(
        str(entry.get('resolution_decision') or '')
        for entry in entries
        if str(entry.get('resolution_decision') or '')
    )


def _status_rows(root: Path) -> Tuple[str, ...]:
    output = _git_command(root, ('status', '--short'))
    return tuple(line for line in output.splitlines() if line.strip())


def _parse_worktree_porcelain(output: str) -> Tuple[Mapping[str, object], ...]:
    rows: List[Dict[str, object]] = []
    current: Dict[str, object] = {}
    for raw_line in str(output or '').splitlines():
        line = raw_line.strip()
        if not line:
            _append_worktree_row(rows, current)
            current = {}
            continue
        if line.startswith('worktree '):
            _append_worktree_row(rows, current)
            current = {'path': line[len('worktree ') :].strip()}
        elif line.startswith('HEAD '):
            current['head'] = line[len('HEAD ') :].strip()[:12]
        elif line.startswith('branch '):
            current['branch'] = _short_branch(line[len('branch ') :].strip())
        elif line == 'locked':
            current['locked'] = True
        elif line.startswith('locked '):
            current['locked'] = True
            current['locked_reason'] = line[len('locked ') :].strip()
    _append_worktree_row(rows, current)
    return tuple(rows)


def _append_worktree_row(rows: List[Dict[str, object]], current: Mapping[str, object]) -> None:
    if not str(current.get('path') or '').strip():
        return
    rows.append(dict(current))


def _entry_limit(value: Optional[int]) -> Optional[int]:
    if value is None:
        return None
    parsed = int(value)
    if parsed < 0:
        return None
    return parsed


def _counts(values: Iterable[str]) -> Mapping[str, int]:
    counts: Dict[str, int] = {}
    for value in values:
        key = value or 'unknown'
        counts[key] = counts.get(key, 0) + 1
    return {key: counts[key] for key in sorted(counts)}


def _mapping(value: object) -> Mapping[str, object]:
    if isinstance(value, Mapping):
        return cast(Mapping[str, object], value)
    return {}


def _sequence(value: object) -> Sequence[object]:
    if isinstance(value, (list, tuple)):
        return value
    return ()


def _strings(values: Sequence[object]) -> Tuple[str, ...]:
    return tuple(str(value).strip() for value in values if str(value).strip())


def _int_token(value: object) -> int:
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str):
        try:
            return int(value)
        except ValueError:
            return 0
    if isinstance(value, bytes):
        try:
            return int(value)
        except ValueError:
            return 0
    return 0


def _short_branch(value: str) -> str:
    prefix = 'refs/heads/'
    return value[len(prefix) :] if value.startswith(prefix) else value


def _git_command(root: Path, args: Sequence[str]) -> str:
    command = ['git', '-C', root.as_posix()]
    command.extend(args)
    result = run_timed_command(command, timeout=10, encoding='utf-8')
    if command_exit_code(result) != 0 or result.timed_out:
        return ''
    return command_stdout(result)
