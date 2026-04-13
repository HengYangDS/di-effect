"""Host development environment requirements management.

Responsibility: detect and synchronize the tracked locked requirements into the host env.
Usage: import from env_management or CLI bootstrap flows.
Boundary: requirements synchronization and proof management only.
"""

# ============================================================================
# Imports
# ============================================================================

import time
from pathlib import Path
from typing import Callable
from typing import Tuple

from di_effect_stdlib.config.loaders.files import load_optional_json_mapping
from di_effect_stdlib.config.loaders.files import write_json_mapping
from di_effect_tooling.repo.env_contract import HostEnvContract
from di_effect_tooling.repo.env_contract import normalize_python_minor
from di_effect_tooling.repo.env_lock import resolve_host_env_sync_proof_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'resolve_host_env_requirements_state',
]

# ============================================================================
# Types and Constants
# ============================================================================

_HOST_ENV_SYNC_PROOF_SCHEMA_VERSION = 1

# ============================================================================
# Public API
# ============================================================================


def resolve_host_env_requirements_state(
    contract: HostEnvContract,
    *,
    python_path: str,
    python_version: str,
    requirements_hash: str,
    sync_proof_path: str,
    sync_requirements: bool,
    require_requirements_sync: bool,
    python_fingerprint_helper: Callable[[str], str],
    run_checked_helper: Callable[..., None],
) -> Tuple[bool, Tuple[str, ...]]:
    """Resolve requirements-sync state for the canonical host env.

    Args:
        contract (HostEnvContract): The host environment contract.
        python_path (str): Path to the host Python interpreter.
        python_version (str): Version of the host Python interpreter.
        requirements_hash (str): Hash of the requirements file.
        sync_proof_path (str): Path to the sync proof file.
        sync_requirements (bool): Whether to sync requirements if needed.
        require_requirements_sync (bool): Whether sync is required for success.
        python_fingerprint_helper (Callable[[str], str]): Helper to compute Python fingerprint.
        run_checked_helper (Callable[..., None]): Helper to run checked commands.

    Returns:
        Tuple[bool, Tuple[str, ...]]: The sync success flag and issues.
    """
    if sync_requirements:
        _sync_host_env_requirements(contract, python_path, run_checked_helper=run_checked_helper)
        _write_host_env_sync_proof(
            contract,
            python_path=python_path,
            python_version=python_version,
            requirements_hash=requirements_hash,
            python_fingerprint_helper=python_fingerprint_helper,
        )
    issues = []
    try:
        requirements_synced = _host_env_sync_proof_matches(
            contract,
            python_path=python_path,
            python_version=python_version,
            requirements_hash=requirements_hash,
            python_fingerprint_helper=python_fingerprint_helper,
        )
    except RuntimeError as exc:
        issues.append(str(exc))
        requirements_synced = False
    if require_requirements_sync and not requirements_synced:
        issues.append(
            'Canonical host env requirements are not converged for the current lock/interpreter. '
            'Run `python -m scripts.env.manage_host_env apply` to refresh {0}.'.format(
                sync_proof_path
            )
        )
    return requirements_synced, tuple(issues)


# ============================================================================
# Private Helpers
# ============================================================================


def _sync_host_env_requirements(
    contract: HostEnvContract, python_path: str, *, run_checked_helper: Callable[..., None]
) -> None:
    """Reinstall the tracked locked requirements into the canonical host env.

    Args:
        contract (HostEnvContract): The host environment contract.
        python_path (str): Path to the host Python interpreter.
        run_checked_helper (Callable[..., None]): Helper to run checked commands.
    """
    run_checked_helper(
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


def _write_host_env_sync_proof(
    contract: HostEnvContract,
    *,
    python_path: str,
    python_version: str,
    requirements_hash: str,
    python_fingerprint_helper: Callable[[str], str],
) -> None:
    """Write one shared proof that locked requirements were synced into the host env.

    Args:
        contract (HostEnvContract): The host environment contract.
        python_path (str): Path to the host Python interpreter.
        python_version (str): Version of the host Python interpreter.
        requirements_hash (str): Hash of the requirements file.
        python_fingerprint_helper (Callable[[str], str]): Helper to compute Python fingerprint.
    """
    proof_path = resolve_host_env_sync_proof_path(contract)
    payload = {
        'schema_version': _HOST_ENV_SYNC_PROOF_SCHEMA_VERSION,
        'env_name': contract.env_name,
        'requirements_group': contract.requirements_group,
        'requirements_hash': requirements_hash,
        'python_path': python_path,
        'python_version': python_version,
        'python_fingerprint': python_fingerprint_helper(python_path),
        'updated_at': int(time.time()),
    }
    write_json_mapping(proof_path, payload, indent=2, sort_keys=True, ensure_parent=True)


def _host_env_sync_proof_matches(
    contract: HostEnvContract,
    *,
    python_path: str,
    python_version: str,
    requirements_hash: str,
    python_fingerprint_helper: Callable[[str], str],
) -> bool:
    """Return whether the shared requirements-sync proof matches current env state.

    Args:
        contract (HostEnvContract): The host environment contract.
        python_path (str): Path to the host Python interpreter.
        python_version (str): Version of the host Python interpreter.
        requirements_hash (str): Hash of the requirements file.
        python_fingerprint_helper (Callable[[str], str]): Helper to compute Python fingerprint.

    Returns:
        bool: True when the proof matches the environment state.
    """
    payload = _load_host_env_sync_proof(resolve_host_env_sync_proof_path(contract))
    if not payload:
        return False
    return all(
        (
            str(payload.get('schema_version') or '') == str(_HOST_ENV_SYNC_PROOF_SCHEMA_VERSION),
            str(payload.get('env_name') or '') == contract.env_name,
            str(payload.get('requirements_group') or '') == contract.requirements_group,
            str(payload.get('requirements_hash') or '') == requirements_hash,
            str(payload.get('python_path') or '') == python_path,
            normalize_python_minor(str(payload.get('python_version') or ''))
            == normalize_python_minor(python_version),
            str(payload.get('python_fingerprint') or '') == python_fingerprint_helper(python_path),
        )
    )


def _load_host_env_sync_proof(path: Path) -> dict:
    """Load one host-env requirements-sync proof payload.

    Args:
        path (Path): Path to the sync proof file.

    Returns:
        dict: The loaded proof mapping.
    """
    return load_optional_json_mapping(path)
