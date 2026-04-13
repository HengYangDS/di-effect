"""Host development environment status reporting.

Responsibility: define the host environment status payload and reporting logic.
Usage: import from env_management or CLI bootstrap flows.
Boundary: data structures and reporting only.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from typing import NamedTuple
from typing import Tuple

from di_effect_tooling.repo.env_contract import HostEnvContract

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'HostEnvStatus',
    'emit_host_env_status',
]

# ============================================================================
# Public API
# ============================================================================


class HostEnvStatus(NamedTuple):
    """Resolved status for the canonical host environment.

    Attributes:
        contract (HostEnvContract): The host environment contract.
        manager (str): The active environment manager tool.
        ready (bool): Whether the environment is ready for use.
        env_exists (bool): Whether the environment exists on disk.
        python_path (str): Path to the host Python interpreter.
        python_version (str): Version of the host Python interpreter.
        requirements_path (str): Path to the locked requirements file.
        requirements_synced (bool): Whether requirements are converged.
        sync_proof_path (str): Path to the sync proof file.
        requirements_hash (str): Hash of the requirements file.
        issues (Tuple[str, ...]): Diagnostic issues found during inspection.
    """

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
    issues: Tuple[str, ...]


def emit_host_env_status(status: HostEnvStatus) -> int:
    """Emit one human-readable host environment status report.

    Args:
        status (HostEnvStatus): The status payload to report.

    Returns:
        int: The return code (0 for success, 1 for issues).
    """
    lines = [
        'manager={0}'.format(status.manager or '-'),
        'env_name={0}'.format(status.contract.env_name),
        'python_expected={0}'.format(status.contract.python_version),
        'python_actual={0}'.format(status.python_version or '-'),
        'python_path={0}'.format(status.python_path or '-'),
        'requirements={0}'.format(status.requirements_path or '-'),
        'requirements_hash={0}'.format(status.requirements_hash or '-'),
        'requirements_status={0}'.format('ready' if status.requirements_synced else 'not-ready'),
        'requirements_proof={0}'.format(status.sync_proof_path or '-'),
        'status={0}'.format('ready' if status.ready else 'not-ready'),
    ]
    for line in lines:
        sys.stdout.write(line + '\n')
    if status.issues:
        for issue in status.issues:
            sys.stderr.write(issue + '\n')
        return 1
    return 0
