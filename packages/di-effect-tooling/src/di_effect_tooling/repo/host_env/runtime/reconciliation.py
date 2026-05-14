"""Reconcile the canonical host development environment.

Responsibility: detect, validate, and apply the tracked host-env contract.
Usage: import from host-env workflows; CLI binding lives in ``di_effect_tooling.repo.host_env.__main__``.
Boundary: local subprocess and filesystem operations only.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import shutil
from pathlib import Path
from typing import Optional
from typing import Tuple

from di_effect_core.runtime.fingerprints.filesystem import file_content_digest
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.repo.host_env.contract import HostEnvContract
from di_effect_tooling.repo.host_env.contract import load_host_env_contract
from di_effect_tooling.repo.host_env.runtime.interpreter import resolve_host_env_python_state
from di_effect_tooling.repo.host_env.runtime.locking import host_env_lock
from di_effect_tooling.repo.host_env.runtime.locking import resolve_host_env_sync_proof_path
from di_effect_tooling.repo.host_env.runtime.requirements_sync import (
    resolve_host_env_requirements_state,
)
from di_effect_tooling.repo.host_env.runtime.status import HostEnvStatus
from di_effect_tooling.repo.runtime.command_plane_registry.model.constants import (
    COMMAND_PLANE_PUBLIC_ENTRYPOINT,
)

# ============================================================================
# Types and Constants
# ============================================================================

_HOST_ENV_TOOL_ENV = 'DI_EFFECT_HOST_ENV_TOOL'

# ============================================================================
# Public API
# ============================================================================


def doctor_host_env(root: Optional[Path] = None, manager_override: str = '') -> HostEnvStatus:
    """Inspect the canonical host environment without mutating it."""
    contract = load_host_env_contract(root)
    with host_env_lock(contract):
        return _resolve_host_env_status(
            contract,
            manager_override=manager_override,
            ensure_env=False,
            require_requirements_sync=True,
            sync_requirements=False,
        )


def ensure_host_env_python(
    root: Optional[Path] = None, manager_override: str = ''
) -> HostEnvStatus:
    """Ensure the canonical env interpreter exists and locked requirements are synced."""
    contract = load_host_env_contract(root)
    with host_env_lock(contract):
        return _resolve_host_env_status(
            contract,
            manager_override=manager_override,
            ensure_env=True,
            require_requirements_sync=True,
            sync_requirements=True,
        )


def apply_host_env(root: Optional[Path] = None, manager_override: str = '') -> HostEnvStatus:
    """Ensure the canonical host environment exists and matches the tracked contract."""
    contract = load_host_env_contract(root)
    with host_env_lock(contract):
        return _resolve_host_env_status(
            contract,
            manager_override=manager_override,
            ensure_env=True,
            require_requirements_sync=True,
            sync_requirements=True,
        )


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_host_env_status(
    contract: HostEnvContract,
    *,
    manager_override: str,
    ensure_env: bool,
    require_requirements_sync: bool,
    sync_requirements: bool,
) -> HostEnvStatus:
    requirements_path, sync_proof_path, requirements_hash, issues = _resolve_host_env_preconditions(
        contract
    )
    if issues:
        return _build_host_env_status(
            contract=contract,
            manager='',
            python_path='',
            python_version='',
            requirements_path=requirements_path,
            requirements_synced=False,
            sync_proof_path=sync_proof_path,
            requirements_hash=requirements_hash,
            issues=issues,
        )
    manager, manager_issue = _resolve_host_env_manager_state(
        contract,
        manager_override=manager_override,
    )
    if manager_issue:
        return _build_host_env_status(
            contract=contract,
            manager='',
            python_path='',
            python_version='',
            requirements_path=requirements_path,
            requirements_synced=False,
            sync_proof_path=sync_proof_path,
            requirements_hash=requirements_hash,
            issues=(manager_issue,),
        )
    python_path, python_version, python_issues = resolve_host_env_python_state(
        contract,
        manager=manager,
        ensure_env=ensure_env,
    )
    if python_issues:
        return _build_host_env_status(
            contract=contract,
            manager=manager,
            python_path=python_path,
            python_version=python_version,
            requirements_path=requirements_path,
            requirements_synced=False,
            sync_proof_path=sync_proof_path,
            requirements_hash=requirements_hash,
            issues=python_issues,
        )
    requirements_synced, sync_issues = resolve_host_env_requirements_state(
        contract,
        python_path=python_path,
        python_version=python_version,
        requirements_hash=requirements_hash,
        sync_proof_path=sync_proof_path,
        sync_requirements=sync_requirements,
        require_requirements_sync=require_requirements_sync,
        python_fingerprint_helper=_python_fingerprint,
    )
    command_issues: Tuple[str, ...] = ()
    if requirements_synced and not sync_issues:
        command_issues = _resolve_host_env_command_issues(
            contract,
            ensure_command=sync_requirements,
        )
    return _build_host_env_status(
        contract=contract,
        manager=manager,
        python_path=python_path,
        python_version=python_version,
        requirements_path=requirements_path,
        requirements_synced=requirements_synced,
        sync_proof_path=sync_proof_path,
        requirements_hash=requirements_hash,
        issues=(*sync_issues, *command_issues),
    )


def _build_host_env_status(
    *,
    contract: HostEnvContract,
    manager: str,
    python_path: str,
    python_version: str,
    requirements_path: str,
    requirements_synced: bool,
    sync_proof_path: str,
    requirements_hash: str,
    issues: Tuple[str, ...],
) -> HostEnvStatus:
    command_path = _host_env_command_shim_path(contract)
    command_ready = _host_env_command_shim_matches(contract, command_path=command_path)
    return HostEnvStatus(
        contract=contract,
        manager=manager,
        ready=not issues,
        env_exists=bool(python_path),
        python_path=python_path,
        python_version=python_version,
        requirements_path=requirements_path,
        requirements_synced=requirements_synced,
        sync_proof_path=sync_proof_path,
        requirements_hash=requirements_hash,
        command_path=str(command_path),
        command_ready=command_ready,
        issues=issues,
    )


def _resolve_host_env_command_issues(
    contract: HostEnvContract,
    *,
    ensure_command: bool,
) -> Tuple[str, ...]:
    command_path = _host_env_command_shim_path(contract)
    if ensure_command:
        try:
            _write_host_env_command_shim(contract, command_path=command_path)
        except OSError as exc:
            return (f'Failed to write canonical host env command shim: {command_path}: {exc}',)
    if _host_env_command_shim_matches(contract, command_path=command_path):
        return ()
    return (
        'Canonical host env command shim is missing or stale: '
        f'{command_path}. Run `di-effect env apply` to refresh it.',
    )


def _host_env_command_shim_path(contract: HostEnvContract) -> Path:
    env_root = contract.manifest_path.parent / '.pixi' / 'envs' / contract.env_name
    if os.name == 'nt':
        return env_root / 'Scripts' / f'{COMMAND_PLANE_PUBLIC_ENTRYPOINT}.cmd'
    return env_root / 'bin' / COMMAND_PLANE_PUBLIC_ENTRYPOINT


def _host_env_command_shim_matches(
    contract: HostEnvContract,
    *,
    command_path: Path,
) -> bool:
    if not _host_env_root_command_path(contract).is_file():
        return False
    if not command_path.is_file():
        return False
    try:
        if read_text(command_path) != _render_host_env_command_shim(contract):
            return False
        if os.name != 'nt' and command_path.stat().st_mode & 0o111 == 0:
            return False
    except OSError:
        return False
    return True


def _write_host_env_command_shim(
    contract: HostEnvContract,
    *,
    command_path: Path,
) -> None:
    expected = _render_host_env_command_shim(contract)
    if command_path.is_file():
        try:
            if read_text(command_path) == expected and (
                os.name == 'nt' or command_path.stat().st_mode & 0o111 != 0
            ):
                return
        except OSError:
            pass
    write_text(command_path, expected, ensure_parent=True)
    if os.name != 'nt':
        command_path.chmod(0o755)


def _render_host_env_command_shim(contract: HostEnvContract) -> str:
    if os.name == 'nt':
        root = str(contract.root)
        return (
            '@echo off\r\n'
            f'set "DI_EFFECT_REPO_ROOT={root}"\r\n'
            f'"%DI_EFFECT_REPO_ROOT%\\{COMMAND_PLANE_PUBLIC_ENTRYPOINT}" %*\r\n'
        )
    root = _quote_posix_shell(str(contract.root))
    return (
        '#!/bin/sh\n'
        'set -eu\n'
        f'DI_EFFECT_REPO_ROOT={root}\n'
        'export DI_EFFECT_REPO_ROOT\n'
        f'exec "${{DI_EFFECT_REPO_ROOT}}/{COMMAND_PLANE_PUBLIC_ENTRYPOINT}" "$@"\n'
    )


def _host_env_root_command_path(contract: HostEnvContract) -> Path:
    return contract.root / COMMAND_PLANE_PUBLIC_ENTRYPOINT


def _resolve_host_env_preconditions(
    contract: HostEnvContract,
) -> Tuple[str, str, str, Tuple[str, ...]]:
    requirements_path = _resolve_requirements_path(contract)
    sync_proof_path = str(resolve_host_env_sync_proof_path(contract))
    requirements_hash = ''
    issues = list(_collect_contract_issues(contract, requirements_path=requirements_path))
    if requirements_path:
        try:
            requirements_hash = _hash_file(Path(requirements_path))
        except RuntimeError as exc:
            issues.append(str(exc))
    return requirements_path, sync_proof_path, requirements_hash, tuple(issues)


def _resolve_host_env_manager_state(
    contract: HostEnvContract,
    *,
    manager_override: str,
) -> Tuple[str, str]:
    try:
        return _resolve_host_env_manager(contract, override=manager_override), ''
    except RuntimeError as exc:
        return '', str(exc)


def _resolve_host_env_manager(contract: HostEnvContract, override: str = '') -> str:
    explicit = str(override or os.environ.get(_HOST_ENV_TOOL_ENV, '') or '').strip()
    if explicit:
        resolved = shutil.which(explicit)
        if not resolved:
            message = f'Requested host env manager is not available: {explicit}'
            raise RuntimeError(message)
        if _normalize_manager_identity(resolved) != _normalize_manager_identity(contract.manager):
            message = f'Requested host env manager violates the tracked contract: expected={contract.manager} actual={explicit}'
            raise RuntimeError(message)
        return resolved
    resolved = shutil.which(contract.manager)
    if resolved:
        return resolved
    message = f'Canonical host env manager is not available: {contract.manager}'
    raise RuntimeError(message)


def _collect_contract_issues(
    contract: HostEnvContract,
    *,
    requirements_path: str,
) -> Tuple[str, ...]:
    issues = []
    if not contract.manifest_path.is_file():
        issues.append(f'Tracked pixi manifest not found: {contract.manifest_path}')
    if not contract.lock_path.is_file():
        issues.append(f'Tracked pixi lockfile not found: {contract.lock_path}')
    for forbidden_path in contract.forbidden_local_env_paths:
        if forbidden_path.exists():
            issues.append(
                f'Remove deprecated repo-local env path and keep only the canonical pixi host env: {forbidden_path}'
            )
    if not requirements_path:
        issues.append(
            f'Required locked requirements group is missing: {contract.requirements_group}'
        )
    return tuple(issues)


def _resolve_requirements_path(contract: HostEnvContract) -> str:
    from di_effect_tooling.repo.requirements.runtime.installation import (
        resolve_requirements_path as _resolve_path,
    )

    try:
        return str(
            _resolve_path(
                root=contract.root,
                group=contract.requirements_group,
                require_lock=True,
            )
        )
    except (FileNotFoundError, KeyError):
        return ''


def _normalize_manager_identity(value: str) -> str:
    name = Path(str(value)).name.lower().strip()
    if name.endswith('.exe'):
        return name[:-4]
    return name


def _quote_posix_shell(value: str) -> str:
    if not value:
        return "''"
    safe_chars = set('abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._-/=:')
    if all(char in safe_chars for char in value):
        return value
    return "'" + value.replace("'", "'\\''") + "'"


def _hash_file(path: Path) -> str:
    digest = file_content_digest(path)
    if digest is None:
        message = f'Failed to read host env requirements file: {path}'
        raise RuntimeError(message)
    return digest


def _python_fingerprint(python_path: str) -> str:
    candidate = Path(python_path).expanduser()
    try:
        resolved = candidate.resolve(strict=True)
        stat = resolved.stat()
    except OSError as exc:
        message = f'Failed to fingerprint host env Python: {python_path}'
        raise RuntimeError(message) from exc
    return f'{resolved}:{stat.st_size}:{stat.st_mtime_ns}'
