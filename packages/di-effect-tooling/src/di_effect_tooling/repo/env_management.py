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
import subprocess
import time
from contextlib import contextmanager
from contextlib import suppress
from pathlib import Path
from typing import NamedTuple
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_tooling.repo.env_contract import HostEnvContract
from di_effect_tooling.repo.env_contract import load_conda_environment_baseline
from di_effect_tooling.repo.env_contract import load_host_env_contract
from di_effect_tooling.repo.env_contract import normalize_python_minor
from di_effect_tooling.repo.env_contract import resolve_repo_root

# ============================================================================
# Types and Constants
# ============================================================================

_HOST_ENV_TOOL_ENV = 'DI_EFFECT_HOST_ENV_TOOL'
_HOST_ENV_LOCK_TIMEOUT_SECONDS = 600.0
_HOST_ENV_LOCK_POLL_SECONDS = 0.2
_HOST_ENV_LOCK_STALE_SECONDS = 1800.0
_ACTIVE_HOST_ENV_LOCKS = set()

# ============================================================================
# Public API
# ============================================================================


class HostEnvStatus(NamedTuple):
    """Resolved status for the canonical host environment."""

    contract: HostEnvContract
    manager: str
    ready: bool
    env_exists: bool
    python_path: str
    python_version: str
    requirements_path: str
    issues: Tuple[str, ...]


def doctor_host_env(root: Optional[Path] = None, manager_override: str = '') -> HostEnvStatus:
    """Inspect the canonical host environment without mutating it."""
    contract = load_host_env_contract(root)
    with _host_env_lock(contract):
        requirements_path = _resolve_requirements_path(contract)
        issues = list(_collect_contract_issues(contract, requirements_path=requirements_path))
        manager = ''
        python_path = ''
        python_version = ''
        env_exists = False
        try:
            manager = _resolve_host_env_manager(contract, override=manager_override)
        except RuntimeError as exc:
            issues.append(str(exc))
        if manager:
            python_path = _query_env_python_path(contract, manager)
            env_exists = bool(python_path)
            if not env_exists:
                issues.append(
                    'Canonical host env is missing: {0} (manager={1})'.format(
                        contract.env_name,
                        manager,
                    )
                )
            else:
                python_version = _query_python_version(python_path)
                if normalize_python_minor(python_version) != normalize_python_minor(
                    contract.python_version
                ):
                    issues.append(
                        'Canonical host env Python drifted: expected={0} actual={1}'.format(
                            contract.python_version,
                            python_version,
                        )
                    )
        return HostEnvStatus(
            contract=contract,
            manager=manager,
            ready=not issues,
            env_exists=env_exists,
            python_path=python_path,
            python_version=python_version,
            requirements_path=requirements_path,
            issues=tuple(issues),
        )


def apply_host_env(root: Optional[Path] = None, manager_override: str = '') -> HostEnvStatus:
    """Ensure the canonical host environment exists and matches the tracked contract."""
    contract = load_host_env_contract(root)
    with _host_env_lock(contract):
        requirements_path = _resolve_requirements_path(contract)
        preflight_issues = list(
            _collect_contract_issues(contract, requirements_path=requirements_path)
        )
        if preflight_issues:
            return HostEnvStatus(
                contract=contract,
                manager='',
                ready=False,
                env_exists=False,
                python_path='',
                python_version='',
                requirements_path=requirements_path,
                issues=tuple(preflight_issues),
            )
        manager = _resolve_host_env_manager(contract, override=manager_override)
        python_path = _query_env_python_path(contract, manager)
        if not python_path:
            _run_checked(
                [
                    manager,
                    'env',
                    'create',
                    '--yes',
                    '--name',
                    contract.env_name,
                    '--file',
                    str(contract.environment_file),
                ],
                cwd=contract.root,
            )
            python_path = _query_env_python_path(contract, manager)
        if not python_path:
            return HostEnvStatus(
                contract=contract,
                manager=manager,
                ready=False,
                env_exists=False,
                python_path='',
                python_version='',
                requirements_path=requirements_path,
                issues=(
                    'Unable to resolve canonical host env Python after create/apply: {0}'.format(
                        contract.env_name
                    ),
                ),
            )
        python_version = _query_python_version(python_path)
        if normalize_python_minor(python_version) != normalize_python_minor(
            contract.python_version
        ):
            _run_checked(
                [
                    manager,
                    'install',
                    '--yes',
                    '--name',
                    contract.env_name,
                    'pip',
                    'python={0}'.format(contract.python_version),
                ],
                cwd=contract.root,
            )
            python_path = _query_env_python_path(contract, manager)
            python_version = _query_python_version(python_path)
        _run_checked(
            [
                python_path,
                '-m',
                'scripts.env.install_requirements',
                '--group',
                contract.requirements_group,
                '--require-lock',
                '--python',
                python_path,
            ],
            cwd=contract.root,
        )
        return doctor_host_env(contract.root, manager_override=manager)


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_host_env_manager(contract: HostEnvContract, override: str = '') -> str:
    """Resolve the active conda-compatible tool for the host environment."""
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
    """Return contract drift issues for the canonical host environment."""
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


