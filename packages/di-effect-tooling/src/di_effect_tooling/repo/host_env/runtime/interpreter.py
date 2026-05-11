"""Host development environment interpreter management.

Responsibility: detect, create, and repair the canonical host env interpreter.
Usage: import from host-env reconciliation flows or CLI bootstrap surfaces.
Boundary: interpreter lifecycle management only.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import os
from pathlib import Path
from typing import Sequence
from typing import Tuple

from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.process.commands.results.access import command_ok
from di_effect_tooling.process.commands.results.access import command_stdout
from di_effect_tooling.repo.host_env.contract import HostEnvContract
from di_effect_tooling.repo.host_env.contract import normalize_python_minor

# ============================================================================
# Types and Constants
# ============================================================================

_PYTHON_ROOT_PATHS_CODE = """
import json
import os
import sysconfig
paths = sysconfig.get_paths()
root_paths = []
stdlib = str(paths.get('stdlib') or '')
for key in ('stdlib', 'platstdlib', 'purelib', 'platlib'):
    value = str(paths.get(key) or '').strip()
    if value and value not in root_paths:
        root_paths.append(value)
dynload = os.path.join(stdlib, 'lib-dynload') if stdlib else ''
if dynload and os.path.isdir(dynload) and dynload not in root_paths:
    root_paths.insert(1, dynload)
print(json.dumps(root_paths))
""".strip()

# ============================================================================
# Public API
# ============================================================================


def resolve_host_env_python_state(
    contract: HostEnvContract,
    *,
    manager: str,
    ensure_env: bool,
) -> Tuple[str, str, Tuple[str, ...]]:
    """Resolve canonical host-env interpreter state, optionally repairing drift."""
    env_current = _pixi_environment_is_current(contract)
    python_path = query_env_python_path(contract, manager)
    if ensure_env and (not python_path or not env_current):
        _install_host_env(contract, manager)
        python_path = query_env_python_path(contract, manager)
        env_current = _pixi_environment_is_current(contract)
    if not python_path:
        return (
            '',
            '',
            (f'Canonical host env is missing: {contract.env_name} (manager={manager})',),
        )
    python_version = query_python_version(python_path)
    if not env_current:
        return (
            python_path,
            python_version,
            (
                f'Canonical host env is stale relative to tracked pixi manifest/lock: {contract.env_name}',
            ),
        )
    if normalize_python_minor(python_version) == normalize_python_minor(contract.python_version):
        return python_path, python_version, ()
    if ensure_env:
        _install_host_env(contract, manager)
        python_path = query_env_python_path(contract, manager)
        if not python_path:
            return (
                '',
                '',
                (
                    f'Unable to resolve canonical host env Python after create/repair: {contract.env_name}',
                ),
            )
        python_version = query_python_version(python_path)
    if normalize_python_minor(python_version) == normalize_python_minor(contract.python_version):
        return python_path, python_version, ()
    return (
        python_path,
        python_version,
        (
            f'Canonical host env Python drifted: expected={contract.python_version} actual={python_version}',
        ),
    )


def query_env_python_path(contract: HostEnvContract, manager: str) -> str:
    """Return the canonical environment Python path when the env exists."""
    del manager
    for candidate in _pixi_python_candidates(contract):
        if candidate.is_file():
            return str(candidate.resolve())
    return ''


def query_python_version(python_path: str) -> str:
    """Return the interpreter version string for one Python executable."""
    result = run_command(
        [python_path, '-c', 'import sys; print(sys.version.split()[0])'],
        capture_output=True,
    )
    if not command_ok(result):
        message = f'Failed to query Python version: {python_path}'
        raise RuntimeError(message)
    return command_stdout(result).strip()


def query_python_root_paths(python_path: str) -> Tuple[str, ...]:
    """Return interpreter stdlib and site-package root paths for one Python executable."""
    result = run_command(
        [python_path, '-c', _PYTHON_ROOT_PATHS_CODE],
        capture_output=True,
    )
    if not command_ok(result):
        message = f'Failed to query Python root paths: {python_path}'
        raise RuntimeError(message)
    payload = json.loads(command_stdout(result).strip() or '[]')
    if not isinstance(payload, list):
        raise TypeError('Python root-path payload must be a JSON list.')
    root_paths = []
    for raw_path in payload:
        token = str(raw_path or '').strip()
        if token and token not in root_paths:
            root_paths.append(token)
    if not root_paths:
        message = f'Python root-path payload is empty for: {python_path}'
        raise RuntimeError(message)
    return tuple(root_paths)


def run_checked(command: Sequence[str], *, cwd: Path) -> None:
    """Run one command and raise when it fails."""
    completed = run_command(
        [str(part) for part in command],
        cwd=cwd,
    )
    if not command_ok(completed):
        message = (
            f'Host env command failed ({command_exit_code(completed)}): {_shell_join(command)}'
        )
        raise RuntimeError(message)


# ============================================================================
# Private Helpers
# ============================================================================


def _install_host_env(contract: HostEnvContract, manager: str) -> None:
    run_checked(
        [
            manager,
            'install',
            '--manifest-path',
            str(contract.manifest_path),
            '--environment',
            contract.env_name,
            '--locked',
        ],
        cwd=contract.root,
    )


def _pixi_python_candidates(contract: HostEnvContract) -> Tuple[Path, ...]:
    env_root = contract.manifest_path.parent / '.pixi' / 'envs' / contract.env_name
    major_minor = contract.python_version
    if os.name == 'nt':
        return (
            env_root / 'python.exe',
            env_root / 'Scripts' / 'python.exe',
        )
    return (
        env_root / 'bin' / 'python',
        env_root / 'bin' / 'python3',
        env_root / 'bin' / f'python{major_minor}',
    )


def _pixi_environment_is_current(contract: HostEnvContract) -> bool:
    metadata_path = _pixi_metadata_path(contract)
    if not contract.manifest_path.is_file() or not contract.lock_path.is_file():
        return False
    if not metadata_path.is_file():
        return False
    if not query_env_python_path(contract, contract.manager):
        return False
    try:
        from di_effect_stdlib.config.loaders.formats.json.load import load_optional_json_mapping

        payload = load_optional_json_mapping(metadata_path)
        manifest_path = Path(str(payload.get('manifest_path') or '')).expanduser().resolve()
        environment_name = str(payload.get('environment_name') or '').strip()
        source_mtime_ns = max(
            contract.manifest_path.stat().st_mtime_ns,
            contract.lock_path.stat().st_mtime_ns,
        )
        return (
            manifest_path == contract.manifest_path.resolve()
            and environment_name == contract.env_name
            and metadata_path.stat().st_mtime_ns >= source_mtime_ns
        )
    except OSError:
        return False


def _pixi_metadata_path(contract: HostEnvContract) -> Path:
    return (
        contract.manifest_path.parent / '.pixi' / 'envs' / contract.env_name / 'conda-meta' / 'pixi'
    )


def _shell_join(parts: Sequence[str]) -> str:
    return ' '.join(_quote_shell(str(part)) for part in parts)


def _quote_shell(value: str) -> str:
    if not value:
        return "''"
    safe = set('abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._-/=:')
    if all(char in safe for char in value):
        return value
    return "'" + value.replace("'", "'\\''") + "'"
