"""Resolve and install repo requirements groups with lock-first policy.

Responsibility: provide logic for requirements resolution and installation.
Usage: call from CLI or other bootstrap modules.
Boundary: local subprocess execution for installers.
"""

# ============================================================================
# Imports
# ============================================================================

import shlex
import sys
from pathlib import Path
from typing import List
from typing import Sequence
from typing import Tuple

from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.process.commands.results.access import command_ok
from di_effect_tooling.process.commands.results.access import command_stdout

# ============================================================================
# Types and Constants
# ============================================================================

_GROUP_STEMS = {
    'dev': 'requirements-dev',
    'optional-pydantic1': 'requirements-optional-pydantic1',
    'optional-pydantic2': 'requirements-optional-pydantic2',
    'optional-pydantic2-orchestration': 'requirements-optional-pydantic2-orchestration',
    'optional-pydantic2-governance': 'requirements-optional-pydantic2-governance',
    'optional-pydantic2-db': 'requirements-optional-pydantic2-db',
    'optional-pydantic2-dataeng': 'requirements-optional-pydantic2-dataeng',
}
_INSTALLERS = ('pip', 'uv-sync', 'uv-install')
_REQUIREMENTS_REL = Path('.config') / 'requirements'
_LOCK_SUFFIX = '.lock'
_TXT_SUFFIX = '.txt'
_PIP24_MINIMUM = (3, 8)
_PYTHON_VERSION_PART_COUNT = 2

# ============================================================================
# Public API
# ============================================================================


def install_requirements_group(
    *,
    root: Path,
    group: str = 'dev',
    python_cmd: str = sys.executable,
    installer: str = 'pip',
    require_lock: bool = False,
    prefer_txt: bool = False,
    upgrade_pip: bool = False,
    dry_run: bool = False,
) -> int:
    """Resolve and install one requirements group."""
    try:
        requirements_path = resolve_requirements_path(
            root=root,
            group=group,
            require_lock=require_lock,
            prefer_lock=not prefer_txt,
        )
    except (FileNotFoundError, KeyError, ValueError) as exc:
        sys.stderr.write(str(exc) + '\n')
        return 1

    commands = []
    if upgrade_pip:
        commands.append(_build_pip_upgrade_command(python_cmd))
    commands.append(
        _build_install_command(
            installer=installer,
            requirements_path=requirements_path,
            python_cmd=python_cmd,
        )
    )
    return _run_commands(commands, dry_run=dry_run)


def resolve_requirements_path(
    *,
    root: Path,
    group: str,
    require_lock: bool = False,
    prefer_lock: bool = True,
) -> Path:
    """Resolve one requirements file path for a named group."""
    stem = _GROUP_STEMS.get(group)
    if stem is None:
        message = f'Unknown requirements group: {group}'
        raise KeyError(message)
    requirements_dir = root / _REQUIREMENTS_REL
    lock_path = requirements_dir / (stem + _LOCK_SUFFIX)
    txt_path = requirements_dir / (stem + _TXT_SUFFIX)
    if require_lock:
        if lock_path.is_file():
            return lock_path
        message = f'Required lockfile not found: {lock_path}'
        raise FileNotFoundError(message)
    if prefer_lock and lock_path.is_file():
        return lock_path
    if txt_path.is_file():
        return txt_path
    if lock_path.is_file():
        return lock_path
    message = f'No requirements file found for group {group}: {lock_path} or {txt_path}'
    raise FileNotFoundError(message)


# ============================================================================
# Private Helpers
# ============================================================================


def _repo_root_from_script() -> Path:
    from di_effect_tooling.repo.host_env.contract import resolve_repo_root

    return resolve_repo_root(Path(__file__))


def _build_install_command(
    *,
    installer: str,
    requirements_path: Path,
    python_cmd: str,
) -> List[str]:
    resolved_path = str(requirements_path)
    if installer == 'pip':
        return [
            python_cmd,
            '-m',
            'pip',
            'install',
            '--disable-pip-version-check',
            '-r',
            resolved_path,
        ]
    if installer == 'uv-sync':
        return ['uv', 'pip', 'sync', '--python', python_cmd, resolved_path]
    if installer == 'uv-install':
        return ['uv', 'pip', 'install', '--python', python_cmd, '-r', resolved_path]
    message = f'Unsupported installer: {installer}'
    raise ValueError(message)


def _build_pip_upgrade_command(python_cmd: str) -> List[str]:
    version = _python_version(python_cmd)
    pip_spec = 'pip<24' if version < _PIP24_MINIMUM else 'pip'
    return [
        python_cmd,
        '-m',
        'pip',
        'install',
        '--disable-pip-version-check',
        '--upgrade',
        pip_spec,
    ]


def _python_version(python_cmd: str) -> Tuple[int, int]:
    if python_cmd == sys.executable:
        return sys.version_info[:2]
    result = run_command(
        [python_cmd, '-c', "import sys; print('%s.%s' % sys.version_info[:2])"],
        capture_output=True,
        encoding='utf-8',
    )
    if not command_ok(result):
        message = f'Failed to query python version: {python_cmd}'
        raise RuntimeError(message)
    parts = command_stdout(result).strip().split('.')
    if len(parts) != _PYTHON_VERSION_PART_COUNT:
        message = f'Unexpected python version output for {python_cmd}: {command_stdout(result)}'
        raise RuntimeError(message)
    return int(parts[0]), int(parts[1])


def _run_commands(commands: Sequence[Sequence[str]], *, dry_run: bool) -> int:
    for command in commands:
        normalized = [str(part) for part in command]
        if dry_run:
            sys.stdout.write(_shell_join(normalized) + '\n')
            continue
        result = run_command(normalized)
        if not command_ok(result):
            return command_exit_code(result)
    return 0


def _shell_join(parts: Sequence[str]) -> str:
    return ' '.join(shlex.quote(str(part)) for part in parts)
