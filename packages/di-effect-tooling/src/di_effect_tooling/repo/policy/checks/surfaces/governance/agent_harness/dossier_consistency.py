"""Agent harness research consistency checks.

Responsibility: detect stale human research claims that contradict settled residue rows.
Usage: called by the agent harness surface-map doctor.
Boundary: read-only research-surface inspection only; no map parsing or repository mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from pathlib import Path
from typing import cast

from di_effect_stdlib.io.text import read_lines

# ============================================================================
# Types and Constants
# ============================================================================

_SETTLED_RESIDUE_STATUSES = frozenset({'accepted', 'closed'})
_ANALYSIS_DOSSIER_SENTINEL = '<analysis-dossier>'
_ROOT_RESEARCH_LEDGER_PATH = Path('docs') / 'studies' / 'README.md'
_STALE_SETTLED_RESIDUE_RESEARCH_PHRASES = {
    'wide-harness-coverage-principle': (
        (
            _ROOT_RESEARCH_LEDGER_PATH.as_posix(),
            'promote coverage requirement through OpenSpec',
        ),
    ),
    'agent-harness-doctor': (
        (
            _ROOT_RESEARCH_LEDGER_PATH.as_posix(),
            'consider a future harness doctor',
        ),
    ),
    'external-vocabulary-drift-guard': (
        (
            _ANALYSIS_DOSSIER_SENTINEL,
            'Requires a future scoped policy once the vocabulary list stabilizes.',
        ),
        (
            _ANALYSIS_DOSSIER_SENTINEL,
            'Add a scoped prose or policy check for external harness vocabulary',
        ),
    ),
    'generated-harness-status-report': (
        (
            _ANALYSIS_DOSSIER_SENTINEL,
            'Generated harness status remains future work.',
        ),
        (
            _ANALYSIS_DOSSIER_SENTINEL,
            'Future generated projection can render a single human/JSON harness status report',
        ),
        (
            _ANALYSIS_DOSSIER_SENTINEL,
            'Requires a future read-only projection over current canonical maps.',
        ),
    ),
}

# ============================================================================
# Public API
# ============================================================================


def collect_dossier_residue_drift_issues(
    root: Path,
    payload: Mapping[str, object],
    *,
    map_rel_path: Path,
) -> tuple[str, ...]:
    """Return stale research-surface issues for settled residue rows."""
    dossier_path = _analysis_dossier_path(root, payload)
    line_cache: dict[str, tuple[str, ...]] = {}
    issues: list[str] = []
    for residue in _mapping_list(payload.get('residue_status')):
        residue_id = _string(residue.get('id'))
        status = _string(residue.get('status'))
        if status not in _SETTLED_RESIDUE_STATUSES:
            continue
        stale_targets = _STALE_SETTLED_RESIDUE_RESEARCH_PHRASES.get(residue_id, ())
        for raw_rel_path, stale_phrase in stale_targets:
            target = _stale_target_path(
                root,
                raw_rel_path=raw_rel_path,
                dossier_path=dossier_path,
            )
            if target is None:
                continue
            target_rel = target.relative_to(root).as_posix()
            lines = _cached_lines(
                root,
                target_rel=target_rel,
                line_cache=line_cache,
                issues=issues,
                map_rel_path=map_rel_path,
            )
            _collect_one_residue_drift_issue(
                issues,
                lines=lines,
                residue_id=residue_id,
                status=status,
                stale_phrase=stale_phrase,
                map_rel_path=map_rel_path,
                target_rel=target_rel,
            )
    return tuple(issues)


# ============================================================================
# Private Helpers
# ============================================================================


def _collect_one_residue_drift_issue(
    issues: list[str],
    *,
    lines: tuple[str, ...],
    residue_id: str,
    status: str,
    stale_phrase: str,
    map_rel_path: Path,
    target_rel: str,
) -> None:
    for line_no, line in enumerate(lines, 1):
        if stale_phrase not in line:
            continue
        issues.append(
            f'{map_rel_path.as_posix()}: residue_status[{residue_id}] is {status} '
            f'but {target_rel}:{line_no} preserves stale research phrase {stale_phrase!r}'
        )


def _cached_lines(
    root: Path,
    *,
    target_rel: str,
    line_cache: dict[str, tuple[str, ...]],
    issues: list[str],
    map_rel_path: Path,
) -> tuple[str, ...]:
    if target_rel in line_cache:
        return line_cache[target_rel]
    target_path = root / target_rel
    try:
        lines = tuple(read_lines(target_path, encoding='utf-8'))
    except OSError as exc:
        issues.append(f'{map_rel_path.as_posix()}: research surface unreadable {target_rel}: {exc}')
        lines = ()
    line_cache[target_rel] = lines
    return lines


def _stale_target_path(
    root: Path,
    *,
    raw_rel_path: str,
    dossier_path: Path | None,
) -> Path | None:
    if raw_rel_path == _ANALYSIS_DOSSIER_SENTINEL:
        return dossier_path
    return root / raw_rel_path


def _analysis_dossier_path(root: Path, payload: Mapping[str, object]) -> Path | None:
    raw_path = _string(_mapping(payload.get('authority')).get('analysis_dossier'))
    if not raw_path:
        return None
    return root / raw_path


def _mapping(value: object) -> Mapping[str, object]:
    if isinstance(value, Mapping):
        return cast('Mapping[str, object]', value)
    return {}


def _mapping_list(value: object) -> tuple[Mapping[str, object], ...]:
    if not isinstance(value, list):
        return ()
    return tuple(cast('Mapping[str, object]', item) for item in value if isinstance(item, Mapping))


def _string(value: object) -> str:
    return str(value or '').strip() if isinstance(value, str) else ''
