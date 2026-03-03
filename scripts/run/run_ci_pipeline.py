"""Run local CI gates with a cross-platform Python entrypoint."""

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
from di_effect_tooling.repo.pythonpath import apply_pythonpath
from di_effect_tooling.workflow.steps import run_labeled_steps_serial

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
VALID_MODES = {'full', 'fast'}

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run local CI gates.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    mode: str = typer.Option(
        'full',
        '--mode',
        help='Pipeline mode: full or fast.',
    ),
    skip_pre_commit: bool = typer.Option(
        False,
        '--skip-pre-commit',
        help='Skip pre-commit stage.',
    ),
    skip_policy: bool = typer.Option(
        False,
        '--skip-policy',
        help='Skip policy stage.',
    ),
    skip_tests: bool = typer.Option(
        False,
        '--skip-tests',
        help='Skip tests stage.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run local CI stages."""
    args = SimpleNamespace(
        mode=mode,
        skip_pre_commit=skip_pre_commit,
        skip_policy=skip_policy,
        skip_tests=skip_tests,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    normalized_mode = args.mode.strip().lower()
    if normalized_mode not in VALID_MODES:
        valid = ', '.join(sorted(VALID_MODES))
        raise ValueError(f'Invalid --mode "{args.mode}". Expected one of: {valid}')

    steps = _select_steps(
        _build_steps(normalized_mode),
        skip_pre_commit=args.skip_pre_commit,
        skip_policy=args.skip_policy,
        skip_tests=args.skip_tests,
    )
    if not steps:
        emit_line('No CI stages selected.')
        return 0

    env = apply_pythonpath()
    return run_labeled_steps_serial(steps, cwd=SCRIPT_ROOT, env=env)


# ============================================================================
# Helpers
# ============================================================================


def _build_steps(mode: str) -> List[Dict[str, List[str]]]:
    """Build CI steps for a given mode."""
    pre_commit = [sys.executable, '-m', 'pre_commit', 'run']
    if mode == 'full':
        pre_commit.extend(['--all-files', '--hook-stage', 'manual', '--color', 'always'])

    policy = [sys.executable, '-m', 'scripts.run.run_policy', '--mode', mode]
    tests = [sys.executable, '-m', 'scripts.run.run_tests']
    if mode == 'fast':
        tests.append('--fast')

    return [
        {'name': 'pre_commit', 'label': 'Running pre-commit', 'command': pre_commit},
        {'name': 'policy', 'label': f'Running policy ({mode})', 'command': policy},
        {'name': 'tests', 'label': f'Running tests ({mode})', 'command': tests},
    ]


def _select_steps(
    steps: List[Dict[str, List[str]]],
    *,
    skip_pre_commit: bool,
    skip_policy: bool,
    skip_tests: bool,
) -> List[Dict[str, List[str]]]:
    """Filter CI steps according to skip options."""
    skip_flags = {
        'pre_commit': skip_pre_commit,
        'policy': skip_policy,
        'tests': skip_tests,
    }
    return [step for step in steps if not skip_flags.get(str(step.get('name')), False)]


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
