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
from di_effect_tooling.repo.host_env.contract import HostEnvContract
from di_effect_tooling.repo.host_env.contract import load_host_env_contract
from di_effect_tooling.repo.host_env.runtime.interpreter import resolve_host_env_python_state
from di_effect_tooling.repo.host_env.runtime.locking import host_env_lock
from di_effect_tooling.repo.host_env.runtime.locking import resolve_host_env_sync_proof_path
from di_effect_tooling.repo.host_env.runtime.requirements_sync import (
    resolve_host_env_requirements_state,
)
from di_effect_tooling.repo.host_env.runtime.status import HostEnvStatus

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
    """Ensure the canonical env interpreter exists without replaying requirements sync."""
    contract = load_host_env_contract(root)
    with host_env_lock(contract):
        return _resolve_host_env_status(
            contract,
            manager_override=manager_override,
            ensure_env=True,
            require_requirements_sync=False,
            sync_requirements=False,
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
    return _build_host_env_status(
        contract=contract,
        manager=manager,
        python_path=python_path,
        python_version=python_version,
        requirements_path=requirements_path,
        requirements_synced=requirements_synced,
        sync_proof_path=sync_proof_path,
        requirements_hash=requirements_hash,
        issues=sync_issues,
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
        issues=issues,
    )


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
    """Resolve the active single-authority tool for the host environment."""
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


def _hash_file(path: Path) -> str:
    """Return one SHA-256 digest for a file."""
    digest = file_content_digest(path)
    if digest is None:
        message = f'Failed to read host env requirements file: {path}'
        raise RuntimeError(message)
    return digest


def _python_fingerprint(python_path: str) -> str:
    """Return one stable fingerprint for the resolved host-env interpreter."""
    candidate = Path(python_path).expanduser()
    try:
        resolved = candidate.resolve(strict=True)
        stat = resolved.stat()
    except OSError as exc:
        message = f'Failed to fingerprint host env Python: {python_path}'
        raise RuntimeError(message) from exc
    return f'{resolved}:{stat.st_size}:{stat.st_mtime_ns}'
