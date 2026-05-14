"""Decision-record local text transaction helpers.

Responsibility: apply planned text updates atomically enough for local decision-record authoring.
Usage: imported by decision create/update runtimes.
Boundary: file replacement, rollback, and dry-run diff reporting only.
"""

# ============================================================================
# Imports
# ============================================================================

import difflib
import tempfile
from pathlib import Path
from typing import Any
from typing import List
from typing import NamedTuple
from typing import Sequence
from typing import Tuple

from di_effect_tooling.cli.reporting.checks.report import emit_structured_check_report
from di_effect_tooling.cli.reporting.presentation import section_payload

# ============================================================================
# Public API
# ============================================================================


class TextUpdate(NamedTuple):
    """Planned text replacement for one repository-local file."""

    path: Path
    before: str
    after: str


class TextDelete(NamedTuple):
    """Planned repository-local text-file deletion."""

    path: Path
    before: str


def emit_dry_run_report(
    title: str,
    *,
    record_id: str,
    root: Path,
    updates: List[TextUpdate],
    from_version: str,
    version: str,
    preflight_bullets: Sequence[str] = (),
) -> None:
    """Emit a structured dry-run report for planned text updates."""
    emit_text_plan_report(
        title,
        root=root,
        updates=updates,
        rows=[
            ('Record', record_id),
            ('From Version', from_version),
            ('To Version', version),
        ],
        preflight_bullets=preflight_bullets,
        report_type='decision_update_dry_run',
    )


def emit_text_plan_report(
    title: str,
    *,
    root: Path,
    updates: Sequence[TextUpdate],
    deletes: Sequence[TextDelete] = (),
    rows: Sequence[Tuple[str, Any]] = (),
    preflight_bullets: Sequence[str] = (),
    report_type: str,
) -> None:
    """Emit a structured report for a planned local text transaction."""
    diff_lines: List[str] = []
    for update in updates:
        diff_lines.extend(_unified_diff(root, update))
    for delete in deletes:
        diff_lines.extend(_delete_unified_diff(root, delete))
    sections = [
        section_payload(
            'Summary',
            rows=[
                *rows,
                ('Files', len(updates) + len(deletes)),
            ],
        ),
    ]
    if preflight_bullets:
        sections.append(section_payload('Preflight', bullets=list(preflight_bullets)))
    sections.append(
        section_payload('Unified Diff', body=diff_lines or ['No file changes planned.'])
    )
    emit_structured_check_report(
        title,
        sections,
        level='info',
        report_type=report_type,
    )


def apply_text_updates(updates: List[TextUpdate], deletes: Sequence[TextDelete] = ()) -> None:
    """Apply planned text updates with rollback for files already replaced in this process."""
    temp_paths: List[Path] = []
    applied: List[_AppliedTextUpdate] = []
    try:
        prepared = [
            (_prepare_temp_file(update), update, update.path.exists()) for update in updates
        ]
        temp_paths.extend(temp_path for temp_path, _update, _existed in prepared)
        for temp_path, update, existed in prepared:
            Path(str(temp_path)).replace(str(update.path))
            applied.append(
                _AppliedTextUpdate(path=update.path, before=update.before, existed=existed)
            )
            temp_paths.remove(temp_path)
        for delete in deletes:
            existed = delete.path.exists()
            before = delete.before if existed else ''
            if existed:
                delete.path.unlink()
            applied.append(_AppliedTextUpdate(path=delete.path, before=before, existed=existed))
    except Exception:
        _rollback_text_updates(applied)
        raise
    finally:
        for temp_path in temp_paths:
            if temp_path.exists():
                temp_path.unlink()


# ============================================================================
# Private Helpers
# ============================================================================


class _AppliedTextUpdate(NamedTuple):
    path: Path
    before: str
    existed: bool


def _unified_diff(root: Path, update: TextUpdate) -> List[str]:
    rel = _format_path(root, update.path)
    return list(
        difflib.unified_diff(
            update.before.splitlines(),
            update.after.splitlines(),
            fromfile=f'a/{rel}',
            tofile=f'b/{rel}',
            lineterm='',
        )
    )


def _delete_unified_diff(root: Path, delete: TextDelete) -> List[str]:
    rel = _format_path(root, delete.path)
    return list(
        difflib.unified_diff(
            delete.before.splitlines(),
            [],
            fromfile=f'a/{rel}',
            tofile='/dev/null',
            lineterm='',
        )
    )


def _prepare_temp_file(update: TextUpdate) -> Path:
    update.path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        'w',
        encoding='utf-8',
        newline='\n',
        dir=str(update.path.parent),
        delete=False,
    ) as handle:
        handle.write(update.after)
        return Path(handle.name)


def _rollback_text_updates(updates: List[_AppliedTextUpdate]) -> None:
    for update in reversed(updates):
        if update.existed:
            rollback = TextUpdate(path=update.path, before='', after=update.before)
            temp_path = _prepare_temp_file(rollback)
            try:
                Path(str(temp_path)).replace(str(update.path))
            finally:
                if temp_path.exists():
                    temp_path.unlink()
        elif update.path.exists():
            update.path.unlink()


def _format_path(root: Path, path: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()
