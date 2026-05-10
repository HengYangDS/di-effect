"""Portability-import policy check logic.

Responsibility: Implement core scan and fingerprinting logic for portability-imports.
Usage: Imported by policy execution, check scripts, and preflight cache modules.
Boundary: Repo scanning, AST analysis, and fingerprinting; no direct CLI interaction.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple

import di_effect_tooling.repo.python_portability.imports.policy as policy_state
from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.paths import safe_resolve
from di_effect_tooling.repo.paths.packages import package_src_paths
from di_effect_tooling.repo.policy.contracts.fingerprint import (
    compute_cache_key as fingerprint_cache_key,
)
from di_effect_tooling.repo.policy.contracts.fingerprint import (
    compute_path_fingerprint as fingerprint_path_fingerprint,
)
from di_effect_tooling.repo.python_portability.imports.cache import compute_repo_state
from di_effect_tooling.repo.python_portability.imports.cache import repo_state_scope
from di_effect_tooling.repo.runtime.arguments.namespace import require_runtime_namespace
from di_effect_tooling.repo.runtime.changed_scope.repo_state import RepoStateScope

# ============================================================================
# Types and Constants
# ============================================================================

PORTABILITY_IMPORT_DEFAULTS = require_runtime_namespace(policy_state.DEFAULTS)

# ============================================================================
# Public API
# ============================================================================


def resolve_scan_targets(
    root: Path,
    requested_paths: Optional[Sequence[Path]],
    *,
    package_roots: Optional[Sequence[Path]] = None,
    extra_paths: Optional[Sequence[str]] = None,
) -> List[Path]:
    """Resolve file or directory targets for portability-import scanning."""
    package_roots = package_src_paths(root) if package_roots is None else package_roots
    extra_paths = PORTABILITY_IMPORT_DEFAULTS.extra_paths if extra_paths is None else extra_paths
    if not requested_paths:
        targets: List[Path] = list(package_roots)
        for extra in extra_paths:
            extra_path = root / extra
            if extra_path.exists():
                targets.append(extra_path)
        return targets
    targets = []
    seen = set()
    for raw in requested_paths:
        candidate = raw if raw.is_absolute() else (root / raw)
        resolved = candidate.resolve()
        if not resolved.exists() or resolved in seen:
            continue
        seen.add(resolved)
        targets.append(resolved)
    return targets


def compute_fingerprint(
    root: Path,
    targets: Sequence[Path],
    package_targets: Sequence[Tuple[Path, Path]],
    script_path: Optional[Path] = None,
) -> Optional[str]:
    """Compute a stable fingerprint for a portability-import scan run."""
    input_paths = _iter_cache_input_paths(
        root,
        targets,
        package_targets,
        script_path=script_path,
    )
    return fingerprint_path_fingerprint(input_paths)


def compute_portability_repo_state(
    root: Path,
    targets: Sequence[Path],
    package_targets: Sequence[Tuple[Path, Path]],
    script_path: Path,
    env: Optional[Dict[str, str]] = None,
) -> Optional[dict]:
    """Compute repository-wide metadata state for cache-hit validation."""
    return compute_repo_state(
        root=root,
        targets=targets,
        package_targets=package_targets,
        cache_input_paths=PORTABILITY_IMPORT_DEFAULTS.portability_import_cache_input_paths,
        script_path=script_path,
        env=env,
    )


def portability_repo_state_scope(
    root: Path,
    targets: Sequence[Path],
    package_targets: Sequence[Tuple[Path, Path]],
    script_path: Path,
) -> RepoStateScope:
    """Return the portability-import repo-state scope with policy defaults bound."""
    return repo_state_scope(
        root=root,
        targets=targets,
        package_targets=package_targets,
        cache_input_paths=PORTABILITY_IMPORT_DEFAULTS.portability_import_cache_input_paths,
        script_path=script_path,
    )


def cache_key(targets: Sequence[Path]) -> str:
    """Return a stable cache key for a portability-import scan run."""
    return fingerprint_cache_key(targets)


# ============================================================================
# Private Helpers
# ============================================================================


def _iter_python_files(root: Path, target: Path) -> Iterable[Path]:
    return iter_repo_paths_by_suffix(root, paths=[target], suffixes=['.py'])


def _iter_scan_targets(root: Path, target: Path) -> Iterable[Path]:
    if target.is_file():
        if target.suffix == '.py':
            yield target
        return
    yield from _iter_python_files(root, target)


def _package_dir_for_path(
    path: Path,
    package_targets: Sequence[Tuple[Path, Path]],
) -> Optional[Path]:
    resolved = safe_resolve(path)
    for candidate_src, candidate_package_dir in package_targets:
        try:
            resolved.relative_to(candidate_src)
            return candidate_package_dir
        except ValueError:
            continue
    return None


def _collect_target_scan_inputs(
    root: Path,
    targets: Sequence[Path],
    package_targets: Sequence[Tuple[Path, Path]],
) -> Tuple[List[Path], Set[Path]]:
    input_paths: List[Path] = []
    package_dirs: Set[Path] = set()
    for target in targets:
        candidate_paths = (target,) if target.is_file() else _iter_scan_targets(root, target)
        for path in candidate_paths:
            if path.suffix != '.py':
                continue
            input_paths.append(path)
            package_dir = _package_dir_for_path(path, package_targets)
            if package_dir is not None:
                package_dirs.add(safe_resolve(package_dir))
    return input_paths, package_dirs


def _iter_cache_input_paths(
    root: Path,
    targets: Sequence[Path],
    package_targets: Sequence[Tuple[Path, Path]],
    script_path: Optional[Path] = None,
) -> List[Path]:
    inputs: List[Path] = []
    seen: Set[Path] = set()
    package_dirs: Set[Path] = set()

    def _add(path: Path) -> None:
        resolved = safe_resolve(path)
        if resolved in seen:
            return
        seen.add(resolved)
        inputs.append(resolved)

    target_inputs, package_dirs = _collect_target_scan_inputs(root, targets, package_targets)
    for path in target_inputs:
        _add(path)

    for package_dir in sorted(package_dirs):
        pyproject_path = package_dir / 'pyproject.toml'
        if pyproject_path.is_file():
            _add(pyproject_path)

    for rel_path in PORTABILITY_IMPORT_DEFAULTS.portability_import_cache_input_paths:
        candidate = root / rel_path
        if candidate.is_file():
            _add(candidate)

    if script_path is not None:
        _add(script_path)

    return sorted(inputs)
