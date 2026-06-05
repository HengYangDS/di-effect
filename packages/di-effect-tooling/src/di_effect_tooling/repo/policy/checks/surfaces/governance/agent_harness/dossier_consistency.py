"""Agent harness dossier consistency checks.

Responsibility: detect stale human-dossier claims that contradict closed residue rows.
Usage: called by the agent harness surface-map doctor.
Boundary: read-only dossier inspection only; no map parsing or repository mutation.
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

_STALE_CLOSED_RESIDUE_DOSSIER_PHRASES = {
    'external-vocabulary-drift-guard': (
        'Requires a future scoped policy once the vocabulary list stabilizes.',
        'Add a scoped prose or policy check for external harness vocabulary',
    ),
    'generated-harness-status-report': (
        'Generated harness status remains future work.',
        'Future generated projection can render a single human/JSON harness status report',
        'Requires a future read-only projection over current canonical maps.',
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
    """Return stale analysis-dossier issues for closed residue rows."""
    dossier_path = _analysis_dossier_path(root, payload)
    if dossier_path is None:
        return ()
    try:
        lines = tuple(read_lines(dossier_path, encoding='utf-8'))
    except OSError as exc:
        return (
            f'{map_rel_path.as_posix()}: authority.analysis_dossier unreadable path '
            f'{dossier_path.relative_to(root).as_posix()}: {exc}',
        )
    dossier_rel = dossier_path.relative_to(root).as_posix()
    issues: list[str] = []
    for residue in _mapping_list(payload.get('residue_status')):
        residue_id = _string(residue.get('id'))
        if _string(residue.get('status')) != 'closed':
            continue
        stale_phrases = _STALE_CLOSED_RESIDUE_DOSSIER_PHRASES.get(residue_id, ())
        if stale_phrases:
            _collect_one_residue_drift_issue(
                issues,
                lines=lines,
                residue_id=residue_id,
                stale_phrases=stale_phrases,
                map_rel_path=map_rel_path,
                dossier_rel=dossier_rel,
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
    stale_phrases: tuple[str, ...],
    map_rel_path: Path,
    dossier_rel: str,
) -> None:
    for line_no, line in enumerate(lines, 1):
        for phrase in stale_phrases:
            if phrase not in line:
                continue
            issues.append(
                f'{map_rel_path.as_posix()}: residue_status[{residue_id}] is closed '
                f'but {dossier_rel}:{line_no} preserves stale dossier phrase {phrase!r}'
            )


def _analysis_dossier_path(root: Path, payload: Mapping[str, object]) -> Path | None:
    raw_path = _string(_mapping(payload.get('authority')).get('analysis_dossier'))
    if not raw_path:
        return None
    return root / raw_path


def _mapping(value: object) -> Mapping[str, object]:
    if isinstance(value, Mapping):
        return cast(Mapping[str, object], value)
    return {}


def _mapping_list(value: object) -> tuple[Mapping[str, object], ...]:
    if not isinstance(value, list):
        return ()
    return tuple(cast(Mapping[str, object], item) for item in value if isinstance(item, Mapping))


def _string(value: object) -> str:
    return str(value or '').strip() if isinstance(value, str) else ''
