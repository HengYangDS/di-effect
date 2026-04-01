"""Run pydoclint with repo defaults.

Responsibility: lint Python docstrings with repo config and baseline.
Usage: python -m scripts.run.run_pydoclint [paths...]
Boundary: only lint Python sources; skip when pydoclint is unavailable.
"""

# ============================================================================
# Imports
# ============================================================================

import hashlib
import sys
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple

from di_effect_tooling.cli.check_reporting import emit_check_skip
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.process.modules import require_module
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.target_batches import batch_python_targets_by_package
from di_effect_tooling.workflow.cache import load_cache_entries
from di_effect_tooling.workflow.cache import resolve_cache_enabled as workflow_resolve_cache_enabled
from di_effect_tooling.workflow.cache import resolve_cache_path as workflow_resolve_cache_path
from di_effect_tooling.workflow.cache import save_cache_entries
from di_effect_tooling.workflow.steps import run_labeled_command

# ============================================================================
# Config
# ============================================================================

CACHE_ENV = 'DI_EFFECT_PYDOCLINT_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_PYDOCLINT_CACHE_PATH'
CACHE_VERSION = 1
DEFAULT_CACHE_PATH = Path('var/cache/quality/pydoclint.json')
CONFIG_PATH = Path('pyproject.toml')

# ============================================================================
# Helpers
# ============================================================================


def _collect_targets(raw_args: List[str]) -> List[str]:
    """Collect targets."""
    root = repo_root()
    targets: List[str] = []
    seen: Set[str] = set()
    for raw in raw_args:
        candidate = Path(raw)
        full = candidate if candidate.is_absolute() else root / candidate
        if full.is_dir() or (full.is_file() and candidate.suffix in {'.py', '.pyi'}):
            target = candidate.as_posix() if not candidate.is_absolute() else full.as_posix()
        else:
            continue
        if target in seen:
            continue
        seen.add(target)
        targets.append(target)
    return targets


def _resolve_default_targets(root: Path) -> List[str]:
    """Resolve default targets from changed package Python files when available."""
    changed = git_changed_files(root, base=None, head=None)
    if changed is None:
        return ['packages']
    raw_args = [
        str(item).replace('\\', '/')
        for item in changed
        if str(item).startswith('packages/') and str(item).endswith(('.py', '.pyi'))
    ]
    targets = _collect_targets(raw_args)
    return targets or ['packages']


def _resolve_targets(raw_args: List[str]) -> List[str]:
    """Resolve targets."""
    if not raw_args:
        return _resolve_default_targets(repo_root())
    return _collect_targets(raw_args)


def _run_pydoclint_targets(root: Path, targets: List[str]) -> int:
    """Run pydoclint once or in stable package batches for changed-file mode."""
    batches = _target_batches(targets)
    return _run_pydoclint_batches(root, batches)


def _target_batches(targets: List[str]) -> List[List[str]]:
    """Return stable pydoclint batches for one target list."""
    return batch_python_targets_by_package(targets) or [list(targets)]


def _run_pydoclint_batches(root: Path, batches: List[List[str]]) -> int:
    """Run pydoclint for one or more explicit batches."""
    exit_code = 0
    for batch in batches:
        command = [
            sys.executable,
            '-m',
            'pydoclint.main',
            '--config',
            'pyproject.toml',
            *batch,
        ]
        code = run_labeled_command('Running pydoclint', command, cwd=root)
        if code != 0 and exit_code == 0:
            exit_code = code
    return exit_code


def _resolve_cache_enabled() -> bool:
    """Resolve cache enablement from environment defaults."""
    return workflow_resolve_cache_enabled(value=None, env_name=CACHE_ENV, default=False)


def _resolve_cache_path(root: Path) -> Path:
    """Resolve the cache file path for scoped pydoclint runs."""
    return workflow_resolve_cache_path(
        root=root,
        value=None,
        env_name=CACHE_PATH_ENV,
        default_path=DEFAULT_CACHE_PATH,
    )


def _can_cache_targets(root: Path, targets: List[str]) -> bool:
    """Return whether a target set is narrow enough for safe cache reuse."""
    if not targets:
        return False
    for raw in targets:
        candidate = Path(raw)
        full = candidate if candidate.is_absolute() else root / candidate
        if not full.is_file() or full.suffix not in {'.py', '.pyi'}:
            return False
    return True


