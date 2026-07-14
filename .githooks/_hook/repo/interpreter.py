"""Hook interpreter bootstrap guard.

Responsibility: resolve the canonical Python runtime before repo hook imports.
Usage: import from top-level extensionless Git hook entrypoints before loading repo modules.
Boundary: dependency-light pre-import guard only; real hook behavior stays in hook-family packages.
"""

# ruff: noqa: UP006, UP021, UP035, UP045

# ============================================================================
# Imports
# ============================================================================

import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import Mapping
from typing import Optional
from typing import Sequence

# ============================================================================
# Types and Constants
# ============================================================================

MINIMUM_HOOK_PYTHON = (3, 12)
REEXEC_MARKER_ENV = 'DI_EFFECT_HOOK_RUNTIME_REEXEC'
PYTHON_OVERRIDE_ENV = 'DI_EFFECT_PYTHON'
EXTERNAL_PYTHON_ALLOWED_ENV = 'DI_EFFECT_ALLOW_EXTERNAL_PYTHON'
GITHOOKS_DIRNAME = '.githooks'
PRIMARY_BRANCH_REF = 'refs/heads/dev'
HOST_ENV_RELATIVE = Path('.pixi') / 'envs' / 'di-effect'
HOST_ENV_PYTHON_NAMES = ('python3.12', 'python3', 'python')
HOOK_IMPORT_PROBE = 'import attrs'

# ============================================================================
# Public API
# ============================================================================


def ensure_hook_runtime(hook_file: str) -> None:
    """Re-exec into the canonical Python runtime before importing repo hook modules."""
    root = _repo_root_from_hook_file(hook_file)
    env = dict(os.environ)
    python_executable = _resolve_supported_python(root, env)
    if _runtime_is_supported(sys.version_info[:2]) and (
        python_executable is None or _same_python_executable(python_executable, sys.executable)
    ):
        return
    if python_executable and env.get(REEXEC_MARKER_ENV) != '1':
        _reexec_hook(python_executable, hook_file, root, env)

    _emit_runtime_floor_failure(root, env)
    raise SystemExit(126)


# ============================================================================
# Private Helpers
# ============================================================================


def _runtime_is_supported(version_info: Sequence[int]) -> bool:
    return tuple(version_info[:2]) >= MINIMUM_HOOK_PYTHON


def _repo_root_from_hook_file(hook_file: str) -> Path:
    hook_path = Path(hook_file).expanduser().resolve()
    for parent in (hook_path.parent, *hook_path.parents):
        if parent.name == GITHOOKS_DIRNAME:
            return parent.parent.resolve()
    return hook_path.parent.resolve()


def _resolve_supported_python(root: Path, env: Optional[Mapping[str, str]] = None) -> Optional[str]:
    env_map = dict(os.environ if env is None else env)
    for candidate in _candidate_python_paths(root, env_map):
        resolved = _resolve_executable(candidate)
        if resolved is None:
            continue
        if _candidate_is_supported(resolved, root, env_map):
            return resolved
    return None


def _candidate_python_paths(root: Path, env: Mapping[str, str]) -> Iterable[str]:
    seen = set()
    explicit = str(env.get(PYTHON_OVERRIDE_ENV) or '').strip()
    if explicit and _external_python_override_allowed(env):
        seen.add(explicit)
        yield explicit

    for env_root in _candidate_host_env_roots(root):
        for name in HOST_ENV_PYTHON_NAMES:
            candidate = str(env_root / 'bin' / name)
            if candidate in seen:
                continue
            seen.add(candidate)
            yield candidate


def _candidate_host_env_roots(root: Path) -> Iterable[Path]:
    yield root / HOST_ENV_RELATIVE
    primary_root = _resolve_primary_worktree_root(root)
    if primary_root is not None and primary_root != root:
        yield primary_root / HOST_ENV_RELATIVE


