"""Module-dependency contract logic.

Responsibility: Implement core scan and fingerprinting logic for module-dependency contracts.
Usage: Imported by policy execution, check scripts, and preflight cache modules.
Boundary: Repo scanning, AST analysis, and fingerprinting; no direct CLI interaction.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple
from typing import Union
from typing import cast

import di_effect_tooling.repo.module.dependency_policy as module_dependency_contracts
from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.paths import safe_resolve
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo.module.dependency_policy import ModuleDependencyContract
from di_effect_tooling.repo.module.dependency_policy import ModuleDependencyPolicyState
from di_effect_tooling.repo.module.import_surface import module_name_for_path
from di_effect_tooling.repo.module.import_surface import package_name_for_module
from di_effect_tooling.repo.module.import_surface import resolve_module_file
from di_effect_tooling.repo.module.ownership import best_module_scope_for_relpath
from di_effect_tooling.repo.module.ownership import iter_scope_python_files
from di_effect_tooling.repo.paths.strings import relative_posix_path_or_empty
from di_effect_tooling.repo.policy.contracts.fingerprint import (
    compute_cache_key as fingerprint_cache_key,
)
from di_effect_tooling.repo.policy.contracts.fingerprint import (
    compute_path_fingerprint as fingerprint_path_fingerprint,
)
from di_effect_tooling.repo.python_ast.inspection import iter_import_targets

# ============================================================================
# Public API
# ============================================================================


def iter_governed_python_files(
    root: Path,
    requested_paths: Optional[Sequence[Path]] = None,
    *,
    scope_rows: Optional[Sequence[object]] = None,
) -> List[Path]:
    """Return governed Python files, optionally scoped to requested targets."""
    default_policy_state = (
        module_dependency_contracts.load_module_dependency_contracts(root)
        if scope_rows is None
        else None
    )
    resolved_scope_rows = _resolved_scope_rows(
        scope_rows,
        default_policy_state=default_policy_state,
    )
    if not requested_paths:
        files = iter_scope_python_files(root, resolved_scope_rows)
        return sorted(files, key=lambda path: path.as_posix())
    found = {}
    for raw in requested_paths:
        candidate = raw if raw.is_absolute() else (root / raw)
        if not candidate.exists():
            continue
        if candidate.is_file():
            rel = relative_posix_path_or_empty(root, candidate)
            if (
                candidate.suffix != '.py'
                or not rel
                or best_module_scope_for_relpath(rel, resolved_scope_rows) is None
            ):
                continue
            found.setdefault(rel, candidate)
            continue
        for path in iter_repo_paths_by_suffix(root, paths=[candidate], suffixes=['.py']):
            if not path.is_file():
                continue
            rel = relative_posix_path_or_empty(root, path)
            if not rel or best_module_scope_for_relpath(rel, resolved_scope_rows) is None:
                continue
            found.setdefault(rel, path)
    return [found[key] for key in sorted(found)]


def cache_key(paths: Sequence[Path]) -> str:
    """Return a stable cache key for a module-dependency scan run."""
    return fingerprint_cache_key(paths)


def compute_fingerprint(
    root: Path,
    governed_files: Sequence[Path],
    input_paths: Sequence[Path] = (),
    script_path: Optional[Path] = None,
) -> Optional[str]:
    """Compute a stable fingerprint for a module-dependency scan run."""
    inputs: List[Path] = []
    seen: Set[Path] = set()

    def _add(path: Path) -> None:
        resolved = safe_resolve(path)
        if resolved in seen:
            return
        seen.add(resolved)
        inputs.append(resolved)

    for path in governed_files:
        _add(path)
    for rel_path in input_paths:
        candidate = root / rel_path
        if candidate.is_file():
            _add(candidate)
    if script_path is not None:
        _add(script_path)

    return fingerprint_path_fingerprint(inputs)


def collect_module_scope_violations(
    root: Path,
    requested_paths: Optional[Sequence[Path]] = None,
    *,
    scope_rows: Optional[Sequence[object]] = None,
    allowed_target_ids_by_scope_id: Optional[Mapping[str, Set[str]]] = None,
) -> List[str]:
    """Collect same-assembly module dependency contract violations."""
    default_policy_state = (
        module_dependency_contracts.load_module_dependency_contracts(root)
        if scope_rows is None or allowed_target_ids_by_scope_id is None
        else None
    )
    return collect_module_scope_violations_for_files(
        root,
        iter_governed_python_files(
            root,
            requested_paths,
            scope_rows=_resolved_scope_rows(
                scope_rows,
                default_policy_state=default_policy_state,
            ),
        ),
        scope_rows=_resolved_scope_rows(
            scope_rows,
            default_policy_state=default_policy_state,
        ),
        allowed_target_ids_by_scope_id=_resolved_allowed_target_ids(
            allowed_target_ids_by_scope_id,
            default_policy_state=default_policy_state,
        ),
    )


def collect_module_scope_violations_for_files(
    root: Path,
    governed_files: Sequence[Path],
    *,
    scope_rows: Optional[Sequence[object]] = None,
    allowed_target_ids_by_scope_id: Optional[Mapping[str, Set[str]]] = None,
) -> List[str]:
    """Collect same-assembly module dependency violations for resolved files."""
    default_policy_state = (
        module_dependency_contracts.load_module_dependency_contracts(root)
        if scope_rows is None or allowed_target_ids_by_scope_id is None
        else None
    )
    resolved_scope_rows = _resolved_scope_rows(
        scope_rows,
        default_policy_state=default_policy_state,
    )
    resolved_allowed_target_ids = _resolved_allowed_target_ids(
        allowed_target_ids_by_scope_id,
        default_policy_state=default_policy_state,
    )
    violations: Set[str] = set()
    for path in governed_files:
        if not path.is_file():
            continue
        violations.update(
            _file_module_scope_violations(
                root,
                path,
                resolved_scope_rows=resolved_scope_rows,
                resolved_allowed_target_ids=resolved_allowed_target_ids,
            )
        )
    return sorted(violations)


# ============================================================================
# Private Helpers
# ============================================================================


def _scope_for_relpath(
    rel_path: str,
    scope_rows: Optional[Sequence[object]] = None,
) -> Optional[ModuleDependencyContract]:
    return cast(
        Optional[ModuleDependencyContract],
        best_module_scope_for_relpath(rel_path, _resolved_scope_rows(scope_rows)),
    )


def _resolved_scope_rows(
    scope_rows: Optional[Sequence[object]] = None,
    *,
    default_policy_state: Optional[ModuleDependencyPolicyState] = None,
) -> Sequence[ModuleDependencyContract]:
    if scope_rows is not None:
        return cast(Sequence[ModuleDependencyContract], scope_rows)
    if default_policy_state is not None:
        return default_policy_state.scope_rows
    return cast(
        Sequence[ModuleDependencyContract],
        module_dependency_contracts.MODULE_DEPENDENCY_SCOPE_ROWS,
    )


def _resolved_allowed_target_ids(
    allowed_target_ids_by_scope_id: Optional[Mapping[str, Set[str]]] = None,
    *,
    default_policy_state: Optional[ModuleDependencyPolicyState] = None,
) -> Mapping[str, Set[str]]:
    if allowed_target_ids_by_scope_id is not None:
        return allowed_target_ids_by_scope_id
    if default_policy_state is not None:
        return {
            scope_id: set(target_ids)
            for scope_id, target_ids in default_policy_state.allowed_target_ids_by_scope_id.items()
        }
    default_allowed_target_ids = cast(
        Mapping[str, Sequence[str]],
        module_dependency_contracts.MODULE_DEPENDENCY_ALLOWED_TARGET_IDS_BY_SCOPE_ID,
    )
    return {
        scope_id: set(target_ids) for scope_id, target_ids in default_allowed_target_ids.items()
    }


def _file_module_scope_violations(
    root: Path,
    path: Path,
    *,
    resolved_scope_rows: Sequence[object],
    resolved_allowed_target_ids: Mapping[str, Set[str]],
) -> Set[str]:
    if not path.is_file():
        return set()
    source_context = _source_scope_context(
        root,
        path,
        resolved_scope_rows=resolved_scope_rows,
        resolved_allowed_target_ids=resolved_allowed_target_ids,
    )
    if source_context is None:
        return set()
    if isinstance(source_context, set):
        return source_context
    rel, source_scope, allowed_target_ids = source_context
    text = read_text(path, encoding='utf-8', errors='ignore')
    if 'import' not in text:
        return set()
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return set()
    violations: Set[str] = set()
    for target in iter_import_targets(tree):
        violation = _target_module_scope_violation(
            root,
            rel,
            target.module,
            target.lineno,
            source_scope=source_scope,
            allowed_target_ids=allowed_target_ids,
            resolved_scope_rows=resolved_scope_rows,
        )
        if violation is not None:
            violations.add(violation)
    return violations


def _source_scope_context(
    root: Path,
    path: Path,
    *,
    resolved_scope_rows: Sequence[object],
    resolved_allowed_target_ids: Mapping[str, Set[str]],
) -> Optional[Union[Set[str], Tuple[str, ModuleDependencyContract, Set[str]]]]:
    rel = relative_posix_path_or_empty(root, path)
    if not rel:
        return None
    source_scope = _scope_for_relpath(rel, resolved_scope_rows)
    if source_scope is None:
        return None
    source_module = module_name_for_path(root, path)
    if source_module is None:
        return {f'{rel}:1: source module name could not be resolved; check owned path coverage'}
    source_assembly = package_name_for_module(source_module)
    if source_assembly != source_scope.assembly:
        return {
            (
                f'{rel}:1: source assembly mismatch for "{source_module}"; expected {source_scope.assembly} from '
                'module dependency contracts'
            )
        }
    allowed_target_ids = resolved_allowed_target_ids.get(source_scope.module_scope_id)
    if allowed_target_ids is None:
        return {
            (
                f'{rel}:1: allowed dependency contract is missing for "{source_scope.module_scope_id}"; '
                'update module_dependency_contracts.toml [module_scope]'
            )
        }
    return rel, source_scope, allowed_target_ids


def _target_module_scope_violation(
    root: Path,
    rel: str,
    target_module_name: str,
    lineno: int,
    *,
    source_scope: ModuleDependencyContract,
    allowed_target_ids: Set[str],
    resolved_scope_rows: Sequence[object],
) -> Optional[str]:
    target_file = resolve_module_file(root, target_module_name)
    if target_file is None:
        return None
    target_rel = relative_posix_path_or_empty(root, target_file)
    if not target_rel:
        return None
    target_module = module_name_for_path(root, target_file) or target_module_name
    target_assembly = package_name_for_module(target_module)
    if target_assembly != source_scope.assembly:
        return None
    target_scope = _scope_for_relpath(
        target_rel,
        resolved_scope_rows,
    )
    if target_scope is None:
        return (
            f'{rel}:{lineno}: target module scope is undefined for "{target_module}" in {source_scope.assembly}; '
            'update module_dependency_contracts.toml [module_scope]'
        )
    if target_scope.module_scope_id == source_scope.module_scope_id:
        return None
    if target_scope.module_scope_id in allowed_target_ids:
        return None
    return f'{rel}:{lineno}: module dependency contract violation for "{source_scope.module_scope}" ({source_scope.module_scope_id}): {target_scope.module_scope} ({target_scope.module_scope_id}) via {target_module}'
