"""Bootstrap the local developer workspace from one canonical entrypoint.

Responsibility: enforce one host env, local worktree posture, Docker boundary, IDE/MCP sync,
and provider-aware bootstrap with minimal operator choice.
Usage: run from any checkout root as the first local bootstrap/doctor command.
Boundary: local filesystem and subprocess only; does not publish remote changes.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from scripts.env import manage_host_env
from scripts.env.host_env_contract import resolve_repo_root

# ============================================================================
# Types and Constants
# ============================================================================

_PROVIDER_CONTEXT_CODE = """
import json
import sys
from di_effect_tooling.repo.work_tracking_policy import is_adapter_only_provider
from di_effect_tooling.repo.work_tracking_policy import mcp_profile_for_provider
from di_effect_tooling.repo.work_tracking_policy import single_master_provider
requested_provider = (sys.argv[1] or '').strip()
requested_profile = (sys.argv[2] or '').strip()
single_master = single_master_provider()
provider = requested_provider or single_master
profile = requested_profile or mcp_profile_for_provider(provider)
payload = {
    'provider': provider,
    'profile': profile,
    'single_master': single_master,
    'adapter_only': bool(is_adapter_only_provider(provider)),
}
print(json.dumps(payload, sort_keys=True))
""".strip()
_IDE_MODE_ENV_NAMES = (
    'DI_EFFECT_WORKSPACE_IDE',
    'DI_EFFECT_IDE',
)
_SUPPORTED_IDE_MODES = frozenset(
    (
        'auto',
        'none',
        'pycharm',
        'vscode',
    )
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Bootstrap the local workspace from the canonical host env and repo policy.',
    add_completion=False,
)


@app.command('apply')
def apply_cli(
    ctx: typer.Context,
    repo_root: str = typer.Option('', '--repo-root', help='Repository root override.'),
    host_env_manager: str = typer.Option(
        '',
        '--host-env-manager',
        help='Explicit host env manager override.',
    ),
    work_provider: str = typer.Option('', '--work-provider', help='Work provider override.'),
    mcp_profile: str = typer.Option('', '--mcp-profile', help='MCP profile override.'),
    ide: str = typer.Option(
        '',
        '--ide',
        help='Workspace interaction plane: auto, none, pycharm, or vscode.',
    ),
    dry_run: bool = typer.Option(False, '--dry-run', help='Print commands only.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Apply the canonical local workspace bootstrap sequence."""
    args = _command_args(
        host_env_manager=host_env_manager,
        work_provider=work_provider,
        mcp_profile=mcp_profile,
        ide=ide,
        dry_run=dry_run,
    )
    args.repo_root = repo_root
    prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        **vars(args),
    )
    return _apply(root=_cli_root(str(args.repo_root or '')), args=args)


