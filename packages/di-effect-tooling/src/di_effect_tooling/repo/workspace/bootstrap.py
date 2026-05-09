"""Workspace bootstrap orchestration.

Responsibility: Converge host env, git workspace defaults, repo-local MCP projections, and IDE state.
Usage: Imported by registered host-env apply and doctor command-plane workflows.
Boundary: Local workspace orchestration only; concrete mutation/check logic stays in owned modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Tuple

from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.mcp.runtime.configuration.projections.local_clients import (
    sync_repo_local_configs,
)
from di_effect_tooling.repo.host_env.runtime.reconciliation import apply_host_env
from di_effect_tooling.repo.host_env.runtime.reconciliation import doctor_host_env
from di_effect_tooling.repo.host_env.runtime.status import emit_host_env_status
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.work_tracking.policy import mcp_profile_for_provider
from di_effect_tooling.repo.workspace.ide.control import sync_ide_settings

# ============================================================================
# Types and Constants
# ============================================================================

_AUTO_IDE_MODES = {'', 'auto'}
_SKIP_IDE_MODES = {'none', 'off', 'false', 'no', '0'}
_PYCHARM_IDE_MODES = {'pycharm', *_AUTO_IDE_MODES}
_VSCODE_IDE_MODES = {'vscode', 'vs-code', 'visual-studio-code'}
_LOCAL_IDE_DIR = '.idea'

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
    """Apply the canonical local workspace bootstrap sequence."""
    root_path = Path(root).expanduser().resolve()
    profile = _effective_mcp_profile(mcp_profile=mcp_profile, work_provider=work_provider)
    if dry_run:
        return _emit_plan(root_path, profile=profile, ide=ide, action='apply')

    status = apply_host_env(root_path, manager_override=str(host_env_manager or ''))
    status_code = emit_host_env_status(status)
    if status_code != 0:
        return status_code

    mcp_code = _sync_mcp(
        root_path,
        check=False,
        profile=profile,
        python_cmd=status.python_path or 'python',
        ensure_venv=True,
    )
    if mcp_code != 0:
        return mcp_code
    return _run_ide_phase(
        root_path,
        check=False,
        ide=ide,
    )


def doctor_workspace(
    *,
    root: Path,
    host_env_manager: str = '',
    work_provider: str = '',
    mcp_profile: str = '',
    ide: str = '',
    dry_run: bool = False,
) -> int:
    """Run the canonical workspace doctor sequence."""
    root_path = Path(root).expanduser().resolve()
    profile = _effective_mcp_profile(mcp_profile=mcp_profile, work_provider=work_provider)
    if dry_run:
        return _emit_plan(root_path, profile=profile, ide=ide, action='doctor')

    status = doctor_host_env(root_path, manager_override=str(host_env_manager or ''))
    status_code = emit_host_env_status(status)
    if status_code != 0:
        return status_code

    mcp_code = _sync_mcp(
        root_path,
        check=True,
        profile=profile,
        python_cmd=status.python_path or 'python',
        ensure_venv=False,
    )
    if mcp_code != 0:
        return mcp_code
    return _run_ide_phase(
        root_path,
        check=True,
        ide=ide,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _effective_mcp_profile(*, mcp_profile: str, work_provider: str) -> str:
    explicit = str(mcp_profile or '').strip()
    if explicit:
        return explicit
    provider = str(work_provider or '').strip()
    if not provider:
        return ''
    return str(mcp_profile_for_provider(provider) or '').strip()


def _emit_plan(root: Path, *, profile: str, ide: str, action: str) -> int:
    check_flag = '--check' if action == 'doctor' else ''
    mode = str(ide or '').strip().lower()
    run_pycharm = mode not in _SKIP_IDE_MODES and mode not in _VSCODE_IDE_MODES
    emit_line(f'workspace_root={root.as_posix()}')
    if action == 'apply':
        emit_line(f'plan: {build_command_plane_tool_text("env.apply", "host-env")}')
        emit_line(
            _render_plan_command(
                build_command_plane_tool_text('workspace.mcp.sync-local-clients'),
                profile,
            )
        )
        if run_pycharm:
            emit_line(
                f'plan: {build_command_plane_tool_text("workspace.ide.apply", "--ide-dir", ".idea")}'
            )
        return 0
    emit_line(f'plan: {build_command_plane_tool_text("env.doctor", "host-env")}')
    emit_line(
        _render_plan_command(
            build_command_plane_tool_text('workspace.mcp.sync-local-clients', '--check'),
            profile,
        )
    )
    if run_pycharm:
        emit_line(
            'plan: {}'.format(
                build_command_plane_tool_text(
                    'workspace.ide.apply',
                    '--ide-dir',
                    '.idea',
                    check_flag,
                )
            ).rstrip()
        )
    return 0


def _render_plan_command(command: str, profile: str) -> str:
    if profile:
        return f'plan: {command} --profile {profile}'
    return f'plan: {command}'


def _sync_mcp(
    root: Path,
    *,
    check: bool,
    profile: str,
    python_cmd: str,
    ensure_venv: bool,
) -> int:
    result = sync_repo_local_configs(
        root=root,
        check=check,
        profile=profile,
        python_cmd=python_cmd or 'python',
        ensure_venv_flag=ensure_venv,
    )
    return _emit_mcp_result(result, check=check)


def _emit_mcp_result(result: Dict[str, object], *, check: bool) -> int:
    error = str(result.get('error') or '').strip()
    if error:
        emit_line(error)
        return 1
    drifted_paths = _string_tuple(result.get('drifted_paths'))
    updated_paths = _string_tuple(result.get('updated_paths'))
    target_paths = _string_tuple(result.get('target_paths'))
    if drifted_paths:
        emit_line('Repo-local MCP configs are out of date:')
        for path in drifted_paths:
            emit_line(f'- {path}')
        return 1
    if updated_paths:
        for path in updated_paths:
            emit_line('Updated repo-local MCP config:', str(path))
        return 0
    label = 'Checked repo-local MCP config:' if check else 'Repo-local MCP config already aligned:'
    for path in target_paths:
        emit_line(label, str(path))
    return 0


def _string_tuple(value: object) -> Tuple[str, ...]:
    if not isinstance(value, (list, tuple)):
        return ()
    return tuple(str(item) for item in value if str(item or '').strip())


def _run_ide_phase(
    root: Path,
    *,
    check: bool,
    ide: str,
) -> int:
    mode = str(ide or '').strip().lower()
    if mode in _SKIP_IDE_MODES:
        emit_line('IDE workspace phase skipped.')
        return 0
    if mode in _VSCODE_IDE_MODES:
        emit_line('VS Code IDE phase has no PyCharm settings to sync.')
        return 0
    if mode not in _PYCHARM_IDE_MODES:
        emit_line(f'Unsupported IDE mode: {ide}')
        return 2

    return sync_ide_settings(root=root, check=check, ide_dir=_LOCAL_IDE_DIR)
