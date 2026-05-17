"""Design-prep resolution ledger.

Responsibility: load tracked per-path decisions for retained design-prep terminal queues.
Usage: import from terminal/slice accounting and task-branch CLI surfaces.
Boundary: read-only policy projection only; no worktree, branch, OpenSpec, or design-prep mutation.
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

from di_effect_stdlib.config.loaders.formats.toml import load_optional_toml_mapping
from di_effect_tooling.repo.task_branch.design_prep_ledger import (
    build_design_prep_extraction_ledger,
)

# ============================================================================
# Types and Constants
# ============================================================================

DESIGN_PREP_RESOLUTION_LEDGER_SCHEMA_VERSION = 'di-effect.design-prep-resolution-ledger.v1'
DESIGN_PREP_RESOLUTION_POLICY_PATH = Path('.config/tooling/repo/design_prep_resolutions.toml')
_DECISION_TO_DISPOSITION = {
    'absorbed': 'closed_absorbed',
    'rejected': 'closed_rejected',
    'deferred_post_lts': 'deferred_post_lts',
    'manual_review': 'manual_review_required',
}

# ============================================================================
# Public API
# ============================================================================


def build_design_prep_resolution_ledger(
    primary_root: Path,
    *,
    design_prep_root: Optional[Path] = None,
    policy_path: Optional[Path] = None,
) -> Mapping[str, object]:
    """Build a read-only report for tracked design-prep resolution decisions."""
    root = Path(primary_root).resolve()
    source_entries = _resolution_entries(root, policy_path=policy_path)
    duplicate_paths = _duplicate_paths(source_entries)
    terminal = build_design_prep_extraction_ledger(
        root,
        design_prep_root=design_prep_root,
        max_entries=-1,
    )
    terminal_paths = frozenset(
        str(entry.get('path') or '') for entry in _mappings(terminal.get('entries'))
    )
    entries = tuple(
        _project_resolution_entry(
            entry,
            duplicate_paths=duplicate_paths,
            terminal_paths=terminal_paths,
        )
        for entry in source_entries
    )
    errors = tuple(
        error for entry in entries for error in _strings(_sequence(entry.get('errors'))) if error
    )
    applied_entries = tuple(entry for entry in entries if bool(entry.get('applied_to_terminal')))
    stale_entries = tuple(entry for entry in entries if bool(entry.get('stale_resolution')))
    return {
        'schema_version': DESIGN_PREP_RESOLUTION_LEDGER_SCHEMA_VERSION,
        'primary_root': root.as_posix(),
        'design_prep_root': terminal.get('design_prep_root') or '',
        'design_prep_branch': terminal.get('design_prep_branch') or '',
        'policy_path': _resolve_policy_path(root, policy_path).as_posix(),
        'terminal_schema_version': terminal.get('schema_version') or '',
        'terminal_entry_count': _int_token(terminal.get('entry_count')),
        'resolution_count': len(entries),
        'applied_resolution_count': len(applied_entries),
        'stale_resolution_count': len(stale_entries),
        'error_count': len(errors),
        'decision_counts': _counts(str(entry.get('decision') or '') for entry in entries),
        'applied_decision_counts': _counts(
            str(entry.get('decision') or '') for entry in applied_entries
        ),
        'disposition_counts': _counts(str(entry.get('disposition') or '') for entry in entries),
        'errors': errors,
        'entries': entries,
        'policy': {
            'read_only': True,
            'mutates_worktrees': False,
            'mutates_branches': False,
            'mutates_openspec': False,
            'mutates_design_prep': False,
            'requires_explicit_reason': True,
            'requires_evidence': True,
        },
    }


def load_design_prep_resolution_overrides(
    primary_root: Path,
    *,
    policy_path: Optional[Path] = None,
) -> Mapping[str, Mapping[str, object]]:
    """Load valid path-indexed resolution entries for terminal disposition overrides."""
    root = Path(primary_root).resolve()
    entries = _resolution_entries(root, policy_path=policy_path)
    duplicate_paths = _duplicate_paths(entries)
    overrides: Dict[str, Mapping[str, object]] = {}
    for entry in entries:
        path = str(entry.get('path') or '')
        if not path or path in duplicate_paths or _sequence(entry.get('errors')):
            continue
        overrides[path] = entry
    return overrides


def disposition_for_resolution(entry: Mapping[str, object]) -> str:
    """Return the terminal disposition for one valid resolution entry."""
    return _DECISION_TO_DISPOSITION.get(str(entry.get('decision') or ''), '')


# ============================================================================
# Private Helpers
# ============================================================================


def _resolution_entries(
    primary_root: Path,
    *,
    policy_path: Optional[Path],
) -> Tuple[Mapping[str, object], ...]:
    payload = load_optional_toml_mapping(_resolve_policy_path(primary_root, policy_path))
    raw_rows = _sequence(payload.get('resolution'))
    return tuple(_parse_resolution_row(row) for row in raw_rows)


def _resolve_policy_path(primary_root: Path, policy_path: Optional[Path]) -> Path:
    if policy_path is None:
        return Path(primary_root).resolve() / DESIGN_PREP_RESOLUTION_POLICY_PATH
    candidate = Path(policy_path)
    if candidate.is_absolute():
        return candidate
    return Path(primary_root).resolve() / candidate


def _parse_resolution_row(row: object) -> Mapping[str, object]:
    data = _mapping(row)
    path = _normalize_path(data.get('path'))
    decision = str(data.get('decision') or '').strip()
    reason = str(data.get('reason') or '').strip()
    evidence = tuple(_strings(_sequence(data.get('evidence'))))
    resolved_by = str(data.get('resolved_by') or '').strip()
    date = str(data.get('date') or '').strip()
    errors = _entry_errors(
        path=path,
        decision=decision,
        reason=reason,
        evidence=evidence,
        resolved_by=resolved_by,
        date=date,
    )
    return {
        'path': path,
        'decision': decision,
        'disposition': _DECISION_TO_DISPOSITION.get(decision, ''),
        'reason': reason,
        'evidence': evidence,
        'resolved_by': resolved_by,
        'date': date,
        'errors': errors,
    }


def _project_resolution_entry(
    entry: Mapping[str, object],
    *,
    duplicate_paths: Sequence[str],
    terminal_paths: Sequence[str],
) -> Mapping[str, object]:
    path = str(entry.get('path') or '')
    errors = list(_strings(_sequence(entry.get('errors'))))
    if path in duplicate_paths:
        errors.append('duplicate resolution path: {}'.format(path))
    has_errors = bool(errors)
    applied = bool(path) and not has_errors and path in terminal_paths
    stale = bool(path) and not has_errors and path not in terminal_paths
    result = dict(entry)
    result['errors'] = tuple(errors)
    result['applied_to_terminal'] = applied
    result['stale_resolution'] = stale
    return result


def _entry_errors(
    *,
    path: str,
    decision: str,
    reason: str,
    evidence: Sequence[str],
    resolved_by: str,
    date: str,
) -> Tuple[str, ...]:
    errors: List[str] = []
    if not path:
        errors.append('resolution path must be a non-empty relative path')
    if decision not in _DECISION_TO_DISPOSITION:
        errors.append('unsupported resolution decision: {}'.format(decision or '<empty>'))
    if not reason:
        errors.append('resolution reason is required for {}'.format(path or '<unknown>'))
    if not evidence:
        errors.append('resolution evidence is required for {}'.format(path or '<unknown>'))
    if not resolved_by:
        errors.append('resolution resolved_by is required for {}'.format(path or '<unknown>'))
    if not date:
        errors.append('resolution date is required for {}'.format(path or '<unknown>'))
    return tuple(errors)


def _duplicate_paths(entries: Sequence[Mapping[str, object]]) -> Tuple[str, ...]:
    counts: Dict[str, int] = {}
    for entry in entries:
        path = str(entry.get('path') or '')
        if not path:
            continue
        counts[path] = counts.get(path, 0) + 1
    return tuple(sorted(path for path, count in counts.items() if count > 1))


def _normalize_path(value: object) -> str:
    text = str(value or '').strip().replace('\\', '/')
    while text.startswith('./'):
        text = text[2:]
    if not text or text.startswith('/'):
        return ''
    parts = [part for part in text.split('/') if part and part != '.']
    if any(part == '..' for part in parts):
        return ''
    return '/'.join(parts)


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


def _mappings(value: object) -> Tuple[Mapping[str, object], ...]:
    return tuple(_mapping(item) for item in _sequence(value))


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
    return 0
