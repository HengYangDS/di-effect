"""Manage the single canonical host development environment.

Responsibility: detect, validate, and apply the tracked host env contract.
Usage: run before IDE/MCP/bootstrap commands so every worktree shares one host baseline.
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

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.env_contract import HostEnvContract
from di_effect_tooling.repo.env_contract import load_host_env_contract
from di_effect_tooling.repo.env_contract import normalize_python_minor
from di_effect_tooling.repo.env_interpreter import resolve_host_env_python_state
from di_effect_tooling.repo.env_interpreter import run_checked
from di_effect_tooling.repo.env_lock import host_env_lock
from di_effect_tooling.repo.env_lock import resolve_host_env_sync_proof_path
from di_effect_tooling.repo.env_requirements import resolve_host_env_requirements_state
from di_effect_tooling.repo.env_status import HostEnvStatus
from di_effect_tooling.repo.env_status import emit_host_env_status

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'apply',
    'apply_host_env',
    'doctor',
    'doctor_host_env',
    'ensure_host_env_python',
    'main',
    'python',
]

# ============================================================================
# Types and Constants
# ============================================================================

_HOST_ENV_TOOL_ENV = 'DI_EFFECT_HOST_ENV_TOOL'

app = typer.Typer(help='Manage the canonical host development environment.', add_completion=False)

# ============================================================================
# Public API
# ============================================================================


@app.command()
def apply(
    ctx: typer.Context,
    repo_root: str = typer.Option('', '--repo-root', help='Repository root override.'),
    manager: str = typer.Option('', '--manager', help='Explicit host env manager override.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Create or reconcile the canonical host environment.

    Args:
        ctx (typer.Context): The Typer context.
        repo_root (str): Optional repository root override.
        manager (str): Optional explicit manager tool name.
        config_path (Optional[str]): Path to the tool config file.
        config_section (Optional[str]): Config section name.
        log_json (bool): Whether to emit logs in JSON format.

    Returns:
        int: The return code.
    """
    args = prepare_cli_args(
        ctx,
        repo_root=repo_root,
        manager=manager,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    status = apply_host_env(_cli_root(args.repo_root), manager_override=args.manager)
    return emit_host_env_status(status)


@app.command()
def doctor(
    ctx: typer.Context,
    repo_root: str = typer.Option('', '--repo-root', help='Repository root override.'),
    manager: str = typer.Option('', '--manager', help='Explicit host env manager override.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Check the canonical host environment without mutating it.

    Args:
        ctx (typer.Context): The Typer context.
        repo_root (str): Optional repository root override.
        manager (str): Optional explicit manager tool name.
        config_path (Optional[str]): Path to the tool config file.
        config_section (Optional[str]): Config section name.
        log_json (bool): Whether to emit logs in JSON format.

    Returns:
        int: The return code.
    """
    args = prepare_cli_args(
        ctx,
        repo_root=repo_root,
        manager=manager,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    status = doctor_host_env(_cli_root(args.repo_root), manager_override=args.manager)
    return emit_host_env_status(status)


@app.command()
def python(
    ctx: typer.Context,
    repo_root: str = typer.Option('', '--repo-root', help='Repository root override.'),
    manager: str = typer.Option('', '--manager', help='Explicit host env manager override.'),
    ensure: bool = typer.Option(
        False,
        '--ensure',
        help='Ensure the canonical env interpreter exists before printing the path.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Print the canonical host-environment Python path.

    Args:
        ctx (typer.Context): The Typer context.
        repo_root (str): Optional repository root override.
        manager (str): Optional explicit manager tool name.
        ensure (bool): Whether to ensure the environment exists.
        config_path (Optional[str]): Path to the tool config file.
        config_section (Optional[str]): Config section name.
        log_json (bool): Whether to emit logs in JSON format.

    Returns:
        int: The return code.
    """
    args = prepare_cli_args(
        ctx,
        repo_root=repo_root,
        manager=manager,
        ensure=ensure,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    root = _cli_root(args.repo_root)
    status = (
        ensure_host_env_python(root, manager_override=args.manager)
        if args.ensure
        else doctor_host_env(root, manager_override=args.manager)
    )
    if not status.ready:
        return emit_host_env_status(status)
    import sys

    sys.stdout.write('{0}\n'.format(status.python_path))
    return 0


def doctor_host_env(root: Optional[Path] = None, manager_override: str = '') -> HostEnvStatus:
    """Inspect the canonical host environment without mutating it.

    Args:
        root (Optional[Path]): Optional repository root override.
        manager_override (str): Optional explicit manager tool name.

    Returns:
        HostEnvStatus: The resolved environment status.
    """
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
    """Ensure the canonical env interpreter exists without replaying requirements sync.

    Args:
        root (Optional[Path]): Optional repository root override.
        manager_override (str): Optional explicit manager tool name.

    Returns:
        HostEnvStatus: The resolved environment status.
    """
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
    """Ensure the canonical host environment exists and matches the tracked contract.

    Args:
        root (Optional[Path]): Optional repository root override.
        manager_override (str): Optional explicit manager tool name.

    Returns:
        HostEnvStatus: The resolved environment status.
    """
    contract = load_host_env_contract(root)
    with host_env_lock(contract):
        return _resolve_host_env_status(
            contract,
            manager_override=manager_override,
            ensure_env=True,
            require_requirements_sync=True,
            sync_requirements=True,
        )


def main() -> int:
    """CLI entrypoint.

    Returns:
        int: The return code.
    """
    return run_app(app)


# ============================================================================
# Private Helpers
# ============================================================================


def _cli_root(repo_root: str) -> Path:
    """Resolve the effective CLI repo root.

    Args:
        repo_root (str): Optional repository root string.

    Returns:
        Path: The resolved absolute repository root.
    """
    from di_effect_tooling.repo.env_contract import resolve_repo_root as _resolve_repo_root

    if repo_root:
        return _resolve_repo_root(Path(repo_root).expanduser())
    return _resolve_repo_root()


def _resolve_host_env_status(
    contract: HostEnvContract,
    *,
    manager_override: str,
    ensure_env: bool,
    require_requirements_sync: bool,
    sync_requirements: bool,
) -> HostEnvStatus:
    """Resolve one canonical host-env status, optionally ensuring env state first.

    Args:
        contract (HostEnvContract): The host environment contract.
        manager_override (str): Optional explicit manager tool name.
        ensure_env (bool): Whether to ensure the environment exists.
        require_requirements_sync (bool): Whether requirements sync is required.
        sync_requirements (bool): Whether to sync requirements if needed.

    Returns:
        HostEnvStatus: The resolved environment status.
    """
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
        run_checked_helper=run_checked,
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
    """Build one canonical host-env status payload.

    Args:
        contract (HostEnvContract): The host environment contract.
        manager (str): The active environment manager tool.
        python_path (str): Path to the host Python interpreter.
        python_version (str): Version of the host Python interpreter.
        requirements_path (str): Path to the locked requirements file.
        requirements_synced (bool): Whether requirements are converged.
        sync_proof_path (str): Path to the sync proof file.
        requirements_hash (str): Hash of the requirements file.
        issues (Tuple[str, ...]): Diagnostic issues found during inspection.

    Returns:
        HostEnvStatus: The built status payload.
    """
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
    """Resolve static requirements metadata and contract issues.

    Args:
        contract (HostEnvContract): The host environment contract.

    Returns:
        Tuple[str, str, str, Tuple[str, ...]]: The requirements path, sync proof path, hash, and issues.
    """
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
    """Resolve the active host-env manager or return one diagnostic issue.

    Args:
        contract (HostEnvContract): The host environment contract.
        manager_override (str): Optional explicit manager tool name.

    Returns:
        Tuple[str, str]: The manager name and any diagnostic issue.
    """
    try:
        return _resolve_host_env_manager(contract, override=manager_override), ''
    except RuntimeError as exc:
        return '', str(exc)


def _resolve_host_env_manager(contract: HostEnvContract, override: str = '') -> str:
    """Resolve the active conda-compatible tool for the host environment.

    Args:
        contract (HostEnvContract): The host environment contract.
        override (str): Optional explicit manager tool name.

    Returns:
        str: The resolved manager tool path or command name.

    Raises:
        RuntimeError: When no supported manager is found or the override is missing.
    """
    explicit = str(override or os.environ.get(_HOST_ENV_TOOL_ENV, '') or '').strip()
    if explicit:
        if shutil.which(explicit):
            return explicit
        message = 'Requested host env manager is not available: {0}'.format(explicit)
        raise RuntimeError(message)
    for candidate in contract.manager_candidates:
        if shutil.which(candidate):
            return candidate
    message = 'No supported host env manager found. Tried: {0}'.format(
        ', '.join(contract.manager_candidates)
    )
    raise RuntimeError(message)


def _collect_contract_issues(
    contract: HostEnvContract,
    *,
    requirements_path: str,
) -> Tuple[str, ...]:
    """Return contract drift issues for the canonical host environment.

    Args:
        contract (HostEnvContract): The host environment contract.
        requirements_path (str): Path to the locked requirements file.

    Returns:
        Tuple[str, ...]: The collection of contract drift issues.
    """
    from di_effect_tooling.repo.env_contract import load_conda_environment_baseline

    issues = []
    try:
        baseline = load_conda_environment_baseline(contract)
    except RuntimeError as exc:
        issues.append(str(exc))
    else:
        if baseline.name != contract.env_name:
            issues.append(
                'Conda environment name drifted from host env contract: expected={0} actual={1}'.format(
                    contract.env_name,
                    baseline.name,
                )
            )
        if normalize_python_minor(baseline.python_version) != normalize_python_minor(
            contract.python_version
        ):
            issues.append(
                'Conda environment Python drifted from host env contract: expected={0} actual={1}'.format(
                    contract.python_version,
                    baseline.python_version,
                )
            )
    for forbidden_path in contract.forbidden_local_env_paths:
        if forbidden_path.exists():
            issues.append(
                'Remove deprecated repo-local env path and keep only the canonical host env: {0}'.format(
                    forbidden_path
                )
            )
    if not requirements_path:
        issues.append(
            'Required locked requirements group is missing: {0}'.format(contract.requirements_group)
        )
    return tuple(issues)


def _resolve_requirements_path(contract: HostEnvContract) -> str:
    """Return the locked requirements path for the host environment, if available.

    Args:
        contract (HostEnvContract): The host environment contract.

    Returns:
        str: The resolved absolute requirements path, or an empty string.
    """
    from di_effect_tooling.repo.requirements_management import (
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


def _hash_file(path: Path) -> str:
    """Return one SHA-256 digest for a file.

    Args:
        path (Path): Path to the file to hash.

    Returns:
        str: The hexadecimal digest.

    Raises:
        RuntimeError: When the file cannot be read.
    """
    import hashlib

    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError as exc:
        message = 'Failed to read host env requirements file: {0}'.format(path)
        raise RuntimeError(message) from exc


def _python_fingerprint(python_path: str) -> str:
    """Return one stable fingerprint for the resolved host-env interpreter.

    Args:
        python_path (str): Path to the host Python interpreter.

    Returns:
        str: The stable fingerprint string.

    Raises:
        RuntimeError: When the interpreter path cannot be resolved or stated.
    """
    candidate = Path(python_path).expanduser()
    try:
        resolved = candidate.resolve(strict=True)
        stat = resolved.stat()
    except OSError as exc:
        message = 'Failed to fingerprint host env Python: {0}'.format(python_path)
        raise RuntimeError(message) from exc
    return '{0}:{1}:{2}'.format(resolved, stat.st_size, stat.st_mtime_ns)
