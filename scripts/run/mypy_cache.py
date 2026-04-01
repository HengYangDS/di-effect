"""Helpers for scoped mypy cache fingerprints."""

# ============================================================================
# Imports
# ============================================================================

import hashlib
import importlib.util
import sys
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_tooling.process.commands import run_timed_command
from di_effect_tooling.workflow.cache import resolve_cache_enabled as workflow_resolve_cache_enabled
from di_effect_tooling.workflow.cache import resolve_cache_path as workflow_resolve_cache_path

# ============================================================================
# Helpers
# ============================================================================


def _resolve_cache_enabled(*, env_name: str, default: bool = False) -> bool:
    """Resolve cache enablement from environment defaults."""
    return workflow_resolve_cache_enabled(value=None, env_name=env_name, default=default)


def _resolve_cache_path(root: Path, *, env_name: str, default_path: Path) -> Path:
    """Resolve the cache file path for scoped mypy runs."""
    return workflow_resolve_cache_path(
        root=root, value=None, env_name=env_name, default_path=default_path
    )


def _can_cache_targets(root: Path, targets: List[str]) -> bool:
    """Return whether a target set is narrow enough for safe cache reuse."""
    return bool(targets) and all(
        ((candidate if candidate.is_absolute() else root / candidate).is_file())
        and ((candidate if candidate.is_absolute() else root / candidate).suffix in {'.py', '.pyi'})
        for candidate in (Path(raw) for raw in targets)
    )


def _is_current_python(python_exe: Path) -> bool:
    """Return whether a candidate interpreter matches the active Python executable."""
    current = Path(sys.executable)
    try:
        return python_exe.resolve() == current.resolve()
    except OSError:
        return python_exe == current


def _current_mypy_module_path(python_exe: Path) -> Optional[Path]:
    """Return selected-interpreter mypy module path when cache reuse is safe."""
    if _is_current_python(python_exe):
        spec = importlib.util.find_spec('mypy')
        origin = None if spec is None else spec.origin
    else:
        result = run_timed_command(
            [
                str(python_exe),
                '-c',
                "import importlib.util, pathlib, sys; spec = importlib.util.find_spec('mypy'); "
                "origin = None if spec is None else spec.origin; sys.stdout.write('' if not origin "
                'else str(pathlib.Path(origin).resolve()))',
            ]
        )
        if result.returncode != 0:
            return None
        origin = str(result.stdout or '').strip()
    if not origin:
        return None
    path = Path(origin)
    return path if path.exists() else None


def _cache_key(targets: List[str]) -> str:
    """Return a stable cache key for one scoped mypy target set."""
    normalized = sorted(str(target).replace('\\', '/') for target in targets)
    return hashlib.sha256('\n'.join(normalized).encode('utf-8')).hexdigest()


def _compute_fingerprint(
    root: Path,
    targets: List[str],
    *,
    config_path: Path,
    runner_path: Path,
    module_file: Path,
    python_exe: Path,
    python_version: Tuple[int, int],
    env: dict,
) -> Optional[str]:
    """Compute a fingerprint for one scoped mypy target set."""
    config_file = root / config_path
    try:
        config_resolved = config_file.resolve()
        config_stat = config_resolved.stat()
        runner_resolved = runner_path.resolve()
        runner_stat = runner_resolved.stat()
        module_resolved = module_file.resolve()
        module_stat = module_resolved.stat()
        python_resolved = python_exe.resolve()
    except OSError:
        return None
    tokens = [
        '{0}:{1}:{2}'.format(
            config_resolved.as_posix(),
            config_stat.st_mtime_ns,
            config_stat.st_size,
        ),
        '{0}:{1}:{2}'.format(
            runner_resolved.as_posix(),
            runner_stat.st_mtime_ns,
            runner_stat.st_size,
        ),
        '{0}:{1}:{2}'.format(
            module_resolved.as_posix(),
            module_stat.st_mtime_ns,
            module_stat.st_size,
        ),
        'python:{0}'.format(python_resolved.as_posix()),
        'python_version:{0}.{1}'.format(python_version[0], python_version[1]),
        'pythonpath:{0}'.format(str(env.get('PYTHONPATH', ''))),
        'mypypath:{0}'.format(str(env.get('MYPYPATH', ''))),
    ]
    for raw in sorted(str(target) for target in targets):
        candidate = Path(raw)
        full = candidate if candidate.is_absolute() else root / candidate
        try:
            resolved = full.resolve()
            stat = resolved.stat()
        except OSError:
            return None
        tokens.append('{0}:{1}:{2}'.format(resolved.as_posix(), stat.st_mtime_ns, stat.st_size))
    return hashlib.sha256('\n'.join(tokens).encode('utf-8')).hexdigest()


def _resolve_missing_batches(
    root: Path,
    batches: List[List[str]],
    cache_entries: dict,
    *,
    config_path: Path,
    runner_path: Path,
    module_file: Path,
    python_exe: Path,
    python_version: Tuple[int, int],
    env: dict,
) -> Tuple[List[List[str]], Dict[str, str]]:
    """Return uncached batches plus fingerprints for reusable cache writes."""
    missing_batches: List[List[str]] = []
    fingerprints: Dict[str, str] = {}
    for batch in batches:
        fingerprint = _compute_fingerprint(
            root,
            batch,
            config_path=config_path,
            runner_path=runner_path,
            module_file=module_file,
            python_exe=python_exe,
            python_version=python_version,
            env=env,
        )
        if not fingerprint:
            missing_batches.append(batch)
            continue
        key = _cache_key(batch)
        fingerprints[key] = fingerprint
        cached = cache_entries.get(key, {})
        if not isinstance(cached, dict) or cached.get('fingerprint') != fingerprint:
            missing_batches.append(batch)
    return missing_batches, fingerprints


def _all_batches_cached(
    root: Path,
    targets: List[str],
    cache_entries: dict,
    *,
    config_path: Path,
    runner_path: Path,
    module_file: Path,
    python_exe: Path,
    python_version: Tuple[int, int],
    env: dict,
    use_daemon: bool,
    batch_builder: Callable[[List[str], bool], List[List[str]]],
) -> bool:
    """Return whether all mypy batches are already cached."""
    missing_batches, _ = _resolve_missing_batches(
        root,
        batch_builder(targets, use_daemon),
        cache_entries,
        config_path=config_path,
        runner_path=runner_path,
        module_file=module_file,
        python_exe=python_exe,
        python_version=python_version,
        env=env,
    )
    return not missing_batches
