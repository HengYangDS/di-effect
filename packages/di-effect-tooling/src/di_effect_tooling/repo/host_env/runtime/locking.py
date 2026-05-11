"""Host development environment locking.

Responsibility: coordinate access to the host environment materialized for one worktree.
Usage: import from host-env reconciliation or other mutating host-env flows.
Boundary: local filesystem locks only.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import time
from contextlib import contextmanager
from contextlib import suppress
from pathlib import Path
from typing import Generator
from typing import Set

from di_effect_tooling.repo.host_env.contract import HostEnvContract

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
    """Serialize host-env reads and writes inside one worktree."""
    lock_path = _host_env_lock_path(contract)
    lock_key = str(lock_path)
    if lock_key in _ACTIVE_HOST_ENV_LOCKS:
        yield
        return
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    deadline = time.time() + _HOST_ENV_LOCK_TIMEOUT_SECONDS
    while True:
        fd = None
        try:
            fd = os.open(str(lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            if _lock_is_stale(lock_path):
                with suppress(OSError):
                    lock_path.unlink()
                continue
            if time.time() > deadline:
                message = f'Timed out waiting for host env lock: {lock_path}'
                raise RuntimeError(message) from None
            time.sleep(0.2)
            continue
        except OSError:
            if fd is not None:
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
    """Return the local requirements-sync proof path for one host env."""
    return (
        contract.manifest_path.parent
        / '.pixi'
        / 'host_env'
        / 'proofs'
        / contract.env_name
        / f'{contract.requirements_group}.json'
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _host_env_lock_path(contract: HostEnvContract) -> Path:
    return (
        contract.manifest_path.parent / '.pixi' / 'host_env' / 'locks' / f'{contract.env_name}.lock'
    )


def _lock_is_stale(path: Path) -> bool:
    try:
        age = time.time() - path.stat().st_mtime
    except OSError:
        return False
    return age > _HOST_ENV_LOCK_STALE_SECONDS
