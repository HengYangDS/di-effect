"""Host development environment interpreter management.

Responsibility: detect, create, and repair the canonical host env interpreter.
Usage: import from env_management or CLI bootstrap flows.
Boundary: interpreter lifecycle management only.
"""

# ============================================================================
# Imports
# ============================================================================

import subprocess
from pathlib import Path
from typing import Sequence
from typing import Tuple

from di_effect_tooling.repo.env_contract import HostEnvContract
from di_effect_tooling.repo.env_contract import normalize_python_minor

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'query_env_python_path',
    'query_python_version',
    'resolve_host_env_python_state',
    'run_checked',
]

# ============================================================================
# Public API
# ============================================================================


def resolve_host_env_python_state(
    contract: HostEnvContract,
    *,
    manager: str,
    ensure_env: bool,
) -> Tuple[str, str, Tuple[str, ...]]:
    """Resolve canonical host-env interpreter state, optionally repairing drift.

    Args:
        contract (HostEnvContract): The host environment contract.
        manager (str): The active environment manager tool.
        ensure_env (bool): Whether to create or repair the environment.

    Returns:
        Tuple[str, str, Tuple[str, ...]]: The python path, version, and issues.
    """
    python_path = query_env_python_path(contract, manager)
    if ensure_env and not python_path:
        _create_host_env(contract, manager)
        python_path = query_env_python_path(contract, manager)
    if not python_path:
        return (
            '',
            '',
            (
                'Canonical host env is missing: {0} (manager={1})'.format(
                    contract.env_name,
                    manager,
                ),
            ),
        )
    python_version = query_python_version(python_path)
    if normalize_python_minor(python_version) == normalize_python_minor(contract.python_version):
        return python_path, python_version, ()
    if ensure_env:
        _repair_host_env_python(contract, manager)
        python_path = query_env_python_path(contract, manager)
        if not python_path:
            return (
                '',
                '',
                (
                    'Unable to resolve canonical host env Python after create/repair: {0}'.format(
                        contract.env_name
                    ),
                ),
            )
        python_version = query_python_version(python_path)
    if normalize_python_minor(python_version) == normalize_python_minor(contract.python_version):
        return python_path, python_version, ()
    return (
        python_path,
        python_version,
        (
            'Canonical host env Python drifted: expected={0} actual={1}'.format(
                contract.python_version,
                python_version,
            ),
        ),
    )


def query_env_python_path(contract: HostEnvContract, manager: str) -> str:
    """Return the canonical environment Python path when the env exists.

    Args:
        contract (HostEnvContract): The host environment contract.
        manager (str): The environment manager tool name.

    Returns:
        str: The resolved interpreter path, or an empty string.
    """
    if manager == 'pixi':
        command = [
            manager,
            'run',
            '--environment',
            contract.requirements_group,
            'python',
            '-c',
            'import sys; print(sys.executable)',
        ]
    else:
        command = [
            manager,
            'run',
            '--name',
            contract.env_name,
            'python',
            '-c',
            'import sys; print(sys.executable)',
        ]
    result = subprocess.run(  # noqa: S603
        command,
        cwd=str(contract.root),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True,
        check=False,
    )
    if result.returncode != 0:
        return ''
    return str(result.stdout or '').strip().splitlines()[-1].strip() if result.stdout else ''


def query_python_version(python_path: str) -> str:
    """Return the interpreter version string for one Python executable.

    Args:
        python_path (str): Path to the host Python interpreter.

    Returns:
        str: The major.minor.patch version string.

    Raises:
        RuntimeError: When the version cannot be queried.
    """
    result = subprocess.run(  # noqa: S603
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


def run_checked(command: Sequence[str], *, cwd: Path) -> None:
    """Run one command and raise when it fails.

    Args:
        command (Sequence[str]): The command to execute.
        cwd (Path): The working directory for the command.

    Raises:
        RuntimeError: When the command returns a non-zero exit code.
    """
    completed = subprocess.run(  # noqa: S603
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


# ============================================================================
# Private Helpers
# ============================================================================


def _create_host_env(contract: HostEnvContract, manager: str) -> None:
    """Create the canonical host env from the tracked environment baseline.

    Args:
        contract (HostEnvContract): The host environment contract.
        manager (str): The environment manager tool name.
    """
    if manager == 'pixi':
        # Pixi just needs install/project sync
        run_checked(
            [manager, 'install', '--environment', contract.requirements_group],
            cwd=contract.root,
        )
    else:
        run_checked(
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


def _repair_host_env_python(contract: HostEnvContract, manager: str) -> None:
    """Repair Python minor-version drift inside the canonical host env.

    Args:
        contract (HostEnvContract): The host environment contract.
        manager (str): The environment manager tool name.
    """
    if manager == 'pixi':
        # Pixi handles version via pixi.toml; just ensure install
        run_checked(
            [manager, 'install', '--environment', contract.requirements_group],
            cwd=contract.root,
        )
    else:
        run_checked(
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


def _shell_join(parts: Sequence[str]) -> str:
    """Return one display-safe shell command string.

    Args:
        parts (Sequence[str]): The command tokens to join.

    Returns:
        str: The joined and quoted shell command.
    """
    return ' '.join(_quote_shell(str(part)) for part in parts)


def _quote_shell(value: str) -> str:
    """Return one shell-quoted token.

    Args:
        value (str): The string value to quote.

    Returns:
        str: The quoted token string.
    """
    if not value:
        return "''"
    safe = set('abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._-/=:')
    if all(char in safe for char in value):
        return value
    return "'" + value.replace("'", "'\\''") + "'"
