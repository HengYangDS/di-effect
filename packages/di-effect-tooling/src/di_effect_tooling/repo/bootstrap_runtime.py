"""Bootstrap the local developer workspace from the canonical host env and repo policy.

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
from pathlib import Path
from typing import Dict
from typing import Sequence
from typing import Tuple

from di_effect_tooling.repo.env_management import apply_host_env
from di_effect_tooling.repo.env_management import doctor_host_env
from di_effect_tooling.repo.env_management import HostEnvStatus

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
# Public API
# ============================================================================


def apply_workspace(
    *,
    root: Path,
    host_env_manager: str = '',
    work_provider: str = '',
    mcp_profile: str = '',
    ide: str = '',
    dry_run: bool = False,
) -> int:
    """Apply the canonical workspace bootstrap sequence.

    Args:
        root (Path): Repository root directory.
        host_env_manager (str): Explicit host environment manager override.
        work_provider (str): Explicit work-tracking provider override.
        mcp_profile (str): Explicit MCP profile selection override.
        ide (str): Explicit IDE interaction plane override.
        dry_run (bool): Whether to print commands without executing them.

    Returns:
        int: Combined process exit code.
    """
    status = apply_host_env(
        root,
        manager_override=host_env_manager,
    )
    if not status.ready:
        return emit_host_env_status(status)
    ide_mode = _resolve_ide_mode(root=root, explicit_mode=ide)
    provider_context = _resolve_provider_context(
        python_path=status.python_path,
        root=root,
        requested_provider=work_provider,
        requested_profile=mcp_profile,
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
    return _run_steps(root=root, steps=steps, dry_run=dry_run)


def doctor_workspace(
    *,
    root: Path,
    host_env_manager: str = '',
    work_provider: str = '',
    mcp_profile: str = '',
    ide: str = '',
    dry_run: bool = False,
) -> int:
    """Run the canonical workspace doctor sequence.

    Args:
        root (Path): Repository root directory.
        host_env_manager (str): Explicit host environment manager override.
        work_provider (str): Explicit work-tracking provider override.
        mcp_profile (str): Explicit MCP profile selection override.
        ide (str): Explicit IDE interaction plane override.
        dry_run (bool): Whether to print commands without executing them.

    Returns:
        int: Combined process exit code.
    """
    status = doctor_host_env(root, manager_override=host_env_manager)
    if not status.ready:
        return emit_host_env_status(status)
    ide_mode = _resolve_ide_mode(root=root, explicit_mode=ide)
    provider_context = _resolve_provider_context(
        python_path=status.python_path,
        root=root,
        requested_provider=work_provider,
        requested_profile=mcp_profile,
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
    return _run_steps(root=root, steps=steps, dry_run=dry_run)


# ============================================================================
# Private Helpers
# ============================================================================


def emit_host_env_status(status: HostEnvStatus) -> int:
    """Emit one human-readable host environment status report.

    Args:
        status (HostEnvStatus): Resolved host environment status payload.

    Returns:
        int: 0 if ready, 1 if issues were found.
    """
    import sys

    lines = [
        'manager={0}'.format(status.manager or '-'),
        'env_name={0}'.format(status.contract.env_name),
        'python_expected={0}'.format(status.contract.python_version),
        'python_actual={0}'.format(status.python_version or '-'),
        'python_path={0}'.format(status.python_path or '-'),
        'requirements={0}'.format(status.requirements_path or '-'),
        'status={0}'.format('ready' if status.ready else 'not-ready'),
    ]
    for line in lines:
        sys.stdout.write(line + '\n')
    if status.issues:
        for issue in status.issues:
            sys.stderr.write(issue + '\n')
        return 1
    return 0


def _build_workspace_bootstrap_command(
    *,
    python_path: str,
    provider: str,
    profile: str,
    allow_adapter: bool,
) -> Sequence[str]:
    """Build the workspace bootstrap command for the selected provider profile.

    Args:
        python_path (str): Python interpreter path.
        provider (str): Work-tracking provider name.
        profile (str): MCP profile selection.
        allow_adapter (bool): Whether to allow adapter mode.

    Returns:
        Sequence[str]: List of command components.
    """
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
    """Return optional IDE synchronization steps for the selected interaction plane.

    Args:
        python_path (str): Python interpreter path.
        ide_mode (str): Active IDE mode ('pycharm', 'none', etc).
        check (bool): Whether to run in check-only mode.

    Returns:
        Tuple[Sequence[str], ...]: List of IDE sync commands.
    """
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
    """Resolve the effective IDE interaction plane for the workspace.

    Args:
        root (Path): Repository root.
        explicit_mode (str): Explicitly requested IDE mode.

    Returns:
        str: Resolved IDE mode.
    """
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
    """Normalize one IDE interaction-plane token.

    Args:
        raw_value (str): Raw input token.

    Returns:
        str: Normalized IDE mode.

    Raises:
        RuntimeError: If the IDE mode is not supported.
    """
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
    """Return the effective work-provider and MCP profile selection.

    Args:
        python_path (str): Python interpreter path.
        root (Path): Repository root.
        requested_provider (str): Explicitly requested work provider.
        requested_profile (str): Explicitly requested MCP profile.

    Returns:
        Dict[str, object]: Resolved provider context.

    Raises:
        RuntimeError: If the provider resolution script fails.
        TypeError: If the result is not a valid JSON object.
    """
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


def _run_steps(*, root: Path, steps: Sequence[Sequence[str]], dry_run: bool) -> int:
    """Run or print the selected bootstrap steps.

    Args:
        root (Path): Repository root.
        steps (Sequence[Sequence[str]]): List of commands to run.
        dry_run (bool): Whether to only print commands.

    Returns:
        int: Combined process exit code.
    """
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
    """Return a repo-aware Python environment for spawned subprocesses.

    Args:
        root (Path): Repository root.

    Returns:
        Dict[str, str]: Derived environment mapping.
    """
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


def _shell_join(parts: Sequence[str]) -> str:
    """Return one display-safe shell command string.

    Args:
        parts (Sequence[str]): Command components.

    Returns:
        str: Shell-quoted joined string.
    """
    return ' '.join(_quote_shell(str(part)) for part in parts)


def _quote_shell(value: str) -> str:
    """Return one shell-quoted token.

    Args:
        value (str): Raw string value.

    Returns:
        str: Shell-quoted value.
    """
    if not value:
        return "''"
    safe = set('abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._-/=:')
    if all(char in safe for char in value):
        return value
    return "'" + value.replace("'", "'\\''") + "'"
