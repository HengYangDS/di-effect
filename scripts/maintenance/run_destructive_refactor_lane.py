"""Run a controlled destructive-refactor lane with charter and hard gates."""

# ============================================================================
# Imports
# ============================================================================

import json
import sys
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional

from di_effect_core.exceptions.config import ConfigError
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.evidence.session import record_assumption
from di_effect_tooling.evidence.session import validate_evidence_options
from di_effect_tooling.mcp.runtime.assembly import load_mcp_assembly
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.pythonpath import apply_pythonpath
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_GIT_CONFIG = '.config/tooling/agents/profiles/unattended.toml'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Run destructive refactor lane with explicit charter and stage gates.',
    add_completion=False,
)


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    evidence_tag: Optional[str] = typer.Option(
        None,
        '--evidence-tag',
        help='Evidence tag (required).',
    ),
    charter_path: Optional[str] = typer.Option(
        None,
        '--charter-path',
        help='Path to creative charter (default: <evidence>/creative_charter.md).',
    ),
    profile: str = typer.Option(
        'hardening',
        '--profile',
        help='run_agentic_workflow profile (recommended: hardening).',
    ),
    mcp_profile: Optional[str] = typer.Option(
        None,
        '--mcp-profile',
        help='MCP stage-gate profile (required; explicit CLI/config only).',
    ),
    git_config: str = typer.Option(
        DEFAULT_GIT_CONFIG,
        '--git-config',
        help='control-plane git policy profile.',
    ),
    execute_commit: bool = typer.Option(
        False,
        '--execute-commit',
        help='Execute commit after hardening workflow and release gate pass.',
    ),
    commit_push: bool = typer.Option(
        False,
        '--commit-push',
        help='Push during commit execution (effective with --execute-commit).',
    ),
    continue_on_failure: bool = typer.Option(
        False,
        '--continue-on-failure/--stop-on-failure',
        help='Continue after failures.',
    ),
    verbose_output: bool = typer.Option(
        False,
        '--verbose-output',
        help='Emit verbose output.',
    ),
    evidence_dir: Optional[str] = typer.Option(
        None,
        '--evidence-dir',
        help='Evidence directory override.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run destructive-refactor lane."""
    args = SimpleNamespace(
        evidence_tag=evidence_tag,
        charter_path=charter_path,
        profile=profile,
        mcp_profile=mcp_profile,
        git_config=git_config,
        execute_commit=execute_commit,
        commit_push=commit_push,
        continue_on_failure=continue_on_failure,
        verbose_output=verbose_output,
        evidence_dir=evidence_dir,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    if not str(args.evidence_tag or '').strip():
        raise typer.BadParameter('--evidence-tag is required for destructive lane.')
    args.mcp_profile = _resolve_mcp_profile(args.mcp_profile)
    validate_evidence_options(args.evidence_dir, args.evidence_tag)
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace) -> int:
    """Execute lane workflow."""
    root = repo_root()
    env = dict(apply_pythonpath(root=root))
    evidence = EvidenceSession.from_args(
        root=root,
        args=args,
        log_name='destructive-refactor-lane.log',
        metadata={
            'tool': 'run_destructive_refactor_lane',
            'profile': args.profile,
            'mcp_profile': args.mcp_profile,
            'execute_commit': bool(args.execute_commit),
            'git_config': args.git_config,
        },
    )
    exit_code = 0
    steps: List[Dict[str, object]] = []
    charter = _resolve_charter(args, evidence=evidence)
    if charter is None:
        evidence.close(status='failed', exit_code=1)
        return 1
    if args.verbose_output:
        evidence.emit(f'evidence_tag={args.evidence_tag}')
        evidence.emit(f'charter_path={charter}')
        evidence.emit(f'mcp_profile={args.mcp_profile}')
        evidence.emit(f'git_config={args.git_config}')

    try:
        commands = [
            (
                'MCP gate (plan)',
                _mcp_gate_command(profile=args.mcp_profile, stage='plan'),
            ),
            (
                'Run hardening workflow',
                _workflow_command(args),
            ),
        ]
        if args.execute_commit:
            commands.extend(
                [
                    (
                        'MCP gate (release)',
                        _mcp_gate_command(profile=args.mcp_profile, stage='release'),
                    ),
                    (
                        'Control-plane commit execute',
                        _commit_command(args),
                    ),
                ]
            )
        for label, command in commands:
            evidence.emit('Running {0}...'.format(label))
            code = evidence.run_command(command, env=env, cwd=root)
            steps.append({'label': label, 'command': command, 'exit_code': code})
            if code != 0 and exit_code == 0:
                exit_code = code
            if code != 0 and not args.continue_on_failure:
                break
    finally:
        _write_summary(
            evidence=evidence, args=args, charter_path=charter, steps=steps, exit_code=exit_code
        )
        status = 'success' if exit_code == 0 else 'failed'
        evidence.record_latest(
            'destructive_refactor_lane',
            extra={
                'status': status,
                'exit_code': exit_code,
                'profile': args.profile,
                'mcp_profile': args.mcp_profile,
                'charter_path': str(charter) if charter else None,
            },
        )
        evidence.close(status=status, exit_code=exit_code)
    return exit_code


def _resolve_charter(args: SimpleNamespace, *, evidence: EvidenceSession) -> Optional[Path]:
    """Resolve and validate creative charter path."""
    if args.charter_path:
        charter = (repo_root() / args.charter_path).resolve()
    elif evidence.evidence_dir:
        charter = (evidence.evidence_dir / 'creative_charter.md').resolve()
        record_assumption(
            evidence.evidence_dir,
            context='charter path not provided',
            decision='use default evidence-local creative_charter.md',
            alternatives=['--charter-path <path>'],
            reason='destructive lane requires explicit charter evidence before execution',
            revisit=False,
        )
    else:
        evidence.emit('Cannot resolve charter path without --charter-path or evidence directory.')
        return None
    if not charter.exists():
        evidence.emit('Creative charter not found: {0}'.format(charter))
        evidence.emit('Create charter first: var/evidence/<tag>/creative_charter.md')
        return None
    return charter


def _resolve_mcp_profile(raw_profile: Optional[str]) -> str:
    """Resolve explicit MCP profile and fail fast for missing/unknown values."""
    candidate = str(raw_profile or '').strip()
    if not candidate:
        raise typer.BadParameter(
            '--mcp-profile is required; no implicit default mapping is allowed.'
        )
    try:
        assembly = load_mcp_assembly(root=repo_root())
        return assembly.canonical_profile(candidate)
    except ConfigError as exc:
        raise typer.BadParameter(str(exc)) from exc


def _workflow_command(args: SimpleNamespace) -> List[str]:
    """Build hardening workflow command."""
    command = [
        sys.executable,
        '-m',
        'scripts.run.run_agentic_workflow',
        '--profile',
        args.profile,
        '--git-config',
        args.git_config,
        '--evidence-tag',
        args.evidence_tag,
        '--mcp-profile',
        args.mcp_profile,
        '--enforce-mcp-gates',
        '--mcp-gate-strict',
        '--commit-plan',
        '--no-commit-execute',
    ]
    if args.continue_on_failure:
        command.append('--continue-on-failure')
    else:
        command.append('--stop-on-failure')
    if args.verbose_output:
        command.append('--verbose-output')
    return command


def _commit_command(args: SimpleNamespace) -> List[str]:
    """Build control-plane commit execute command."""
    command = [
        sys.executable,
        '-m',
        'di_effect_cli.agents.cli',
        'commit',
        '--json-lines',
        '--json-tag',
        str(args.evidence_tag),
        '--git-config',
        args.git_config,
    ]
    command.append('--push' if args.commit_push else '--no-push')
    return command


def _mcp_gate_command(*, profile: str, stage: str) -> List[str]:
    """Build MCP gate command."""
    return [
        sys.executable,
        '-m',
        'di_effect_tooling.mcp',
        'gate',
        '--profile',
        profile,
        '--stage',
        stage,
        '--strict',
        '--json',
    ]


def _write_summary(
    *,
    evidence: EvidenceSession,
    args: SimpleNamespace,
    charter_path: Optional[Path],
    steps: List[Dict[str, object]],
    exit_code: int,
) -> None:
    """Write lane summary."""
    if not evidence.evidence_dir:
        return
    payload = {
        'generated_at': _utc_now(),
        'profile': args.profile,
        'mcp_profile': args.mcp_profile,
        'git_config': args.git_config,
        'evidence_tag': args.evidence_tag,
        'charter_path': str(charter_path) if charter_path else None,
        'execute_commit': bool(args.execute_commit),
        'commit_push': bool(args.commit_push),
        'exit_code': exit_code,
        'steps': steps,
    }
    summary_path = evidence.evidence_dir / 'destructive-refactor-lane-summary.json'
    summary_path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=True) + '\n', encoding='utf-8'
    )


def _utc_now() -> str:
    """Return current UTC timestamp."""
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