def _resolve_primary_worktree_root(root: Path) -> Optional[Path]:
    git = shutil.which('git')
    if git is None:
        return None
    try:
        completed = subprocess.run(  # noqa: S603
            [git, '-C', str(root), 'worktree', 'list', '--porcelain'],
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            universal_newlines=True,
        )
    except OSError:
        return None
    if completed.returncode != 0:
        return None

    current_worktree = ''
    for raw_line in completed.stdout.splitlines():
        if raw_line.startswith('worktree '):
            current_worktree = raw_line[len('worktree ') :].strip()
            continue
        if raw_line == f'branch {PRIMARY_BRANCH_REF}' and current_worktree:
            return Path(current_worktree).expanduser().resolve()
    return None


def _resolve_executable(candidate: str) -> Optional[str]:
    if not candidate:
        return None
    if os.sep in candidate or (os.altsep and os.altsep in candidate):
        path = Path(candidate).expanduser()
        return str(path.resolve()) if path.is_file() and os.access(path, os.X_OK) else None
    resolved = shutil.which(candidate)
    return str(Path(resolved).resolve()) if resolved else None


def _same_python_executable(left: str, right: str) -> bool:
    """Compare canonical interpreter paths without requiring both files to exist in tests."""
    return os.path.realpath(str(left)) == os.path.realpath(str(right))


def _candidate_is_supported(python_executable: str, root: Path, env: Mapping[str, str]) -> bool:
    try:
        completed = subprocess.run(  # noqa: S603
            [
                python_executable,
                '-c',
                (
                    f'import sys; {HOOK_IMPORT_PROBE}; '
                    'raise SystemExit(0 if sys.version_info[:2] >= (3, 12) else 1)'
                ),
            ],
            check=False,
            cwd=str(root),
            env=_probe_env(root, env),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except OSError:
        return False
    return completed.returncode == 0


def _external_python_override_allowed(env: Mapping[str, str]) -> bool:
    """Return whether a bounded child explicitly permits an external interpreter override."""
    return str(env.get(EXTERNAL_PYTHON_ALLOWED_ENV) or '').strip() == '1'


def _probe_env(root: Path, env: Mapping[str, str]) -> Dict[str, str]:
    probe_env = dict(env)
    probe_env['PYTHONPATH'] = _repo_pythonpath(root, env)
    return probe_env


def _repo_pythonpath(root: Path, env: Mapping[str, str]) -> str:
    parts = [str(root)]
    packages_dir = root / 'packages'
    if packages_dir.is_dir():
        for entry in sorted(packages_dir.iterdir()):
            src = entry / 'src'
            if src.is_dir():
                parts.append(str(src))
    existing = str(env.get('PYTHONPATH') or '').strip()
    if existing:
        parts.append(existing)
    return os.pathsep.join(parts)


def _reexec_hook(
    python_executable: str,
    hook_file: str,
    root: Path,
    env: Mapping[str, str],
) -> None:
    target_env = dict(env)
    target_env[REEXEC_MARKER_ENV] = '1'
    target_env[PYTHON_OVERRIDE_ENV] = python_executable
    target_env['PYTHONPATH'] = _repo_pythonpath(root, target_env)
    hook_path = str(Path(hook_file).expanduser().resolve())
    os.execve(  # noqa: S606
        python_executable,
        [python_executable, hook_path, *sys.argv[1:]],
        target_env,
    )


def _emit_runtime_floor_failure(root: Path, env: Mapping[str, str]) -> None:
    configured = str(env.get(PYTHON_OVERRIDE_ENV) or '').strip() or '<unset>'
    sys.stderr.write(
        '\n'.join(
            [
                'Git hook requires Python 3.12+ before importing repo hook modules.',
                f'Current interpreter: {sys.executable} ({sys.version.split()[0]})',
                f'Repository root: {root}',
                f'{PYTHON_OVERRIDE_ENV}: {configured}',
                'Run `di-effect env python --ensure` from the primary dev checkout, or set '
                '`DI_EFFECT_PYTHON` to the canonical `.pixi/envs/di-effect/bin/python`.',
                '',
            ]
        )
    )
