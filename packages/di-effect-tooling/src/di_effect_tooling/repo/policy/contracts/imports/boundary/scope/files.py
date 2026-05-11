"""Import-boundary scan scope resolution."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence

from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_tooling.git.commands.files import git_ls_files
from di_effect_tooling.repo.policy.contracts.imports.boundary.paths.normalization import (
    normalize_rel_paths,
)
from di_effect_tooling.repo.policy.contracts.imports.boundary.paths.normalization import (
    safe_resolve,
)
from di_effect_tooling.repo.policy.contracts.imports.boundary.policy.state import (
    scan_roots as policy_scan_roots,
)
from di_effect_tooling.repo.runtime.changed_scope.scope_materialization import (
    resolve_effective_changed_scope_paths,
)
from di_effect_tooling.repo.runtime.policy.paths import normalize_rel_path

# ============================================================================
# Public API
# ============================================================================


def resolve_boundary_files(
    root: Path,
    env: Optional[Mapping[str, str]] = None,
    *,
    scan_roots: Optional[Sequence[str]] = None,
) -> List[Path]:
    """Return the concrete import-boundary scan scope for one run."""
    roots = policy_scan_roots() if scan_roots is None else scan_roots
    return list(iter_boundary_files(root, env=env, scan_roots=roots))


def load_manifest_changed_files(
    root: Path,
    env: Optional[Mapping[str, str]] = None,
) -> Optional[List[str]]:
    """Load changed-file scope from control-plane transport or git helper."""
    changed_scope = resolve_effective_changed_scope_paths(
        root,
        env=env,
        include_untracked=False,
    )
    if changed_scope is not None:
        return normalize_rel_paths(changed_scope)
    return None


def matches_scan_root(rel_path: str, scan_roots: Sequence[str]) -> bool:
    """Return whether one repo-relative path falls under scan roots."""
    for root in scan_roots:
        prefix = normalize_rel_path(str(root))
        if not prefix:
            continue
        if rel_path == prefix or rel_path.startswith(prefix + '/'):
            return True
    return False


def filter_boundary_paths(
    root: Path,
    rel_paths: Iterable[str],
    *,
    scan_roots: Sequence[str],
) -> List[Path]:
    """Return existing Python files within import-boundary scan roots."""
    selected: List[Path] = []
    seen = set()
    for rel in normalize_rel_paths(rel_paths):
        if not rel.endswith('.py') or not matches_scan_root(rel, scan_roots):
            continue
        path = root / rel
        if not path.is_file():
            continue
        resolved = safe_resolve(path)
        if resolved in seen:
            continue
        seen.add(resolved)
        selected.append(path)
    return selected


def resolve_manifest_boundary_files(
    root: Path,
    env: Optional[Mapping[str, str]] = None,
    *,
    scan_roots: Sequence[str],
) -> Optional[List[Path]]:
    """Return changed-scope boundary files when a policy manifest is available."""
    changed = load_manifest_changed_files(root, env=env)
    if changed is None:
        return None
    return filter_boundary_paths(root, changed, scan_roots=scan_roots)


def can_use_git_file_listing(root: Path) -> bool:
    """Return whether git-relative path listing is safe for the selected root."""
    return (root / '.git').exists()


def iter_full_boundary_files(
    root: Path,
    *,
    scan_roots: Sequence[str],
) -> Iterable[Path]:
    """Iterate full repository files scanned by the import-boundary guard."""
    if can_use_git_file_listing(root):
        git_paths = git_ls_files(
            root,
            list(scan_roots),
            include_untracked=True,
            suffixes=('.py',),
        )
        if git_paths is not None:
            seen = set()
            for path in git_paths:
                if not path.is_file():
                    continue
                resolved = safe_resolve(path)
                if resolved in seen:
                    continue
                seen.add(resolved)
                yield path
            return
    for rel in scan_roots:
        base = root / rel
        if not base.exists():
            continue
        for path in iter_repo_paths_by_suffix(base, suffixes=['.py']):
            yield path


def iter_boundary_files(
    root: Path,
    env: Optional[Mapping[str, str]] = None,
    *,
    scan_roots: Sequence[str],
) -> Iterable[Path]:
    """Iterate repository files scanned by the import-boundary guard."""
    manifest_paths = resolve_manifest_boundary_files(root, env=env, scan_roots=scan_roots)
    if manifest_paths is not None:
        for path in manifest_paths:
            yield path
        return
    for path in iter_full_boundary_files(root, scan_roots=scan_roots):
        yield path
