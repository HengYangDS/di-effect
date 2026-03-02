"""Manage the integration docker compose stack."""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.evidence.session import record_assumption
from di_effect_tooling.evidence.session import validate_evidence_options
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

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
    compose_file='tools/integration/docker-compose.integration.yml',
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
    args = SimpleNamespace(
        action=action,
        compose_file=compose_file,
        profile=profile,
        parallel_limit=parallel_limit,
        tail=tail,
        auto_down=auto_down,
        evidence_dir=evidence_dir,
        evidence_tag=evidence_tag,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    validate_evidence_options(args.evidence_dir, args.evidence_tag)

    root = repo_root()
    compose_file = Path(args.compose_file).resolve()
    profiles = _parse_profiles(args.profile)

    env = dict(os.environ)
    if args.parallel_limit:
        env['COMPOSE_PARALLEL_LIMIT'] = str(args.parallel_limit)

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

    base_args = _compose_base_args(compose_file, profiles)

    if args.action == 'up':
        exit_code = _run([*base_args, 'up', '-d'], env, root, evidence)
    elif args.action == 'down':
        exit_code = _run([*base_args, 'down', '--remove-orphans'], env, root, evidence)
    elif args.action == 'ps':
        exit_code = _run([*base_args, 'ps'], env, root, evidence)
    elif args.action == 'logs':
        exit_code = _run([*base_args, 'logs', '--tail', str(args.tail)], env, root, evidence)
    else:
        exit_code = 1
    if args.auto_down and args.action != 'down':
        evidence.emit('Auto-down enabled; tearing down stack.')
        down_code = _run([*base_args, 'down', '--remove-orphans'], env, root, evidence)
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


def _parse_profiles(value: str) -> List[str]:
    """Parse profiles."""
    tokens = []
    for raw in value.split(','):
        item = raw.strip()
        if item:
            tokens.append(item)
    return tokens


def _compose_base_args(compose_file: Path, profiles: List[str]) -> List[str]:
    """Return compose base args."""
    args = ['docker', 'compose', '-f', str(compose_file)]
    for profile in profiles:
        args.extend(['--profile', profile])
    return args


def _run(command: List[str], env: dict, cwd: Path, evidence: EvidenceSession) -> int:
    """Run."""
    return evidence.run_command(command, env=env, cwd=cwd)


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
