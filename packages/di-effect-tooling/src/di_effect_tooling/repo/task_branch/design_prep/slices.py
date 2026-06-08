"""Design-prep terminal slice queue.

Responsibility: turn the design-prep terminal account into bounded future-work slices.
Usage: import from task-branch CLI surfaces and agent continuation reports.
Boundary: read-only queue projection only; no worktree, branch, OpenSpec, or design-prep mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path
from typing import cast

from di_effect_tooling.repo.task_branch.design_prep.terminal import (
    build_design_prep_terminal_account,
)

# ============================================================================
# Types and Constants
# ============================================================================

DESIGN_PREP_SLICE_QUEUE_SCHEMA_VERSION = 'di-effect.design-prep-terminal-slices.v1'
DESIGN_PREP_SLICE_REPORT_REF = 'var/artifacts/coordination/design_prep_terminal_slices.json'
DESIGN_PREP_RESOLUTION_POLICY_REF = '.config/tooling/repo/design_prep_resolutions.toml'
_DEFAULT_MAX_PATHS_PER_SLICE = 12
_DEFAULT_MAX_SLICES = 80
_CLOSED_DISPOSITIONS = frozenset(('closed_absorbed', 'closed_rejected'))
_ACTIONABLE_DISPOSITIONS = frozenset(('queued_design_fact', 'queued_epoch_candidate'))
_ACTION_BY_DISPOSITION = {
    'queued_design_fact': 'open_design_fact_slice',
    'queued_epoch_candidate': 'open_epoch_candidate_slice',
    'manual_review_required': 'manual_review_before_slice',
    'deferred_post_lts': 'defer_to_post_lts_pack',
    'closed_absorbed': 'closed_no_action',
    'closed_rejected': 'closed_no_action',
}
_DISPOSITION_PRIORITY = {
    'queued_design_fact': 10,
    'queued_epoch_candidate': 20,
    'manual_review_required': 70,
    'deferred_post_lts': 80,
    'closed_absorbed': 90,
    'closed_rejected': 91,
}

# ============================================================================
# Public API
# ============================================================================


def build_design_prep_terminal_slice_queue(
    primary_root: Path,
    *,
    design_prep_root: Path | None = None,
    resolution_policy_path: Path | None = None,
    disposition: str = '',
    top_level: str = '',
    include_closed: bool = False,
    max_paths_per_slice: int = _DEFAULT_MAX_PATHS_PER_SLICE,
    max_slices: int = _DEFAULT_MAX_SLICES,
) -> Mapping[str, object]:
    """Build a bounded read-only queue of terminal design-prep slices."""
    terminal = build_design_prep_terminal_account(
        primary_root,
        design_prep_root=design_prep_root,
        resolution_policy_path=resolution_policy_path,
        max_entries=-1,
    )
    entries = [
        entry
        for entry in (_mapping(item) for item in _sequence(terminal.get('entries')))
        if _include_entry(
            entry,
            disposition=disposition,
            top_level=top_level,
            include_closed=include_closed,
        )
    ]
    slices = _slice_entries(entries, max_paths_per_slice=max_paths_per_slice)
    ordered = _ordered_slices(slices)
    limit = _limit(max_slices)
    visible_slices = ordered if limit is None else ordered[:limit]
    current_lts_actionable_count = sum(
        1 for item in ordered if bool(item.get('current_lts_actionable'))
    )
    current_lts_terminal = _current_lts_terminal(
        design_prep_root=str(terminal.get('design_prep_root') or ''),
        entry_count=len(entries),
        current_lts_actionable_count=current_lts_actionable_count,
        disposition_counts=_counts(str(entry.get('disposition') or '') for entry in entries),
    )
    return {
        'schema_version': DESIGN_PREP_SLICE_QUEUE_SCHEMA_VERSION,
        'primary_root': str(terminal.get('primary_root') or Path(primary_root).resolve()),
        'design_prep_root': terminal.get('design_prep_root') or '',
        'design_prep_branch': terminal.get('design_prep_branch') or '',
        'terminal_schema_version': terminal.get('schema_version') or '',
        'terminal_accounted_entry_count': _int_token(terminal.get('accounted_entry_count')),
        'include_closed': bool(include_closed),
        'filters': {
            'disposition': str(disposition or ''),
            'top_level': str(top_level or ''),
        },
        'entry_count': len(entries),
        'slice_count': len(ordered),
        'visible_slice_count': len(visible_slices),
        'omitted_slice_count': max(0, len(ordered) - len(visible_slices)),
        'disposition_counts': _counts(str(entry.get('disposition') or '') for entry in entries),
        'action_counts': _counts(str(item.get('action') or '') for item in ordered),
        'current_lts_actionable_count': current_lts_actionable_count,
        'current_lts_terminal': current_lts_terminal,
        'recommended_slice_ids': tuple(
            str(item.get('slice_id') or '')
            for item in ordered
            if bool(item.get('current_lts_actionable'))
        )[:12],
        'slices': visible_slices,
        'policy': {
            'read_only': True,
            'mutates_worktrees': False,
            'mutates_branches': False,
            'mutates_openspec': False,
            'mutates_design_prep': False,
            'closed_excluded_by_default': True,
            'claims_current_support': False,
        },
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _include_entry(
    entry: Mapping[str, object],
    *,
    disposition: str,
    top_level: str,
    include_closed: bool,
) -> bool:
    entry_disposition = str(entry.get('disposition') or '')
    if not include_closed and entry_disposition in _CLOSED_DISPOSITIONS:
        return False
    if disposition and entry_disposition != disposition:
        return False
    return not (top_level and str(entry.get('top_level') or '') != top_level)


def _slice_entries(
    entries: Sequence[Mapping[str, object]],
    *,
    max_paths_per_slice: int,
) -> tuple[Mapping[str, object], ...]:
    grouped: dict[tuple[str, str, bool], list[Mapping[str, object]]] = {}
    for entry in entries:
        key = (
            str(entry.get('disposition') or ''),
            str(entry.get('top_level') or 'unknown'),
            bool(entry.get('requires_openspec')),
        )
        grouped.setdefault(key, []).append(entry)
    rows = []
    path_limit = _limit(max_paths_per_slice)
    for key, bucket in grouped.items():
        disposition, top_level, requires_openspec = key
        ordered_paths = sorted(str(entry.get('path') or '') for entry in bucket)
        preview = ordered_paths if path_limit is None else ordered_paths[:path_limit]
        action = _ACTION_BY_DISPOSITION.get(disposition, 'manual_review_before_slice')
        slice_id = _slice_id(disposition, top_level, requires_openspec)
        current_lts_actionable = disposition in _ACTIONABLE_DISPOSITIONS
        rows.append(
            {
                'slice_id': slice_id,
                'disposition': disposition,
                'top_level': top_level,
                'requires_openspec': bool(requires_openspec),
                'count': len(bucket),
                'requires_openspec_count': sum(
                    1 for entry in bucket if bool(entry.get('requires_openspec'))
                ),
                'action': action,
                'current_lts_actionable': current_lts_actionable,
                'path_preview': tuple(preview),
                'omitted_path_count': max(0, len(ordered_paths) - len(preview)),
                'absorption_batch': _absorption_batch(
                    slice_id=slice_id,
                    action=action,
                    count=len(bucket),
                    requires_openspec=bool(requires_openspec),
                    current_lts_actionable=current_lts_actionable,
                    path_preview=tuple(preview),
                    omitted_path_count=max(0, len(ordered_paths) - len(preview)),
                ),
            }
        )
    return tuple(rows)


def _ordered_slices(slices: Sequence[Mapping[str, object]]) -> tuple[Mapping[str, object], ...]:
    return tuple(
        sorted(
            slices,
            key=lambda item: (
                _DISPOSITION_PRIORITY.get(str(item.get('disposition') or ''), 60),
                str(item.get('top_level') or ''),
                not bool(item.get('requires_openspec')),
                str(item.get('slice_id') or ''),
            ),
        )
    )


def _slice_id(disposition: str, top_level: str, requires_openspec: bool) -> str:
    return 'design-prep/{}/{}/{}'.format(
        _slug(disposition),
        _slug(top_level or 'unknown'),
        'openspec' if requires_openspec else 'no-openspec',
    )


def _absorption_batch(
    *,
    slice_id: str,
    action: str,
    count: int,
    requires_openspec: bool,
    current_lts_actionable: bool,
    path_preview: Sequence[str],
    omitted_path_count: int,
) -> Mapping[str, object]:
    branch_slug = _slug(slice_id.replace('design-prep/', 'design-prep-absorb-'))
    return {
        'schema_version': 'di-effect.design-prep-absorption-batch.v1',
        'slice_id': slice_id,
        'action': action,
        'entry_count': count,
        'requires_openspec': bool(requires_openspec),
        'current_lts_actionable': bool(current_lts_actionable),
        'report_ref': DESIGN_PREP_SLICE_REPORT_REF,
        'resolution_policy_ref': DESIGN_PREP_RESOLUTION_POLICY_REF,
        'suggested_task_branch': f'task/{branch_slug}',
        'path_preview': tuple(path_preview),
        'omitted_path_count': omitted_path_count,
        'retains_design_prep_worktree': True,
        'mutates_design_prep': False,
    }


def _slug(value: str) -> str:
    chars = []
    for char in str(value or '').strip().lower():
        if char.isalnum():
            chars.append(char)
        elif char in ('-', '_', '.', '/'):
            chars.append('-')
        else:
            chars.append('-')
    text = ''.join(chars).strip('-')
    while '--' in text:
        text = text.replace('--', '-')
    return text or 'unknown'


def _limit(value: int | None) -> int | None:
    if value is None:
        return None
    parsed = int(value)
    if parsed < 0:
        return None
    return parsed


def _counts(values: Iterable[str]) -> Mapping[str, int]:
    counts: dict[str, int] = {}
    for value in values:
        key = value or 'unknown'
        counts[key] = counts.get(key, 0) + 1
    return {key: counts[key] for key in sorted(counts)}


def _current_lts_terminal(
    *,
    design_prep_root: str,
    entry_count: int,
    current_lts_actionable_count: int,
    disposition_counts: Mapping[str, int],
) -> bool:
    if current_lts_actionable_count > 0:
        return False
    if entry_count == 0:
        return bool(str(design_prep_root or '').strip())
    non_deferred = [
        key
        for key, value in disposition_counts.items()
        if key != 'deferred_post_lts' and _int_token(value) > 0
    ]
    return not non_deferred


def _mapping(value: object) -> Mapping[str, object]:
    if isinstance(value, Mapping):
        return cast('Mapping[str, object]', value)
    return {}


def _sequence(value: object) -> Sequence[object]:
    if isinstance(value, (list, tuple)):
        return value
    return ()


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
