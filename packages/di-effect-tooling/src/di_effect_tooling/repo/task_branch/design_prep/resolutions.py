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
    terminal_entries = tuple(_mappings(terminal.get('entries')))
    entries = tuple(
        _project_resolution_entry(
            entry,
            duplicate_selectors=duplicate_paths,
            terminal_entries=terminal_entries,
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
        if (
            not path
            or str(entry.get('selector_kind') or '') != 'path'
            or _selector_key(entry) in duplicate_paths
            or _sequence(entry.get('errors'))
        ):
            continue
        overrides[path] = entry
    return overrides


def load_design_prep_resolution_rules(
    primary_root: Path,
    *,
    policy_path: Optional[Path] = None,
) -> Tuple[Mapping[str, object], ...]:
    """Load valid resolution entries for exact-path and path-prefix matching."""
    root = Path(primary_root).resolve()
    entries = _resolution_entries(root, policy_path=policy_path)
    duplicate_selectors = _duplicate_paths(entries)
    return tuple(
        entry
        for entry in entries
        if not _sequence(entry.get('errors')) and _selector_key(entry) not in duplicate_selectors
    )


def resolution_for_path(
    path: str,
    rules: Sequence[Mapping[str, object]],
) -> Mapping[str, object]:
    """Return the most specific tracked resolution that applies to a terminal path."""
    return resolution_for_entry({'path': path}, rules)


def resolution_for_entry(
    entry: Mapping[str, object],
    rules: Sequence[Mapping[str, object]],
) -> Mapping[str, object]:
    """Return the most specific tracked resolution that applies to one terminal entry."""
    path = str(entry.get('path') or '')
    matches = [
        (_resolution_specificity(path, rule), _resolution_filter_specificity(rule), rule)
        for rule in rules
        if _resolution_matches_entry(entry, rule)
    ]
    if not matches:
        return {}
    return sorted(matches, key=lambda item: (item[0], item[1]), reverse=True)[0][2]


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
    path_prefix = _normalize_path_prefix(data.get('path_prefix'))
    decision = str(data.get('decision') or '').strip()
    reason = str(data.get('reason') or '').strip()
    evidence = tuple(_strings(_sequence(data.get('evidence'))))
    resolved_by = str(data.get('resolved_by') or '').strip()
    date = str(data.get('date') or '').strip()
    match_classification = str(data.get('match_classification') or '').strip()
    match_top_level = _normalize_match_token(data.get('match_top_level'))
    match_requires_openspec = _optional_bool_token(data.get('match_requires_openspec'))
    selector_kind, selector = _selector(path=path, path_prefix=path_prefix)
    errors = _entry_errors(
        path=path,
        path_prefix=path_prefix,
        decision=decision,
        reason=reason,
        evidence=evidence,
        resolved_by=resolved_by,
        date=date,
        match_requires_openspec=match_requires_openspec,
        raw_match_requires_openspec=data.get('match_requires_openspec'),
    )
    return {
        'path': path,
        'path_prefix': path_prefix,
        'selector_kind': selector_kind,
        'selector': selector,
        'match_classification': match_classification,
        'match_top_level': match_top_level,
        'match_requires_openspec': match_requires_openspec,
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
    duplicate_selectors: Sequence[str],
    terminal_entries: Sequence[Mapping[str, object]],
) -> Mapping[str, object]:
    selector_key = _selector_key(entry)
    errors = list(_strings(_sequence(entry.get('errors'))))
    if selector_key in duplicate_selectors:
        errors.append(f'duplicate resolution selector: {selector_key}')
    has_errors = bool(errors)
    matched_paths = tuple(
        str(terminal.get('path') or '')
        for terminal in terminal_entries
        if _resolution_matches_entry(terminal, entry)
    )
    applied = bool(matched_paths) and not has_errors
    stale = bool(selector_key) and not has_errors and not matched_paths
    result = dict(entry)
    result['errors'] = tuple(errors)
    result['applied_to_terminal'] = applied
    result['stale_resolution'] = stale
    result['applied_match_count'] = len(matched_paths)
    result['applied_path_preview'] = matched_paths[:12]
    return result


def _entry_errors(
    *,
    path: str,
    path_prefix: str,
    decision: str,
    reason: str,
    evidence: Sequence[str],
    resolved_by: str,
    date: str,
    match_requires_openspec: Optional[bool],
    raw_match_requires_openspec: object,
) -> Tuple[str, ...]:
    errors: List[str] = []
    selector_count = sum(1 for value in (path, path_prefix) if value)
    if selector_count != 1:
        errors.append('resolution selector must contain exactly one of path or path_prefix')
    if decision not in _DECISION_TO_DISPOSITION:
        errors.append('unsupported resolution decision: {}'.format(decision or '<empty>'))
    if not reason:
        errors.append(
            'resolution reason is required for {}'.format(path or path_prefix or '<unknown>')
        )
    if not evidence:
        errors.append(
            'resolution evidence is required for {}'.format(path or path_prefix or '<unknown>')
        )
    if not resolved_by:
        errors.append(
            'resolution resolved_by is required for {}'.format(path or path_prefix or '<unknown>')
        )
    if not date:
        errors.append(
            'resolution date is required for {}'.format(path or path_prefix or '<unknown>')
        )
    if raw_match_requires_openspec not in (None, '') and match_requires_openspec is None:
        errors.append('match_requires_openspec must be a boolean when provided')
    return tuple(errors)


def _duplicate_paths(entries: Sequence[Mapping[str, object]]) -> Tuple[str, ...]:
    counts: Dict[str, int] = {}
    for entry in entries:
        selector_key = _selector_key(entry)
        if not selector_key:
            continue
        counts[selector_key] = counts.get(selector_key, 0) + 1
    return tuple(sorted(selector for selector, count in counts.items() if count > 1))


def _selector(*, path: str, path_prefix: str) -> Tuple[str, str]:
    if path:
        return 'path', path
    if path_prefix:
        return 'path_prefix', path_prefix
    return '', ''


def _selector_key(entry: Mapping[str, object]) -> str:
    selector_kind = str(entry.get('selector_kind') or '')
    selector = str(entry.get('selector') or '')
    if not selector_kind or not selector:
        return ''
    filters = (
        str(entry.get('match_classification') or ''),
        str(entry.get('match_top_level') or ''),
        str(entry.get('match_requires_openspec'))
        if entry.get('match_requires_openspec') is not None
        else '',
    )
    filter_key = '|'.join(filters)
    return f'{selector_kind}:{selector}:{filter_key}'


def _resolution_matches_path(path: str, entry: Mapping[str, object]) -> bool:
    selector_kind = str(entry.get('selector_kind') or '')
    selector = str(entry.get('selector') or '')
    if selector_kind == 'path':
        return path == selector
    if selector_kind == 'path_prefix':
        return path.startswith(selector)
    return False


def _resolution_matches_entry(
    terminal_entry: Mapping[str, object],
    resolution_entry: Mapping[str, object],
) -> bool:
    path = str(terminal_entry.get('path') or '')
    if not _resolution_matches_path(path, resolution_entry):
        return False
    match_classification = str(resolution_entry.get('match_classification') or '')
    if (
        match_classification
        and str(terminal_entry.get('classification') or '') != match_classification
    ):
        return False
    match_top_level = str(resolution_entry.get('match_top_level') or '')
    if match_top_level and str(terminal_entry.get('top_level') or '') != match_top_level:
        return False
    return not (
        resolution_entry.get('match_requires_openspec') is not None
        and bool(terminal_entry.get('requires_openspec'))
        is not bool(resolution_entry.get('match_requires_openspec'))
    )


def _resolution_specificity(path: str, entry: Mapping[str, object]) -> Tuple[int, int, str]:
    selector_kind = str(entry.get('selector_kind') or '')
    selector = str(entry.get('selector') or '')
    if selector_kind == 'path' and path == selector:
        return (2, len(selector), selector)
    if selector_kind == 'path_prefix' and path.startswith(selector):
        return (1, len(selector), selector)
    return (0, 0, '')


def _resolution_filter_specificity(entry: Mapping[str, object]) -> Tuple[int, str, str]:
    filter_count = sum(
        1
        for value in (
            entry.get('match_classification'),
            entry.get('match_top_level'),
            entry.get('match_requires_openspec'),
        )
        if value not in (None, '')
    )
    return (
        filter_count,
        str(entry.get('match_classification') or ''),
        str(entry.get('match_top_level') or ''),
    )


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


def _normalize_match_token(value: object) -> str:
    return str(value or '').strip().replace('\\', '/')


def _optional_bool_token(value: object) -> Optional[bool]:
    if value in (None, ''):
        return None
    if isinstance(value, bool):
        return value
    text = str(value).strip().lower()
    if text in ('true', '1', 'yes'):
        return True
    if text in ('false', '0', 'no'):
        return False
    return None


def _normalize_path_prefix(value: object) -> str:
    text = _normalize_path(value)
    if not text:
        return ''
    return text if text.endswith('/') else text + '/'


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
