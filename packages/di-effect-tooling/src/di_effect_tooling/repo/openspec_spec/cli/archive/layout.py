"""OpenSpec archive-layout normalization check.

Responsibility: validate canonical OpenSpec archive directories and archived task state.
Usage: invoke through ``di-effect repo openspec archive-layout``.
Boundary: archive-layout inspection only; artifact path validation remains in OpenSpec check modules.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path

from di_effect_tooling.cli.reporting.checks.report import emit_check_failure_report
from di_effect_tooling.cli.reporting.checks.report import emit_check_success
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime.command import run_local_prepared_command
from di_effect_tooling.cli.runtime.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime.contracts.options import false_option
from di_effect_tooling.cli.runtime.contracts.surface import check_option
from di_effect_tooling.cli.runtime.entrypoint import typer
from di_effect_tooling.cli.runtime.entrypoint import typer_app_main
from di_effect_tooling.repo.openspec_change.model.tasks_status import read_openspec_tasks_status
from di_effect_tooling.repo.openspec_spec.archive_identity import canonical_archive_dir_name
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

ARCHIVE_ROOT = Path('openspec/changes/archive')
_CANONICAL_ARCHIVE_DIR_RE = re.compile(r'^\d{4}-\d{2}-\d{2}-[A-Za-z0-9][A-Za-z0-9._-]*$')
_LEGACY_BUCKET_RE = re.compile(r'^\d{4}-\d{2}$')

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Validate OpenSpec archive layout.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    *,
    check: bool = check_option(help_text='Return non-zero when cleanup is needed.'),
    apply: bool = false_option(
        '--apply',
        help='Normalize archive directory names and remove empty legacy bucket directories.',
    ),
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Validate or apply safe archive-layout cleanup."""
    return run_local_prepared_command(locals(), runner=_run)


# ============================================================================
# Public API
# ============================================================================


def collect_archive_layout_issues(root: Path | None = None) -> list[str]:
    """Collect OpenSpec archive-layout issues."""
    base = repo_root() if root is None else Path(root).resolve()
    archive_root = base / ARCHIVE_ROOT
    if not archive_root.exists():
        return []
    if not archive_root.is_dir():
        return [f'archive root is not a directory: {ARCHIVE_ROOT.as_posix()}']
    issues: list[str] = []
    for child in sorted(archive_root.iterdir(), key=lambda item: item.name):
        if not child.is_dir():
            if child.name != 'README.md':
                issues.append(f'archive root contains non-directory entry: {_rel(base, child)}')
            continue
        if _LEGACY_BUCKET_RE.match(child.name):
            issues.append(f'legacy monthly archive bucket remains: {_rel(base, child)}')
            issues.extend(
                f'legacy bucket file remains: {_rel(base, nested)}'
                for nested in sorted(child.rglob('*'))
                if nested.is_file()
            )
            continue
        if not _CANONICAL_ARCHIVE_DIR_RE.match(child.name):
            issues.append(f'archive change directory is not canonical: {_rel(base, child)}')
            continue
        canonical_name = canonical_archive_dir_name(child.name)
        if canonical_name != child.name:
            issues.append(
                'archive change directory repeats compact date segment: '
                f'{_rel(base, child)} -> {(ARCHIVE_ROOT / canonical_name).as_posix()}'
            )
            continue
        issues.extend(
            f'archive change missing {required}: {_rel(base, child)}'
            for required in ('proposal.md', 'tasks.md', '.openspec.yaml')
            if not (child / required).is_file()
        )
        tasks_path = child / 'tasks.md'
        if tasks_path.is_file():
            issues.extend(_archive_tasks_issues(base, tasks_path))
    return issues


def normalize_archive_directory_names(root: Path | None = None) -> list[str]:
    """Rename archive directories whose names have canonical normalized forms."""
    base = repo_root() if root is None else Path(root).resolve()
    archive_root = base / ARCHIVE_ROOT
    if not archive_root.is_dir():
        return []
    renamed: list[str] = []
    for child in sorted(archive_root.iterdir(), key=lambda item: item.name):
        if not child.is_dir() or not _CANONICAL_ARCHIVE_DIR_RE.match(child.name):
            continue
        canonical_name = canonical_archive_dir_name(child.name)
        if canonical_name == child.name:
            continue
        target = child.with_name(canonical_name)
        if target.exists():
            continue
        child.rename(target)
        renamed.append(f'{_rel(base, child)} -> {_rel(base, target)}')
    return renamed


# ============================================================================
# Private Helpers
# ============================================================================


def _run(args: object) -> int:
    root = repo_root()
    if bool(getattr(args, 'apply', False)):
        renamed = normalize_archive_directory_names(root)
        if renamed:
            emit_line('Renamed OpenSpec archive directories: {}'.format(', '.join(renamed)))
        removed = _remove_empty_legacy_buckets(root)
        if removed:
            emit_line('Removed empty OpenSpec archive buckets: {}'.format(', '.join(removed)))
    issues = collect_archive_layout_issues(root)
    if issues:
        if bool(getattr(args, 'check', False)):
            emit_check_failure_report(
                'OpenSpec archive layout',
                issues=issues,
                hint='Normalize legacy buckets into openspec/changes/archive/<YYYY-MM-DD-slug>/',
            )
            return 1
        emit_line('OpenSpec archive layout still requires cleanup.')
        for issue in issues:
            emit_line(f'- {issue}')
        return 0
    emit_check_success('OpenSpec archive layout')
    return 0


def _remove_empty_legacy_buckets(root: Path) -> list[str]:
    archive_root = root / ARCHIVE_ROOT
    if not archive_root.is_dir():
        return []
    removed: list[str] = []
    for child in sorted(archive_root.iterdir(), key=lambda item: item.name):
        if not child.is_dir() or not _LEGACY_BUCKET_RE.match(child.name):
            continue
        try:
            child.rmdir()
        except OSError:
            continue
        removed.append(_rel(root, child))
    return removed


def _archive_tasks_issues(root: Path, tasks_path: Path) -> list[str]:
    status = read_openspec_tasks_status(tasks_path)
    rel = _rel(root, tasks_path)
    issues: list[str] = []
    if not status.has_status_section:
        issues.append(f'archive tasks missing Status section: {rel}')
    if status.state_normalized != 'archived':
        issues.append(f'archive tasks must declare State: archived: {rel}')
    if not status.has_checklist:
        issues.append(f'archive tasks contain no checklist items: {rel}')
    if not status.has_progress:
        issues.append(f'archive tasks missing Progress status line: {rel}')
    elif not status.progress_matches_checklist:
        issues.append(
            'archive tasks progress does not match checklist '
            f'{status.progress_done}/{status.progress_total} vs '
            f'{status.checked_count}/{status.total_count}: {rel}'
        )
    if status.has_checklist and not status.checklist_is_complete:
        issues.append(f'archive tasks checklist is incomplete: {rel}')
    return issues


def _rel(root: Path, path: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
