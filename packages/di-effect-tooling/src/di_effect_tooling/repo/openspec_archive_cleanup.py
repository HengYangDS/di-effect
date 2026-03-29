"""Cleanup orchestrator for canonical OpenSpec archive folders.

Responsibility: materialize archive tasks, rewrite archive references, and prune residue.
Usage: imported by archive maintenance entrypoints after migration planning is complete.
Boundary: archive filesystem mutations only; no process or network access.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List

from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.repo.openspec_archive_inventory import collect_archive_bucket_dirs
from di_effect_tooling.repo.openspec_archive_inventory import collect_legacy_archive_redirect_files
from di_effect_tooling.repo.openspec_archive_references import plan_archive_reference_sync
from di_effect_tooling.repo.openspec_archive_renames import apply_noncanonical_archive_renames
from di_effect_tooling.repo.openspec_archive_renames import plan_noncanonical_archive_renames
from di_effect_tooling.repo.openspec_archive_tasks import plan_legacy_archive_tasks_sync
from di_effect_tooling.repo.openspec_archive_tasks import render_legacy_archive_tasks
from di_effect_tooling.repo.openspec_archive_tasks import sync_archive_tasks_status

# ============================================================================
# Exports
# ============================================================================

__all__ = ['apply_archive_cleanup']

# ============================================================================
# Public API
# ============================================================================


def apply_archive_cleanup(archive_root: Path) -> List[str]:
    """Materialize archive tasks and remove legacy bucket residue.

    Args:
        archive_root (Path): Archive root directory to clean.

    Returns:
        List[str]: Action log entries for materialized tasks and removed residue.
    """
    actions: List[str] = []
    for plan in plan_legacy_archive_tasks_sync(archive_root):
        tasks_path = Path(plan['tasks_path'])
        if plan.get('mode') == 'sync-status' and tasks_path.is_file():
            tasks_text = read_text(tasks_path, encoding='utf-8-sig', errors='replace')
            write_text(
                tasks_path,
                sync_archive_tasks_status(tasks_text),
                encoding='utf-8',
                newline='\n',
            )
            actions.append(f'SYNC_STATUS {tasks_path}')
        else:
            write_text(
                tasks_path,
                render_legacy_archive_tasks(title=str(plan['title'])),
                encoding='utf-8',
                newline='\n',
            )
            actions.append(f'MATERIALIZE {tasks_path}')
    actions.extend(
        apply_noncanonical_archive_renames(plan_noncanonical_archive_renames(archive_root))
    )
    for plan in plan_archive_reference_sync(archive_root):
        path = Path(plan['path'])
        write_text(path, str(plan['content']), encoding='utf-8', newline='\n')
        actions.append(f'REWRITE {path}')
    for redirect_path in collect_legacy_archive_redirect_files(archive_root):
        if redirect_path.is_file():
            redirect_path.unlink()
            actions.append(f'REMOVE {redirect_path}')
    for bucket in collect_archive_bucket_dirs(archive_root):
        try:
            next(bucket.iterdir())
        except StopIteration:
            bucket.rmdir()
            actions.append(f'RMDIR {bucket}')
    return actions
