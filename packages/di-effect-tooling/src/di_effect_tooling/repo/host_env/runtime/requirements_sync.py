"""Host development environment requirements synchronization.

Responsibility: detect and synchronize the tracked locked requirements into the host env.
Usage: import from host-env reconciliation workflows.
Boundary: requirements synchronization and proof management only.
"""

# ============================================================================
# Imports
# ============================================================================

import time
from typing import Callable
from typing import List
from typing import Tuple

from di_effect_stdlib.config.loaders.formats.json.load import load_optional_json_mapping
from di_effect_stdlib.config.loaders.formats.json.write import write_json_mapping
from di_effect_tooling.repo.host_env.contract import HostEnvContract
from di_effect_tooling.repo.host_env.contract import normalize_python_minor
from di_effect_tooling.repo.host_env.runtime.locking import resolve_host_env_sync_proof_path
from di_effect_tooling.repo.requirements.runtime.installation import install_requirements_group
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)

# ============================================================================
# Types and Constants
# ============================================================================

_HOST_ENV_SYNC_PROOF_SCHEMA_VERSION = 1
_HOST_ENV_APPLY_COMMAND = build_command_plane_tool_text('env.apply')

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
) -> Tuple[bool, Tuple[str, ...]]:
    """Resolve requirements-sync state for the canonical host env."""
    requirements_synced, issues = _resolve_host_env_requirements_proof_state(
        contract,
        python_path=python_path,
        python_version=python_version,
        requirements_hash=requirements_hash,
        python_fingerprint_helper=python_fingerprint_helper,
    )
    if sync_requirements and not requirements_synced:
        _sync_host_env_requirements(contract, python_path)
        _write_host_env_sync_proof(
            contract,
            python_path=python_path,
            python_version=python_version,
            requirements_hash=requirements_hash,
            python_fingerprint_helper=python_fingerprint_helper,
        )
        requirements_synced, issues = _resolve_host_env_requirements_proof_state(
            contract,
            python_path=python_path,
            python_version=python_version,
            requirements_hash=requirements_hash,
            python_fingerprint_helper=python_fingerprint_helper,
        )
    if require_requirements_sync and not requirements_synced:
        issues.append(
            'Canonical host env requirements are not converged for the current lock/interpreter. '
            f'Run `{_HOST_ENV_APPLY_COMMAND}` to refresh {sync_proof_path}.'
        )
    return requirements_synced, tuple(issues)


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_host_env_requirements_proof_state(
    contract: HostEnvContract,
    *,
    python_path: str,
    python_version: str,
    requirements_hash: str,
    python_fingerprint_helper: Callable[[str], str],
) -> Tuple[bool, List[str]]:
    issues: List[str] = []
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
    return requirements_synced, issues


def _sync_host_env_requirements(contract: HostEnvContract, python_path: str) -> None:
    exit_code = install_requirements_group(
        root=contract.root,
        group=contract.requirements_group,
        python_cmd=python_path,
        require_lock=True,
    )
    if exit_code != 0:
        message = f'Host env requirements install failed ({exit_code}): group={contract.requirements_group}'
        raise RuntimeError(message)


def _write_host_env_sync_proof(
    contract: HostEnvContract,
    *,
    python_path: str,
    python_version: str,
    requirements_hash: str,
    python_fingerprint_helper: Callable[[str], str],
) -> None:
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
    write_json_mapping(
        proof_path,
        payload,
        indent=2,
        ensure_ascii=True,
        sort_keys=True,
        ensure_parent=True,
    )


def _host_env_sync_proof_matches(
    contract: HostEnvContract,
    *,
    python_path: str,
    python_version: str,
    requirements_hash: str,
    python_fingerprint_helper: Callable[[str], str],
) -> bool:
    payload = load_optional_json_mapping(resolve_host_env_sync_proof_path(contract))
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