@app.command('doctor')
def doctor_cli(
    ctx: typer.Context,
    repo_root: str = typer.Option('', '--repo-root', help='Repository root override.'),
    host_env_manager: str = typer.Option(
        '',
        '--host-env-manager',
        help='Explicit host env manager override.',
    ),
    work_provider: str = typer.Option('', '--work-provider', help='Work provider override.'),
    mcp_profile: str = typer.Option('', '--mcp-profile', help='MCP profile override.'),
    ide: str = typer.Option(
        '',
        '--ide',
        help='Workspace interaction plane: auto, none, pycharm, or vscode.',
    ),
    dry_run: bool = typer.Option(False, '--dry-run', help='Print commands only.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the canonical workspace doctor sequence."""
    args = _command_args(
        host_env_manager=host_env_manager,
        work_provider=work_provider,
        mcp_profile=mcp_profile,
        ide=ide,
        dry_run=dry_run,
    )
    args.repo_root = repo_root
    prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        **vars(args),
    )
    return _doctor(root=_cli_root(str(args.repo_root or '')), args=args)


# ============================================================================
# Helpers
# ============================================================================


def _apply(*, root: Path, args) -> int:  # noqa: ANN001
    """Apply the canonical workspace bootstrap sequence."""
    status = manage_host_env._apply_host_env(  # noqa: SLF001
        root,
        manager_override=str(args.host_env_manager or ''),
    )
    if not status.ready:
        return manage_host_env._emit_status(status)  # noqa: SLF001
    ide_mode = _resolve_ide_mode(root=root, explicit_mode=str(getattr(args, 'ide', '') or ''))
    provider_context = _resolve_provider_context(
        python_path=status.python_path,
        root=root,
        requested_provider=str(args.work_provider or ''),
        requested_profile=str(args.mcp_profile or ''),
    )
    allow_adapter = bool(provider_context.get('adapter_only')) and str(
        provider_context.get('provider')
    ) != str(provider_context.get('single_master'))
    steps = [
        [status.python_path, '-m', 'scripts.checks.check_execution_boundary'],
        [status.python_path, '-m', 'scripts.checks.check_primary_worktree_branch'],
        [status.python_path, '-m', 'scripts.checks.check_primary_worktree_mutation'],
        [status.python_path, '-m', 'scripts.checks.check_gitlab_branch_governance_contract'],
    ]
    steps.extend(
        _build_ide_steps(
            python_path=status.python_path,
            ide_mode=ide_mode,
            check=False,
        )
    )
    steps.append(
        _build_workspace_bootstrap_command(
            python_path=status.python_path,
            provider=str(provider_context['provider']),
            profile=str(provider_context['profile']),
            allow_adapter=allow_adapter,
        )
    )
    return _run_steps(root=root, steps=steps, dry_run=bool(getattr(args, 'dry_run', False)))


def _doctor(*, root: Path, args) -> int:  # noqa: ANN001
    """Run the canonical workspace doctor sequence."""
    status = manage_host_env._doctor_host_env(  # noqa: SLF001
        root, manager_override=str(args.host_env_manager or '')
    )
    if not status.ready:
        return manage_host_env._emit_status(status)  # noqa: SLF001
    ide_mode = _resolve_ide_mode(root=root, explicit_mode=str(getattr(args, 'ide', '') or ''))
    provider_context = _resolve_provider_context(
        python_path=status.python_path,
        root=root,
        requested_provider=str(args.work_provider or ''),
        requested_profile=str(args.mcp_profile or ''),
    )
    allow_adapter = bool(provider_context.get('adapter_only')) and str(
        provider_context.get('provider')
    ) != str(provider_context.get('single_master'))
    provider_command = [
        status.python_path,
        '-m',
        'scripts.run.run_work_tracking_provider',
        '--provider',
        str(provider_context['provider']),
        '--mcp-profile',
        str(provider_context['profile']),
    ]
    if str(provider_context['provider']) != 'control_plane':
        provider_command.append('--require-ready')
    if allow_adapter:
        provider_command.append('--allow-adapter-mode')
    if str(provider_context['provider']) == 'youtrack':
        provider_command.append('--require-runtime')
    steps = [
        [status.python_path, '-m', 'scripts.checks.check_execution_boundary'],
        [status.python_path, '-m', 'scripts.checks.check_primary_worktree_branch'],
        [status.python_path, '-m', 'scripts.checks.check_primary_worktree_mutation'],
        [status.python_path, '-m', 'scripts.checks.check_gitlab_branch_governance_contract'],
    ]
    steps.extend(
        _build_ide_steps(
            python_path=status.python_path,
            ide_mode=ide_mode,
            check=True,
        )
    )
    steps.extend(
        (
            [
                status.python_path,
                '-m',
                'scripts.sync.sync_local_mcp_config',
                '--check',
                '--profile',
                str(provider_context['profile']),
                '--python',
                status.python_path,
            ],
            provider_command,
        )
    )
    return _run_steps(root=root, steps=steps, dry_run=bool(getattr(args, 'dry_run', False)))


def _build_workspace_bootstrap_command(
    *,
    python_path: str,
    provider: str,
    profile: str,
    allow_adapter: bool,
):
    """Build the workspace bootstrap command for the selected provider profile."""
    command = [
        python_path,
        '-m',
        'scripts.ops.bootstrap_agentic_team_workspace',
        '--work-provider',
        provider,
        '--mcp-profile',
        profile,
    ]
    if allow_adapter:
        command.append('--allow-adapter-work-provider')
    return command


def _build_ide_steps(
    *,
    python_path: str,
    ide_mode: str,
    check: bool,
) -> Tuple[Sequence[str], ...]:
    """Return optional IDE synchronization steps for the selected interaction plane."""
    if ide_mode != 'pycharm':
        return ()
    sync_command = [
        python_path,
        '-m',
        'scripts.sync.sync_pycharm_sdk',
        '--python',
        python_path,
    ]
    ide_apply_command = [python_path, '-m', 'scripts.run.run_ide_apply', '--ide-dir', '.idea']
    if check:
        sync_command.insert(3, '--check')
        ide_apply_command.append('--check')
    return (
        sync_command,
        ide_apply_command,
        [
            python_path,
            '-m',
            'scripts.run.run_ai_ide_audit',
            '--with-mcp',
            '--no-manual',
            '--python',
            python_path,
        ],
    )


def _resolve_ide_mode(*, root: Path, explicit_mode: str) -> str:
    """Resolve the effective IDE interaction plane for the workspace."""
    requested = _normalize_ide_mode(explicit_mode)
    if not requested:
        for env_name in _IDE_MODE_ENV_NAMES:
            requested = _normalize_ide_mode(str(os.environ.get(env_name) or ''))
            if requested:
                break
    if not requested:
        requested = 'auto'
    if requested != 'auto':
        return requested
    if (root / '.idea').is_dir():
        return 'pycharm'
    return 'none'


def _normalize_ide_mode(raw_value: str) -> str:
    """Normalize one IDE interaction-plane token."""
    token = str(raw_value or '').strip().lower()
    if not token:
        return ''
    if token not in _SUPPORTED_IDE_MODES:
        message = 'Unsupported workspace IDE mode: {0}. Expected one of: {1}.'.format(
            token,
            ', '.join(sorted(_SUPPORTED_IDE_MODES)),
        )
        raise RuntimeError(message)
    return token


def _resolve_provider_context(
    *,
    python_path: str,
    root: Path,
    requested_provider: str,
    requested_profile: str,
) -> Dict[str, object]:
    """Return the effective work-provider and MCP profile selection."""
    result = subprocess.run(
        [
            python_path,
            '-c',
            _PROVIDER_CONTEXT_CODE,
            requested_provider,
            requested_profile,
        ],
        cwd=str(root),
        env=_build_repo_python_env(root),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True,
        check=False,
    )
    if result.returncode != 0:
        message = str(result.stderr or result.stdout or '').strip() or 'provider context failed'
        raise RuntimeError(message)
    try:
        payload = json.loads(str(result.stdout or '').strip())
    except ValueError as exc:
        raise RuntimeError('Provider context returned invalid JSON.') from exc
    if not isinstance(payload, dict):
        raise TypeError('Provider context must return a JSON object.')
    return payload


def _run_steps(*, root: Path, steps, dry_run: bool):  # noqa: ANN001
    """Run or print the selected bootstrap steps."""
    command_env = _build_repo_python_env(root)
    for command in steps:
        print(_shell_join(command))
        if dry_run:
            continue
        completed = subprocess.run(
            [str(part) for part in command],
            cwd=str(root),
            env=command_env,
            check=False,
        )
        if completed.returncode != 0:
            return int(completed.returncode)
    return 0


def _build_repo_python_env(root: Path) -> Dict[str, str]:
    """Return a repo-aware Python environment for spawned subprocesses."""
    env = dict(os.environ)
    pythonpath_entries = [str(root)]
    packages_dir = root / 'packages'
    if packages_dir.is_dir():
        for entry in sorted(packages_dir.iterdir()):
            src = entry / 'src'
            if src.is_dir():
                pythonpath_entries.append(str(src))
    current = str(env.get('PYTHONPATH', '') or '').strip()
    if current:
        pythonpath_entries.append(current)
    env['PYTHONPATH'] = os.pathsep.join(pythonpath_entries)
    return env


def _shell_join(parts):  # noqa: ANN001
    """Return one display-safe shell command string."""
    return ' '.join(_quote_shell(str(part)) for part in parts)


def _quote_shell(value: str) -> str:
    """Return one shell-quoted token."""
    if not value:
        return "''"
    safe = set('abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._-/=:')
    if all(char in safe for char in value):
        return value
    return "'" + value.replace("'", "'\\''") + "'"


def _cli_root(repo_root: str) -> Path:
    """Resolve the effective CLI repo root."""
    if repo_root:
        return resolve_repo_root(Path(repo_root).expanduser())
    return resolve_repo_root()


def _command_args(
    *,
    host_env_manager: str,
    work_provider: str,
    mcp_profile: str,
    ide: str,
    dry_run: bool,
):
    """Build the command argument namespace used by the existing helpers."""
    return SimpleNamespace(
        host_env_manager=host_env_manager,
        work_provider=work_provider,
        mcp_profile=mcp_profile,
        ide=ide,
        dry_run=dry_run,
    )


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[Sequence[str]] = None) -> int:
    """CLI entrypoint."""
    if argv is None:
        return run_app(app)
    original_argv = list(sys.argv)
    sys.argv = [original_argv[0], *list(argv)]
    try:
        return run_app(app)
    finally:
        sys.argv = original_argv


if __name__ == '__main__':
    raise SystemExit(main())
