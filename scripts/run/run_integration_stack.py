"""Manage the integration docker compose stack."""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from types import SimpleNamespace
from typing import Optional

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.evidence.session import record_assumption
from di_effect_tooling.evidence.session import validate_evidence_options
from di_effect_tooling.integration.compose import build_compose_base_args
from di_effect_tooling.integration.compose import parse_profiles
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.env import INTEGRATION_ENV_LOCAL_REL
from di_effect_tooling.repo.env import load_runtime_env
from di_effect_tooling.repo.env import resolve_env_file_layers
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.tool_stack.defaults import INTEGRATION_COMPOSE_REL
from di_effect_tooling.workflow.evidence import make_evidence_execute
from di_effect_tooling.workflow.steps import run_labeled_command

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Manage integration docker compose stack.', add_completion=False)

# Helpers


_DEFAULTS = SimpleNamespace(
    action=None,
    env_file=None,
    compose_file=INTEGRATION_COMPOSE_REL,
    profile='',
    parallel_limit='1',
    tail='200',
    auto_down=False,
    evidence_dir=None,
    evidence_tag=None,
)


@app.command()
def run(  # noqa: PLR0913 - CLI options surface
    ctx: typer.Context,
    action: str = typer.Argument(..., help='Action to run.'),
    env_file: Optional[str] = typer.Option(
        _DEFAULTS.env_file,
        '--env-file',
        help='Environment file path.',
    ),
    compose_file: str = typer.Option(
        _DEFAULTS.compose_file,
        '--compose-file',
        help='Docker compose file path.',
    ),
    profile: str = typer.Option(
        _DEFAULTS.profile,
        '--profile',
        help='Comma-separated compose profile list.',
    ),
    parallel_limit: str = typer.Option(
        _DEFAULTS.parallel_limit,
        '--parallel-limit',
        help='Compose parallel limit.',
    ),
    tail: str = typer.Option(
        _DEFAULTS.tail,
        '--tail',
        help='Logs tail line count.',
    ),
    auto_down: bool = typer.Option(
        _DEFAULTS.auto_down,
        '--auto-down',
        help='Auto-down stack after action.',
    ),
    evidence_dir: Optional[str] = typer.Option(
        _DEFAULTS.evidence_dir,
        '--evidence-dir',
        help='Evidence directory override.',
    ),
    evidence_tag: Optional[str] = typer.Option(
        _DEFAULTS.evidence_tag,
        '--evidence-tag',
        help='Evidence tag override.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the command."""
    _validate_action(action)
    args = prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        action=action,
        env_file=env_file,
        compose_file=compose_file,
        profile=profile,
        parallel_limit=parallel_limit,
        tail=tail,
        auto_down=auto_down,
        evidence_dir=evidence_dir,
        evidence_tag=evidence_tag,
    )
    validate_evidence_options(args.evidence_dir, args.evidence_tag)
    return _run(args)


def _run(args: SimpleNamespace) -> int:
    """Execute integration stack action flow."""
    root = repo_root()
    compose_file = resolve_repo_path(root, str(args.compose_file))
    profiles = parse_profiles(args.profile)

    env = dict(os.environ)
    if args.parallel_limit:
        env['COMPOSE_PARALLEL_LIMIT'] = str(args.parallel_limit)
    env, resolved_env_file = load_runtime_env(
        root=root,
        base_env=env,
        env_file=args.env_file,
        default_env_file=INTEGRATION_ENV_LOCAL_REL,
        require_existing_env_file=True,
        resolver=resolve_env_file_layers,
    )

    evidence = EvidenceSession.from_args(
        root=root,
        args=args,
        log_name='integration-stack.log',
        metadata={
            'tool': 'run_integration_stack',
            'action': args.action,
            'compose_file': str(compose_file),
            'profile': args.profile,
            'auto_down': args.auto_down,
        },
    )
    evidence.emit(f'compose_file={compose_file}')
    if resolved_env_file:
        evidence.emit(f'env_file={resolved_env_file}')
    else:
        record_assumption(
            evidence.evidence_dir,
            context='integration env file not found',
            decision='use process environment only',
            alternatives=['pass --env-file explicitly'],
            reason='continue stack operations without blocking on env file discovery',
            revisit=True,
        )
    if profiles:
        evidence.emit(f'profiles={",".join(profiles)}')
    else:
        record_assumption(
            evidence.evidence_dir,
            context='compose profiles not provided',
            decision='run without profile overrides',
            alternatives=['--profile heavy'],
            reason='use compose defaults without blocking on profile selection',
        )

    base_args = build_compose_base_args(compose_file, profiles)
    execute = make_evidence_execute(evidence)
    action_command = []
    action_label = ''
    if args.action == 'up':
        action_label = 'Starting integration stack'
        action_command = [*base_args, 'up', '-d']
    elif args.action == 'down':
        action_label = 'Stopping integration stack'
        action_command = [*base_args, 'down', '--remove-orphans']
    elif args.action == 'ps':
        action_label = 'Listing integration stack status'
        action_command = [*base_args, 'ps']
    elif args.action == 'logs':
        action_label = 'Reading integration stack logs'
        action_command = [*base_args, 'logs', '--tail', str(args.tail)]
    exit_code = run_labeled_command(
        action_label,
        action_command,
        cwd=root,
        env=env,
        emit=evidence.emit,
        execute=execute,
        emit_failure=False,
    )
    if args.auto_down and args.action != 'down':
        evidence.emit('Auto-down enabled; tearing down stack.')
        down_code = run_labeled_command(
            'Auto-down integration stack',
            [*base_args, 'down', '--remove-orphans'],
            cwd=root,
            env=env,
            emit=evidence.emit,
            execute=execute,
            emit_failure=False,
        )
        if exit_code == 0 and down_code != 0:
            exit_code = down_code
    status = 'success' if exit_code == 0 else 'failed'
    evidence.record_latest(
        'integration_stack',
        extra={'status': status, 'exit_code': exit_code, 'action': args.action},
    )
    evidence.close(status=status, exit_code=exit_code)
    return exit_code


# ============================================================================
# Helpers
# ============================================================================


def _validate_action(action: str) -> None:
    """Validate action."""
    if action not in {'up', 'down', 'ps', 'logs'}:
        raise ValueError('action must be one of: up, down, ps, logs')


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
