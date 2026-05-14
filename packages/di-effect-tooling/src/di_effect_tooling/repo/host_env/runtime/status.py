"""Host development environment status reporting.

Responsibility: define the host environment status payload and reporting logic.
Usage: import from host-env reconciliation or CLI bootstrap flows.
Boundary: data structures and reporting only.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.repo.host_env.contract import HostEnvContract

# ============================================================================
# Public API
# ============================================================================


@frozen
class HostEnvStatus:
    """Resolved status for the canonical host environment."""

    contract: HostEnvContract
    manager: str
    ready: bool
    env_exists: bool
    python_path: str
    python_version: str
    requirements_path: str
    requirements_synced: bool
    sync_proof_path: str
    requirements_hash: str
    command_path: str
    command_ready: bool
    issues: Tuple[str, ...]


def emit_host_env_status(status: HostEnvStatus) -> int:
    """Emit one human-readable host environment status report."""
    lines = [
        'manager={}'.format(status.manager or '-'),
        f'env_name={status.contract.env_name}',
        f'python_expected={status.contract.python_version}',
        'python_actual={}'.format(status.python_version or '-'),
        'python_path={}'.format(status.python_path or '-'),
        'requirements={}'.format(status.requirements_path or '-'),
        'requirements_hash={}'.format(status.requirements_hash or '-'),
        'requirements_status={}'.format('ready' if status.requirements_synced else 'not-ready'),
        'requirements_proof={}'.format(status.sync_proof_path or '-'),
        'command_path={}'.format(status.command_path or '-'),
        'command_status={}'.format('ready' if status.command_ready else 'not-ready'),
        'status={}'.format('ready' if status.ready else 'not-ready'),
    ]
    for line in lines:
        sys.stdout.write(line + '\n')
    if status.issues:
        for issue in status.issues:
            sys.stderr.write(issue + '\n')
        return 1
    return 0