def _cache_key(targets: List[str]) -> str:
    """Return a stable cache key for one scoped target set."""
    normalized = sorted(str(target).replace('\\', '/') for target in targets)
    return hashlib.sha256('\n'.join(normalized).encode('utf-8')).hexdigest()


def _compute_fingerprint(root: Path, targets: List[str]) -> Optional[str]:
    """Compute a fingerprint for the scoped target set and pydoclint config."""
    config_file = root / CONFIG_PATH
    try:
        config_resolved = config_file.resolve()
        config_stat = config_resolved.stat()
        runner_resolved = Path(__file__).resolve()
        runner_stat = runner_resolved.stat()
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


def _update_cache(
    cache_path: Path,
    cache_entries: dict,
    targets: List[str],
    fingerprint: str,
) -> None:
    """Persist one successful scoped pydoclint fingerprint."""
    cache_entries[_cache_key(targets)] = {'fingerprint': fingerprint}
    save_cache_entries(path=cache_path, entries=cache_entries, version=CACHE_VERSION)


def _legacy_cache_hit(root: Path, targets: List[str], cache_entries: dict) -> bool:
    """Return whether the legacy whole-target cache entry still matches."""
    fingerprint = _compute_fingerprint(root, targets)
    if not fingerprint:
        return False
    cached = cache_entries.get(_cache_key(targets), {})
    return isinstance(cached, dict) and cached.get('fingerprint') == fingerprint


def _resolve_missing_batches(
    root: Path,
    batches: List[List[str]],
    cache_entries: dict,
) -> Tuple[List[List[str]], Dict[str, str]]:
    """Return uncached batches plus fingerprints for reusable cache writes."""
    missing_batches: List[List[str]] = []
    fingerprints: Dict[str, str] = {}
    for batch in batches:
        fingerprint = _compute_fingerprint(root, batch)
        if not fingerprint:
            missing_batches.append(batch)
            continue
        key = _cache_key(batch)
        fingerprints[key] = fingerprint
        cached = cache_entries.get(key, {})
        if not isinstance(cached, dict) or cached.get('fingerprint') != fingerprint:
            missing_batches.append(batch)
    return missing_batches, fingerprints


def _all_batches_cached(root: Path, targets: List[str], cache_entries: dict) -> bool:
    """Return whether all pydoclint batches are already cached."""
    if _legacy_cache_hit(root, targets, cache_entries):
        return True
    missing_batches, _ = _resolve_missing_batches(root, _target_batches(targets), cache_entries)
    return not missing_batches


def _update_batch_caches(
    cache_path: Path,
    cache_entries: dict,
    batches: List[List[str]],
    fingerprints: Dict[str, str],
) -> None:
    """Persist successful pydoclint cache entries for each executed batch."""
    updated = False
    for batch in batches:
        key = _cache_key(batch)
        fingerprint = fingerprints.get(key)
        if not fingerprint:
            continue
        cache_entries[key] = {'fingerprint': fingerprint}
        updated = True
    if updated:
        save_cache_entries(path=cache_path, entries=cache_entries, version=CACHE_VERSION)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    if not require_module(
        'pydoclint',
        install_hint='pydoclint not installed; install dev requirements to enable',
    ):
        return 1
    root = repo_root()
    targets = _resolve_targets(sys.argv[1:])
    if not targets:
        emit_line('No Python files to lint.')
        return 0
    batches = _target_batches(targets)
    cache_path: Optional[Path] = None
    cache_entries = None
    missing_batches = batches
    batch_fingerprints: Dict[str, str] = {}
    if _resolve_cache_enabled() and _can_cache_targets(root, targets):
        cache_path = _resolve_cache_path(root)
        cache_entries = load_cache_entries(cache_path, expected_version=CACHE_VERSION)
        if _all_batches_cached(root, targets, cache_entries):
            emit_check_skip('Pydoclint', reason='cache hit')
            return 0
        missing_batches, batch_fingerprints = _resolve_missing_batches(root, batches, cache_entries)
    code = _run_pydoclint_batches(root, missing_batches)
    if code == 0 and cache_path is not None and cache_entries is not None:
        _update_batch_caches(cache_path, cache_entries, missing_batches, batch_fingerprints)
    return code


if __name__ == '__main__':
    raise SystemExit(main())
