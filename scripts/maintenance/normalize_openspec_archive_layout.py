"""Normalize legacy OpenSpec archive notes into canonical archive directories."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import Optional

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo._openspec_archive_common import OPENSPEC_ARCHIVE_ROOT
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.openspec_archive_cleanup import apply_archive_cleanup
from di_effect_tooling.repo.openspec_archive_inventory import collect_archive_bucket_dirs
from di_effect_tooling.repo.openspec_archive_inventory import collect_legacy_archive_redirect_files
from di_effect_tooling.repo.openspec_archive_migration import apply_legacy_archive_normalization
from di_effect_tooling.repo.openspec_archive_migration import plan_legacy_archive_normalization
from di_effect_tooling.repo.openspec_archive_references import plan_archive_reference_sync
from di_effect_tooling.repo.openspec_archive_renames import plan_noncanonical_archive_renames
from di_effect_tooling.repo.openspec_archive_tasks import plan_legacy_archive_tasks_sync
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Normalize legacy flat OpenSpec archive notes into canonical archive directories.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    apply: bool = typer.Option(False, '--apply', help='Execute moves instead of dry-run.'),
    check: bool = typer.Option(
        False,
        '--check',
        help='Check only; return non-zero when legacy flat archive notes still need normalization.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the command."""
    args = SimpleNamespace(apply=apply, check=check)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace) -> int:
    """Plan or apply legacy archive normalization."""
    root = repo_root()
    archive_root = root / OPENSPEC_ARCHIVE_ROOT
    plans, skipped = plan_legacy_archive_normalization(archive_root)
    task_plans = plan_legacy_archive_tasks_sync(archive_root)
    reference_plans = plan_archive_reference_sync(archive_root)
    redirect_paths = collect_legacy_archive_redirect_files(archive_root)
    bucket_dirs = collect_archive_bucket_dirs(archive_root)
    rename_plans = plan_noncanonical_archive_renames(archive_root)
    if (
        not plans
        and not skipped
        and not task_plans
        and not reference_plans
        and not redirect_paths
        and not bucket_dirs
        and not rename_plans
    ):
        emit_line('OpenSpec archive layout is fully canonical.')
        return 0
    if bool(getattr(args, 'check', False)):
        emit_line('OpenSpec archive layout still requires cleanup.')
        for plan in plans:
            emit_line('- MIGRATE {0} -> {1}'.format(plan['source'], plan['proposal_path']))
        for plan in task_plans:
            action = 'SYNC_STATUS' if plan.get('mode') == 'sync-status' else 'MATERIALIZE'
            emit_line('- {0} {1}'.format(action, plan['tasks_path']))
        for plan in reference_plans:
            emit_line('- REWRITE {0}'.format(plan['path']))
        for path in redirect_paths:
            emit_line('- REMOVE {0}'.format(path.as_posix()))
        for bucket in bucket_dirs:
            emit_line('- RMDIR {0}'.format(bucket.as_posix()))
        for plan in rename_plans:
            if plan.get('mode') == 'rename':
                emit_line('- RENAME {0} -> {1}'.format(plan['source_dir'], plan['target_dir']))
                continue
            if plan.get('mode') == 'target-exists':
                emit_line(
                    '- SKIP {0} -> {1} (target_exists)'.format(
                        plan['source_dir'], plan['target_dir']
                    )
                )
                continue
            emit_line(
                '- RENAME {0} -> openspec/changes/archive/<YYYY-MM-DD-slug>/'.format(
                    plan['source_dir']
                )
            )
        for issue in skipped:
            emit_line('- {0}'.format(issue))
        return 1
    if not args.apply:
        emit_line('Planned OpenSpec archive cleanup actions (use --apply to execute):')
        for plan in plans:
            emit_line(
                '- MIGRATE {0} -> {1}'.format(
                    plan['source'],
                    plan['proposal_path'],
                )
            )
        for plan in task_plans:
            action = 'SYNC_STATUS' if plan.get('mode') == 'sync-status' else 'MATERIALIZE'
            emit_line('- {0} {1}'.format(action, plan['tasks_path']))
        for plan in reference_plans:
            emit_line('- REWRITE {0}'.format(plan['path']))
        for path in redirect_paths:
            emit_line('- REMOVE {0}'.format(path.as_posix()))
        for bucket in bucket_dirs:
            emit_line('- RMDIR {0}'.format(bucket.as_posix()))
        for plan in rename_plans:
            if plan.get('mode') == 'rename':
                emit_line('- RENAME {0} -> {1}'.format(plan['source_dir'], plan['target_dir']))
                continue
            if plan.get('mode') == 'target-exists':
                emit_line(
                    '- SKIP {0} -> {1} (target_exists)'.format(
                        plan['source_dir'], plan['target_dir']
                    )
                )
                continue
            emit_line(
                '- RENAME {0} -> openspec/changes/archive/<YYYY-MM-DD-slug>/'.format(
                    plan['source_dir']
                )
            )
        for issue in skipped:
            emit_line('- {0}'.format(issue))
        return 0
    actions = apply_legacy_archive_normalization(plans)
    actions.extend(apply_archive_cleanup(archive_root))
    emit_line('Applied OpenSpec archive cleanup actions:')
    for action in actions:
        emit_line('- {0}'.format(action))
    for issue in skipped:
        emit_line('- {0}'.format(issue))
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
