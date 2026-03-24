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
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.openspec_archive_layout import OPENSPEC_ARCHIVE_ROOT
from di_effect_tooling.repo.openspec_archive_layout import apply_legacy_archive_normalization
from di_effect_tooling.repo.openspec_archive_layout import plan_legacy_archive_normalization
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
    if not plans and not skipped:
        emit_line('No legacy flat OpenSpec archive notes found.')
        return 0
    if bool(getattr(args, 'check', False)):
        emit_line('Legacy flat OpenSpec archive notes still require normalization.')
        for plan in plans:
            emit_line('- MIGRATE {0} -> {1}'.format(plan['source'], plan['proposal_path']))
        for issue in skipped:
            emit_line('- {0}'.format(issue))
        return 1
    if not args.apply:
        emit_line('Planned OpenSpec archive normalization actions (use --apply to execute):')
        for plan in plans:
            emit_line(
                '- MIGRATE {0} -> {1}'.format(
                    plan['source'],
                    plan['proposal_path'],
                )
            )
        for issue in skipped:
            emit_line('- {0}'.format(issue))
        return 0
    actions = apply_legacy_archive_normalization(plans)
    emit_line('Applied OpenSpec archive normalization actions:')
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
