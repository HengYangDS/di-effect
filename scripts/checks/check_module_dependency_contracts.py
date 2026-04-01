"""Validate module dependency contracts for same-assembly imports."""

# ============================================================================
# Imports
# ============================================================================

import ast
import hashlib
import sys
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set

from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_skip
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.import_surface_analysis import module_name_for_path
from di_effect_tooling.repo.import_surface_analysis import package_name_for_module
from di_effect_tooling.repo.import_surface_analysis import resolve_module_file
from di_effect_tooling.repo.module_dependency_contracts_policy import (
    MODULE_DEPENDENCY_ALLOWED_TARGET_IDS_BY_SCOPE_ID,
)
from di_effect_tooling.repo.module_dependency_contracts_policy import (
    MODULE_DEPENDENCY_CONTRACTS_POLICY_PATH,
)
from di_effect_tooling.repo.module_dependency_contracts_policy import MODULE_DEPENDENCY_SCOPE_ROWS
from di_effect_tooling.repo.module_scope_analysis import best_module_scope_for_relpath
from di_effect_tooling.repo.module_scope_analysis import iter_scope_python_files
from di_effect_tooling.repo.python_ast_scan import iter_import_targets
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.workflow.cache import load_cache_entries
from di_effect_tooling.workflow.cache import resolve_cache_enabled as workflow_resolve_cache_enabled
from di_effect_tooling.workflow.cache import resolve_cache_path as workflow_resolve_cache_path
from di_effect_tooling.workflow.cache import save_cache_entries

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

_ORDERED_SCOPE_ROWS = tuple(MODULE_DEPENDENCY_SCOPE_ROWS)
_ALLOWED_TARGET_IDS_BY_SCOPE_ID = {
    scope_id: set(target_ids)
    for scope_id, target_ids in MODULE_DEPENDENCY_ALLOWED_TARGET_IDS_BY_SCOPE_ID.items()
}
CACHE_ENV = 'DI_EFFECT_MODULE_DEPENDENCY_CONTRACTS_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_MODULE_DEPENDENCY_CONTRACTS_CACHE_PATH'
CACHE_VERSION = 1
DEFAULT_CACHE_PATH = Path('var/cache/repo/module_dependency_contracts.json')
_CACHE_INPUT_PATHS = (
    Path(MODULE_DEPENDENCY_CONTRACTS_POLICY_PATH),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/import_surface_analysis.py'),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/module_dependency_contracts_policy.py'
    ),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/module_scope_analysis.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/python_ast_scan.py'),
)

# ============================================================================
# Helpers
# ============================================================================


def _safe_resolve(path: Path) -> Path:
    """Resolve a path and fall back to the raw path on failure."""
    try:
        return path.resolve()
    except OSError:
        return path


def _resolve_cache_enabled() -> bool:
    """Return whether module-dependency caching is enabled."""
    return workflow_resolve_cache_enabled(value=None, env_name=CACHE_ENV, default=False)


def _resolve_cache_path(root: Path) -> Path:
    """Return the module-dependency cache path."""
    return workflow_resolve_cache_path(
        root=root,
        value=None,
        env_name=CACHE_PATH_ENV,
        default_path=DEFAULT_CACHE_PATH,
    )


def _cache_key(paths: Sequence[Path]) -> str:
    """Return a stable cache key for one governed file set."""
    normalized = sorted(_safe_resolve(path).as_posix() for path in paths)
    return hashlib.sha256('\n'.join(normalized).encode('utf-8')).hexdigest()


def _iter_cache_input_paths(root: Path, governed_files: Sequence[Path]) -> List[Path]:
    """Return cache inputs for one module-dependency run."""
    inputs: List[Path] = []
    seen: Set[Path] = set()

    def _add(path: Path) -> None:
        resolved = _safe_resolve(path)
        if resolved in seen:
            return
        seen.add(resolved)
        inputs.append(resolved)

    for path in governed_files:
        _add(path)
    for rel_path in _CACHE_INPUT_PATHS:
        candidate = root / rel_path
        if candidate.is_file():
            _add(candidate)
    _add(Path(__file__))
    return sorted(inputs)


def _compute_fingerprint(root: Path, governed_files: Sequence[Path]) -> Optional[str]:
    """Return a fingerprint for one module-dependency run."""
    tokens: List[str] = []
    for path in _iter_cache_input_paths(root, governed_files):
        try:
            stat = path.stat()
        except OSError:
            return None
        tokens.append('{0}:{1}:{2}'.format(path.as_posix(), stat.st_mtime_ns, stat.st_size))
    if not tokens:
        return None
    return hashlib.sha256('\n'.join(tokens).encode('utf-8')).hexdigest()


def _update_cache(
    cache_path: Path,
    cache_entries: dict,
    governed_files: Sequence[Path],
    fingerprint: str,
) -> None:
    """Persist one successful module-dependency fingerprint."""
    cache_entries[_cache_key(governed_files)] = {'fingerprint': fingerprint}
    save_cache_entries(path=cache_path, entries=cache_entries, version=CACHE_VERSION)


def _scope_for_relpath(rel_path: str):
    """Return the best matching governed module scope for one repo-relative path."""
    return best_module_scope_for_relpath(rel_path, _ORDERED_SCOPE_ROWS)


def _normalize_rel(root: Path, path: Path) -> str:
    """Return normalized repo-relative path string."""
    try:
        rel = path.resolve().relative_to(root.resolve())
    except ValueError:
        return ''
    return rel.as_posix()


