"""Run the opportunity learning/tuning bundle across skill and refactor lanes."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.workflow.steps import run_labeled_command

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
PROFILE_DEFAULT = 'unattended'
VALID_PROFILES = {'interactive', 'supervised', 'unattended'}

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Run the shared opportunity learning/tuning bundle.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    profile: str = typer.Option(
        PROFILE_DEFAULT,
        '--profile',
        help='Tuning profile: interactive, supervised, or unattended.',
    ),
    fail_fast: bool = typer.Option(
        False,
        '--fail-fast/--keep-going',
        help='Stop after the first failed tune step.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the opportunity learning/tuning bundle."""
    args = SimpleNamespace(profile=profile, fail_fast=fail_fast)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    profile_value = str(args.profile or '').strip().lower()
    if profile_value not in VALID_PROFILES:
        raise typer.BadParameter('profile must be interactive, supervised, or unattended.')
    args.profile = profile_value
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace) -> int:
    """Execute the tune bundle with consistent labeling."""
    root = repo_root()
    failures: List[Dict[str, object]] = []
    commands = _build_commands(profile=str(args.profile))
    for row in commands:
        label = str(row.get('label') or '')
        command = list(row.get('command') or [])
        exit_code = int(run_labeled_command(label, command, cwd=root))
        if exit_code != 0:
            failures.append({'label': label, 'exit_code': exit_code})
            if bool(args.fail_fast):
                break
    emit_line(
        'Opportunity learning tune: profile={0}, commands={1}, failed={2}'.format(
            args.profile,
            len(commands),
            len(failures),
        )
    )
    return 0 if not failures else 1


def _build_commands(*, profile: str) -> List[Dict[str, object]]:
    """Build the ordered tune command bundle."""
    python = sys.executable
    return [
        {
            'label': 'Tune skill opportunity weights',
            'command': [
                python,
                '-m',
                'scripts.maintenance.tune_skill_opportunity_weights',
                '--profile',
                profile,
            ],
        },
        {
            'label': 'Tune skill sync policy',
            'command': [
                python,
                '-m',
                'scripts.maintenance.tune_skill_sync_policy',
                '--profile',
                profile,
            ],
        },
        {
            'label': 'Tune refactor opportunity weights',
            'command': [
                python,
                '-m',
                'scripts.maintenance.tune_refactor_opportunity_weights',
                '--profile',
                profile,
            ],
        },
        {
            'label': 'Tune refactor sync policy',
            'command': [
                python,
                '-m',
                'scripts.maintenance.tune_refactor_sync_policy',
                '--profile',
                profile,
            ],
        },
    ]


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
