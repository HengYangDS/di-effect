"""Host development environment locking.

Responsibility: coordinate cross-worktree access to the host environment.
Usage: import from env_management or other mutating host env flows.
Boundary: local filesystem locks only.
"""

# ============================================================================
# Imports
# ============================================================================

import hashlib
import os
import sys
import time
from contextlib import contextmanager
from contextlib import suppress
from pathlib import Path
from typing import Generator
from typing import Set

from di_effect_tooling.repo.env_contract import HostEnvContract
from di_effect_tooling.repo.root import resolve_primary_checkout_root

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'host_env_lock',
    'resolve_host_env_sync_proof_path',
]

# ============================================================================
# Types and Constants
# ============================================================================

_HOST_ENV_LOCK_TIMEOUT_SECONDS = 600.0
_HOST_ENV_LOCK_STALE_SECONDS = 1800.0
_ACTIVE_HOST_ENV_LOCKS: Set[str] = set()

# ============================================================================
# Public API
# ============================================================================


@contextmanager
def host_env_lock(contract: HostEnvContract) -> Generator[None, None, None]:
    """Serialize shared host-env reads and writes across local worktrees.

    Args:
        contract (HostEnvContract): The host environment contract.

    Yields:
        None: When the lock is successfully acquired.

    Raises:
        Exception: When the lock acquisition fails or times out.
        RuntimeError: When internal state is inconsistent.
    """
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
                with suppress(OSError):
                    lock_path.unlink()
                continue
            if time.time() > deadline:
                message = 'Timed out waiting for host env lock: {0}'.format(lock_path)
                raise RuntimeError(message) from None
            time.sleep(0.2)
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


def resolve_host_env_sync_proof_path(contract: HostEnvContract) -> Path:
    """Return the shared requirements-sync proof path for one host env.

    Args:
        contract (HostEnvContract): The host environment contract.

    Returns:
        Path: The absolute proof file path.
    """
    repo_key = _host_env_repo_key(contract)
    return (
        _host_env_state_root()
        / repo_key
        / contract.env_name
        / '{0}.json'.format(contract.requirements_group)
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _host_env_lock_path(contract: HostEnvContract) -> Path:
    """Return the shared host-env lock path for the contract.

    Args:
        contract (HostEnvContract): The host environment contract.

    Returns:
        Path: The absolute lock file path.
    """
    return _host_env_lock_root() / '{0}.lock'.format(contract.env_name)


def _host_env_lock_root() -> Path:
    """Return the cross-worktree lock root for host-env mutations.

    Returns:
        Path: The absolute lock root directory path.
    """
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


def _host_env_state_root() -> Path:
    """Return the cross-worktree state root for shared host-env proof artifacts.

    Returns:
        Path: The absolute state root directory path.
    """
    if os.name == 'nt':
        appdata = str(os.environ.get('LOCALAPPDATA') or os.environ.get('APPDATA') or '').strip()
        if appdata:
            return Path(appdata).expanduser().resolve() / 'di-effect' / 'state' / 'host-env'

    xdg_state = str(os.environ.get('XDG_STATE_HOME') or '').strip()
    if xdg_state:
        return Path(xdg_state).expanduser().resolve() / 'di-effect' / 'host-env'

    is_darwin = sys.platform == 'darwin'
    if is_darwin:
        return Path.home().resolve() / 'Library' / 'Application Support' / 'di-effect' / 'host-env'

    return Path.home().resolve() / '.local' / 'state' / 'di-effect' / 'host-env'


def _host_env_repo_key(contract: HostEnvContract) -> str:
    """Return one stable namespace key shared by linked worktrees of the same checkout family.

    Args:
        contract (HostEnvContract): The host environment contract.

    Returns:
        str: The stable hexadecimal repo key.
    """
    primary_root = resolve_primary_checkout_root(contract.root)
    normalized_root = os.path.normcase(str(primary_root))
    return hashlib.sha256(normalized_root.encode('utf-8')).hexdigest()[:16]


def _lock_is_stale(path: Path) -> bool:
    """Return whether the lock file is older than the stale threshold.

    Args:
        path (Path): Path to the lock file.

    Returns:
        bool: True when the lock is considered stale.
    """
    try:
        age = time.time() - path.stat().st_mtime
    except OSError:
        return False
    return age > _HOST_ENV_LOCK_STALE_SECONDS