def _iter_governed_python_files(
    root: Path,
    requested_paths: Optional[Sequence[Path]] = None,
) -> Iterable[Path]:
    """Yield governed Python files, optionally scoped to requested targets."""
    if not requested_paths:
        files = iter_scope_python_files(root, _ORDERED_SCOPE_ROWS)
        return sorted(files, key=lambda path: path.as_posix())
    found: Dict[str, Path] = {}
    for raw in requested_paths:
        candidate = raw if raw.is_absolute() else (root / raw)
        if not candidate.exists():
            continue
        if candidate.is_file():
            rel = _normalize_rel(root, candidate)
            if candidate.suffix != '.py' or not rel or _scope_for_relpath(rel) is None:
                continue
            found.setdefault(rel, candidate)
            continue
        for path in iter_repo_paths_by_suffix(root, paths=[candidate], suffixes=['.py']):
            rel = _normalize_rel(root, path)
            if not rel or _scope_for_relpath(rel) is None:
                continue
            found.setdefault(rel, path)
    return [found[key] for key in sorted(found)]


def _collect_module_scope_violations(
    root: Path,
    requested_paths: Optional[Sequence[Path]] = None,
) -> List[str]:
    """Collect same-assembly module dependency contract violations."""
    return _collect_module_scope_violations_for_files(
        root,
        _iter_governed_python_files(root, requested_paths),
    )


def _collect_module_scope_violations_for_files(
    root: Path,
    governed_files: Sequence[Path],
) -> List[str]:
    """Collect same-assembly module dependency violations for resolved files."""
    violations: Set[str] = set()
    for path in governed_files:
        rel = path.relative_to(root).as_posix()
        source_scope = _scope_for_relpath(rel)
        if source_scope is None:
            continue
        source_module = module_name_for_path(root, path)
        if source_module is None:
            violations.add(
                '{0}:1: source module name could not be resolved; check owned path coverage'.format(
                    rel
                )
            )
            continue
        source_assembly = package_name_for_module(source_module)
        if source_assembly != source_scope.assembly:
            violations.add(
                (
                    '{0}:1: source assembly mismatch for "{1}"; expected {2} from '
                    'module dependency contracts'
                ).format(
                    rel,
                    source_module,
                    source_scope.assembly,
                )
            )
            continue
        allowed_target_ids = _ALLOWED_TARGET_IDS_BY_SCOPE_ID.get(source_scope.module_scope_id)
        if allowed_target_ids is None:
            violations.add(
                (
                    '{0}:1: allowed dependency contract is missing for "{1}"; '
                    'update module_dependency_contracts.toml [module_scope]'
                ).format(
                    rel,
                    source_scope.module_scope_id,
                )
            )
            continue
        text = read_text(path, encoding='utf-8', errors='ignore')
        try:
            tree = ast.parse(text)
        except SyntaxError:
            continue
        for target in iter_import_targets(tree):
            target_file = resolve_module_file(root, target.module)
            if target_file is None:
                continue
            target_module = module_name_for_path(root, target_file) or target.module
            target_assembly = package_name_for_module(target_module)
            if target_assembly != source_scope.assembly:
                continue
            target_rel = target_file.relative_to(root).as_posix()
            target_scope = _scope_for_relpath(target_rel)
            if target_scope is None:
                violations.add(
                    (
                        '{0}:{1}: target module scope is undefined for "{2}" in {3}; '
                        'update module_dependency_contracts.toml [module_scope]'
                    ).format(
                        rel,
                        target.lineno,
                        target_module,
                        source_scope.assembly,
                    )
                )
                continue
            if target_scope.module_scope_id == source_scope.module_scope_id:
                continue
            if target_scope.module_scope_id in allowed_target_ids:
                continue
            violations.add(
                (
                    '{0}:{1}: module dependency contract violation for "{2}" ({3}): '
                    '{4} ({5}) via {6}'
                ).format(
                    rel,
                    target.lineno,
                    source_scope.module_scope,
                    source_scope.module_scope_id,
                    target_scope.module_scope,
                    target_scope.module_scope_id,
                    target_module,
                )
            )
    return sorted(violations)


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[Sequence[str]] = None) -> int:
    """CLI entrypoint."""
    requested_paths = [Path(item) for item in list(argv or sys.argv[1:])]
    root = repo_root()
    governed_files = list(_iter_governed_python_files(root, requested_paths or None))
    cache_path: Optional[Path] = None
    cache_entries = None
    fingerprint: Optional[str] = None
    if _resolve_cache_enabled():
        cache_path = _resolve_cache_path(root)
        cache_entries = load_cache_entries(cache_path, expected_version=CACHE_VERSION)
        fingerprint = _compute_fingerprint(root, governed_files)
        cached = cache_entries.get(_cache_key(governed_files), {}) if fingerprint else {}
        if fingerprint and isinstance(cached, dict) and cached.get('fingerprint') == fingerprint:
            emit_check_skip('Module dependency contracts', reason='cache hit')
            return 0
    violations = _collect_module_scope_violations(root, requested_paths or None)
    if not violations:
        if cache_path is not None and cache_entries is not None and fingerprint:
            _update_cache(cache_path, cache_entries, governed_files, fingerprint)
        emit_check_success('Module dependency contracts')
        return 0
    emit_check_failure_report(
        'Module dependency contracts',
        issues=violations,
        hint='update module_dependency_contracts.toml [module_scope] or move imports to an allowed scope',
    )
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
