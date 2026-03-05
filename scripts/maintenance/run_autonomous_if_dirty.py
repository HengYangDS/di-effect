"""Poll git status and run autonomous evolve commit flow only when changes exist."""

# ============================================================================
# Imports
# ============================================================================

import sys
import time
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
VALID_PROFILES = {'daily', 'weekly', 'full'}
PRE_PUSH_GUARD_RELATIVE = Path('var/tools/autonomous/locks/pre-push.lock')
GIT_OPS_GUARD_RELATIVE = Path('var/tools/autonomous/locks/git-ops.lock')
MANUAL_WINDOW_LOCK_RELATIVE = Path('var/tools/autonomous/locks/manual-window.lock')

_DEFAULTS = SimpleNamespace(
    interval=60,
    max_cycles=0,
    max_triggers=0,
    once=False,
    profile='daily',
    commit_message='chore(autonomous): maintenance sync',
    commit_retries=2,
    commit_no_verify_fallback=True,
    continue_on_failure=False,
    evidence_tag_prefix='auto_poll',
    dry_run=False,
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Poll git status and run autonomous evolve when changes are detected.',
    add_completion=False,
)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    interval: int = typer.Option(
        _DEFAULTS.interval,
        '--interval',
        min=1,
        help='Polling interval in seconds.',
    ),
    max_cycles: int = typer.Option(
        _DEFAULTS.max_cycles,
        '--max-cycles',
        min=0,
        help='Stop after N poll cycles (0 means no limit).',
    ),
    max_triggers: int = typer.Option(
        _DEFAULTS.max_triggers,
        '--max-triggers',
        min=0,
        help='Stop after N autonomous runs (0 means no limit).',
    ),
    once: bool = typer.Option(
        _DEFAULTS.once,
        '--once',
        help='Run a single poll cycle and exit.',
    ),
    profile: str = typer.Option(
        _DEFAULTS.profile,
        '--profile',
        help='Autonomous evolve profile: daily, weekly, or full.',
    ),
    commit_message: str = typer.Option(
        _DEFAULTS.commit_message,
        '--commit-message',
        help='Commit message forwarded to autonomous evolve.',
    ),
    commit_retries: int = typer.Option(
        _DEFAULTS.commit_retries,
        '--commit-retries',
        min=0,
        help='Commit retry count forwarded to autonomous evolve.',
    ),
    commit_no_verify_fallback: bool = typer.Option(
        _DEFAULTS.commit_no_verify_fallback,
        '--commit-no-verify-fallback/--no-commit-no-verify-fallback',
        help='Forward no-verify fallback behavior to autonomous evolve.',
    ),
    continue_on_failure: bool = typer.Option(
        _DEFAULTS.continue_on_failure,
        '--continue-on-failure/--stop-on-failure',
        help='Forward continue-on-failure behavior to autonomous evolve.',
    ),
    evidence_tag_prefix: str = typer.Option(
        _DEFAULTS.evidence_tag_prefix,
        '--evidence-tag-prefix',
        help='Evidence tag prefix for triggered autonomous runs.',
    ),
    dry_run: bool = typer.Option(
        _DEFAULTS.dry_run,
        '--dry-run',
        help='Print trigger commands without running autonomous evolve.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run poll loop."""
    args = SimpleNamespace(
        interval=interval,
        max_cycles=max_cycles,
        max_triggers=max_triggers,
        once=once,
        profile=profile,
        commit_message=commit_message,
        commit_retries=commit_retries,
        commit_no_verify_fallback=commit_no_verify_fallback,
        continue_on_failure=continue_on_failure,
        evidence_tag_prefix=evidence_tag_prefix,
        dry_run=dry_run,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    _validate_args(args)
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _validate_args(args: SimpleNamespace) -> None:
    """Validate argument combinations."""
    profile = str(args.profile).strip().lower()
    if profile not in VALID_PROFILES:
        raise typer.BadParameter('profile must be daily, weekly, or full.')
    if int(args.max_cycles) < 0:
        raise typer.BadParameter('max-cycles must be >= 0.')
    if int(args.max_triggers) < 0:
        raise typer.BadParameter('max-triggers must be >= 0.')
    if int(args.interval) < 1:
        raise typer.BadParameter('interval must be >= 1.')


def _utc_stamp() -> str:
    """Return compact UTC stamp."""
    return datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')


def _git_status_lines(root: Path) -> List[str]:
    """Return git status --porcelain lines."""
    result = run_command(['git', 'status', '--porcelain'], cwd=root, capture_output=True)
    if result.returncode != 0:
        message = (result.stderr or result.stdout or '').strip()
        emit_line(f'git status failed; skipping this cycle. {message}')
        return []
    return [line for line in (result.stdout or '').splitlines() if line.strip()]


def _pre_push_guard_active(root: Path) -> bool:
    """Return True when pre-push guard is active."""
    return (root / PRE_PUSH_GUARD_RELATIVE).exists()


def _git_ops_guard_active(root: Path) -> bool:
    """Return True when git-ops guard is active."""
    return (root / GIT_OPS_GUARD_RELATIVE).exists()


def _manual_window_lock_active(root: Path) -> bool:
    """Return True when manual human execution window lock is active."""
    return (root / MANUAL_WINDOW_LOCK_RELATIVE).exists()


def _build_autonomous_command(*, args: SimpleNamespace, evidence_tag: str) -> List[str]:
    """Build autonomous evolve command for one triggered run."""
    command = [
        sys.executable,
        '-m',
        'scripts.maintenance.autonomous_evolve',
        '--profile',
        str(args.profile).strip().lower(),
        '--commit',
        '--commit-message',
        str(args.commit_message),
        '--commit-retries',
        str(int(args.commit_retries)),
        '--evidence-tag',
        evidence_tag,
    ]
    if bool(args.commit_no_verify_fallback):
        command.append('--commit-no-verify-fallback')
    else:
        command.append('--no-commit-no-verify-fallback')
    if bool(args.continue_on_failure):
        command.append('--continue-on-failure')
    return command


def _emit_stream(output: str) -> None:
    """Emit command stream lines."""
    for line in output.splitlines():
        stripped = line.strip()
        if stripped:
            emit_line(stripped)


def _run(args: SimpleNamespace) -> int:
    """Execute the poll loop."""
    root = repo_root()
    cycle = 0
    triggered = 0
    exit_code = 0
    max_cycles = 1 if bool(args.once) else int(args.max_cycles)
    try:
        while True:
            cycle += 1
            status_lines = _git_status_lines(root)
            if status_lines:
                if _manual_window_lock_active(root):
                    emit_line(
                        'Poll cycle {0}: manual window lock active; skipping autonomous trigger.'.format(
                            cycle
                        )
                    )
                elif _git_ops_guard_active(root):
                    emit_line(
                        'Poll cycle {0}: git-ops guard active; skipping autonomous trigger.'.format(
                            cycle
                        )
                    )
                elif _pre_push_guard_active(root):
                    emit_line(
                        'Poll cycle {0}: pre-push guard active; skipping autonomous trigger.'.format(
                            cycle
                        )
                    )
                else:
                    triggered += 1
                    evidence_tag = '{0}_{1}_{2:03d}'.format(
                        str(args.evidence_tag_prefix).strip() or 'auto_poll',
                        _utc_stamp(),
                        triggered,
                    )
                    command = _build_autonomous_command(args=args, evidence_tag=evidence_tag)
                    emit_line(
                        'Poll cycle {0}: detected {1} changed paths; triggering autonomous evolve.'.format(
                            cycle, len(status_lines)
                        )
                    )
                    if bool(args.dry_run):
                        emit_line('Dry run command: {0}'.format(' '.join(command)))
                    else:
                        result = run_command(command, cwd=root, capture_output=True)
                        _emit_stream(result.stdout or '')
                        _emit_stream(result.stderr or '')
                        if result.returncode != 0:
                            exit_code = int(result.returncode)
                            emit_line(
                                'Autonomous run failed in cycle {0} with exit code {1}.'.format(
                                    cycle, result.returncode
                                )
                            )
            else:
                emit_line('Poll cycle {0}: no changes detected.'.format(cycle))

            if max_cycles > 0 and cycle >= max_cycles:
                break
            if int(args.max_triggers) > 0 and triggered >= int(args.max_triggers):
                break
            time.sleep(int(args.interval))
    except KeyboardInterrupt:
        emit_line('Polling interrupted by user.')
        return exit_code
    return exit_code


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
