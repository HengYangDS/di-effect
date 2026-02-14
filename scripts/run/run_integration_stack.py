"""Manage the integration docker compose stack."""

# ============================================================================
# Imports
# ============================================================================

import os
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

import click

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts._shared._bootstrap import configure_pycache_prefix  # noqa: E402

configure_pycache_prefix(SCRIPT_ROOT)

from scripts._shared._config import CONFIG_OPTION  # noqa: E402
from scripts._shared._config import CONFIG_SECTION_OPTION  # noqa: E402
from scripts._shared._config import LOG_JSON_OPTION  # noqa: E402
from scripts._shared._config import apply_cli_options  # noqa: E402
from scripts._shared._evidence import EVIDENCE_DIR_OPTION  # noqa: E402
from scripts._shared._evidence import EVIDENCE_TAG_OPTION  # noqa: E402
from scripts._shared._evidence import EvidenceSession  # noqa: E402
from scripts._shared._evidence import record_assumption  # noqa: E402
from scripts._shared._evidence import validate_evidence_options  # noqa: E402
from scripts._shared._script_utils import repo_root  # noqa: E402
from scripts._shared._typer import run_app  # noqa: E402
from scripts._shared._typer import typer  # noqa: E402


def _parse_profiles(value: str) -> List[str]:
    tokens = []
    for raw in value.split(','):
        item = raw.strip()
        if item:
            tokens.append(item)
    return tokens


def _compose_base_args(compose_file: Path, profiles: List[str]) -> List[str]:
    args = ['docker', 'compose', '-f', str(compose_file)]
    for profile in profiles:
        args.extend(['--profile', profile])
    return args


def _run(command: List[str], env: dict, cwd: Path, evidence: EvidenceSession) -> int:
    return evidence.run_command(command, env=env, cwd=cwd)


app = typer.Typer(help='Manage integration docker compose stack.', add_completion=False)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    action: str = typer.Argument(
        ...,
        click_type=click.Choice(['up', 'down', 'ps', 'logs']),
        help='Action to run.',
    ),
    compose_file: str = typer.Option(
        'tools/integration/docker-compose.integration.yml',
        '--compose-file',
        help='Docker compose file.',
    ),
    profile: str = typer.Option('', '--profile', help='Comma-separated compose profiles.'),
    parallel_limit: str = typer.Option(
        '1', '--parallel-limit', help='COMPOSE_PARALLEL_LIMIT override.'
    ),
    tail: str = typer.Option('200', '--tail', help='Tail lines for logs action.'),
    auto_down: bool = typer.Option(False, '--auto-down', help='Run down after command.'),
    evidence_dir: Optional[str] = EVIDENCE_DIR_OPTION,
    evidence_tag: Optional[str] = EVIDENCE_TAG_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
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


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