def _host_env_lock_path(contract: HostEnvContract) -> Path:
    """Return the shared host-env lock path for the contract."""
    return _host_env_lock_root() / '{0}.lock'.format(contract.env_name)


def _host_env_lock_root() -> Path:
    """Return the cross-worktree lock root for host-env mutations."""
    if os.name == 'nt':
        appdata = str(os.environ.get('LOCALAPPDATA') or os.environ.get('APPDATA') or '').strip()
        if appdata:
            return Path(appdata).expanduser().resolve() / 'di-effect' / 'locks' / 'host-env'
    xdg_state = str(os.environ.get('XDG_STATE_HOME') or '').strip()
    if xdg_state:
        return Path(xdg_state).expanduser().resolve() / 'di-effect' / 'locks' / 'host-env'
    xdg_cache = str(os.environ.get('XDG_CACHE_HOME') or '').strip()
    if xdg_cache:
        return Path(xdg_cache).expanduser().resolve() / 'di-effect' / 'locks' / 'host-env'
    return Path.home().resolve() / '.cache' / 'di-effect' / 'locks' / 'host-env'


def _lock_is_stale(path: Path) -> bool:
    """Return whether the lock file is older than the stale threshold."""
    try:
        age = time.time() - path.stat().st_mtime
    except OSError:
        return False
    return age > _HOST_ENV_LOCK_STALE_SECONDS


@contextmanager
def _host_env_lock(contract: HostEnvContract):
    """Serialize shared host-env reads and writes across local worktrees."""
    lock_path = _host_env_lock_path(contract)
    lock_key = str(lock_path)
    if lock_key in _ACTIVE_HOST_ENV_LOCKS:
        yield
        return
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    deadline = time.time() + _HOST_ENV_LOCK_TIMEOUT_SECONDS
    while True:
        try:
            fd = os.open(str(lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            if _lock_is_stale(lock_path):
                with suppress(FileNotFoundError):
                    lock_path.unlink()
                continue
            if time.time() >= deadline:
                message = 'Timed out waiting for canonical host env lock: {0}'.format(lock_path)
                raise RuntimeError(message) from None
            time.sleep(_HOST_ENV_LOCK_POLL_SECONDS)
            continue
        try:
            payload = 'pid={0}\nstarted_at={1}\n'.format(os.getpid(), int(time.time()))
            os.write(fd, payload.encode('utf-8'))
        except Exception:
            try:
                os.close(fd)
            finally:
                with suppress(OSError):
                    lock_path.unlink()
            raise
        else:
            os.close(fd)
        break
    _ACTIVE_HOST_ENV_LOCKS.add(lock_key)
    try:
        yield
    finally:
        _ACTIVE_HOST_ENV_LOCKS.discard(lock_key)
        with suppress(FileNotFoundError):
            lock_path.unlink()


def _resolve_requirements_path(contract: HostEnvContract) -> str:
    """Return the locked requirements path for the host environment, if available."""
    # We use a late import to avoid circular dependencies if install_requirements moves
    from scripts.env import install_requirements

    try:
        return str(
            install_requirements._resolve_requirements_path(  # noqa: SLF001
                root=contract.root,
                group=contract.requirements_group,
                require_lock=True,
            )
        )
    except (FileNotFoundError, KeyError):
        return ''


def _query_env_python_path(contract: HostEnvContract, manager: str) -> str:
    """Return the canonical environment Python path when the env exists."""
    result = subprocess.run(
        [
            manager,
            'run',
            '--name',
            contract.env_name,
            'python',
            '-c',
            'import sys; print(sys.executable)',
        ],
        cwd=str(contract.root),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True,
        check=False,
    )
    if result.returncode != 0:
        return ''
    return str(result.stdout or '').strip().splitlines()[-1].strip() if result.stdout else ''


def _query_python_version(python_path: str) -> str:
    """Return the interpreter version string for one Python executable."""
    result = subprocess.run(
        [python_path, '-c', 'import sys; print(sys.version.split()[0])'],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True,
        check=False,
    )
    if result.returncode != 0:
        message = 'Failed to query Python version: {0}'.format(python_path)
        raise RuntimeError(message)
    return str(result.stdout or '').strip()


def _run_checked(command: Sequence[str], *, cwd: Path) -> None:
    """Run one command and raise when it fails."""
    completed = subprocess.run(
        [str(part) for part in command],
        cwd=str(cwd),
        check=False,
    )
    if completed.returncode != 0:
        message = 'Host env command failed ({0}): {1}'.format(
            completed.returncode,
            _shell_join(command),
        )
        raise RuntimeError(message)


def _shell_join(parts: Sequence[str]) -> str:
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
