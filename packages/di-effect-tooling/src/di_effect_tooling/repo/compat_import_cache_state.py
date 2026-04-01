"""Compat-import cache repo-state helpers.

Responsibility: Build cheap repo-state summaries for compat-import cache hits.
Usage: Call compute_repo_state() before expensive fingerprint scans.
Boundary: Only reads git/worktree state and target metadata; never mutates cache state.
"""

# ============================================================================
# Imports
# ============================================================================

import hashlib
import os
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple

from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.git.commands import git_head_sha

# ============================================================================
# Exports
# ============================================================================

__all__ = ['compute_repo_state']

# ============================================================================
# Types and Constants
# ============================================================================

RepoState = Dict[str, str]
TargetScope = Tuple[Set[str], Set[str]]
StaticScope = Tuple[Set[str], Set[str]]
_CHANGED_FILES_MANIFEST_ENV = 'DI_EFFECT_CHANGED_FILES_MANIFEST'

# ============================================================================
# Public API
# ============================================================================


def compute_repo_state(
    *,
    root: Path,
    targets: Sequence[Path],
    package_targets: Sequence[Tuple[Path, Path]],
    cache_input_paths: Sequence[Path],
    script_path: Path,
    env: Optional[Mapping[str, str]] = None,
) -> Optional[RepoState]:
    """Return a cheap repo-state summary for compat-import cache checks.

    Args:
        root (Path): Repository root.
        targets (Sequence[Path]): Scan targets selected for the compat check.
        package_targets (Sequence[Tuple[Path, Path]]): Package src/package-dir pairs.
        cache_input_paths (Sequence[Path]): Static policy inputs that affect the scan.
        script_path (Path): Entry script path for the compat check.
        env (Optional[Mapping[str, str]]): Optional env override for changed-file manifests.

    Returns:
        Optional[RepoState]: Repo-state summary for cache comparison, or None on failure.
    """
    head_sha = git_head_sha(root)
    if not head_sha:
        return None

    changed_paths = _load_changed_scope(root, env=env)
    if changed_paths is None:
        return None

    target_files, target_dirs = _build_target_scope(root, targets)
    static_paths, package_pyprojects = _build_static_scope(
        root=root,
        cache_input_paths=cache_input_paths,
        package_targets=package_targets,
        script_path=script_path,
    )
    dirty_hash = _hash_relevant_dirty_paths(
        root=root,
        changed_paths=changed_paths,
        static_paths=static_paths,
        package_pyprojects=package_pyprojects,
        target_files=target_files,
        target_dirs=target_dirs,
    )
    if dirty_hash is None:
        return None
    return {'head': head_sha, 'dirty': dirty_hash}


# ============================================================================
# Private Helpers
# ============================================================================


def _safe_resolve(path: Path) -> Path:
    """Resolve one path and fall back to the raw value when resolution fails.

    Args:
        path (Path): Path to resolve.

    Returns:
        Path: Resolved path or the original path when resolution fails.
    """
    try:
        return path.resolve()
    except OSError:
        return path


def _normalize_rel_paths(items: Iterable[str]) -> List[str]:
    """Return normalized ordered repo-relative paths.

    Args:
        items (Iterable[str]): Candidate repo-relative path strings.

    Returns:
        List[str]: Normalized repo-relative paths without duplicates.
    """
    normalized: List[str] = []
    seen = set()
    for raw in items:
        token = str(raw or '').strip().replace('\\', '/').lstrip('./')
        if not token or token in seen:
            continue
        seen.add(token)
        normalized.append(token)
    return normalized


def _load_changed_scope(
    root: Path,
    env: Optional[Mapping[str, str]] = None,
) -> Optional[List[str]]:
    """Return changed-file scope from manifest env or git working tree.

    Args:
        root (Path): Repository root.
        env (Optional[Mapping[str, str]]): Optional env override for manifest lookup.

    Returns:
        Optional[List[str]]: Normalized changed-file paths or None on failure.
    """
    env_mapping = os.environ if env is None else env
    manifest = _resolve_manifest_path(root, env_mapping)
    if manifest is None or env is None:
        return _load_changed_scope_from_git(root)
    return _load_changed_scope_from_manifest(manifest)


def _resolve_manifest_path(root: Path, env: Mapping[str, str]) -> Optional[Path]:
    """Resolve the changed-files manifest path from one env mapping.

    Args:
        root (Path): Repository root.
        env (Mapping[str, str]): Env mapping that may define the manifest path.

    Returns:
        Optional[Path]: Manifest path when configured and present on disk.
    """
    raw = str(env.get(_CHANGED_FILES_MANIFEST_ENV, '') or '').strip()
    if not raw:
        return None
    candidate = Path(raw)
    manifest = candidate if candidate.is_absolute() else (root / candidate)
    return manifest if manifest.is_file() else None


def _load_changed_scope_from_manifest(manifest: Path) -> Optional[List[str]]:
    """Return changed-file scope read directly from one manifest file.

    Args:
        manifest (Path): Manifest file that lists changed repo-relative paths.

    Returns:
        Optional[List[str]]: Normalized changed-file paths or None on read failure.
    """
    try:
        content = manifest.read_text(encoding='utf-8', errors='replace')
    except OSError:
        return None
    return _normalize_rel_paths(content.splitlines())


def _load_changed_scope_from_git(root: Path) -> Optional[List[str]]:
    """Return changed-file scope from git helper resolution.

    Args:
        root (Path): Repository root.

    Returns:
        Optional[List[str]]: Normalized changed-file paths or None on git failure.
    """
    changed = git_changed_files(root, base=None, head=None, include_untracked=True)
    if changed is None:
        return None
    return _normalize_rel_paths(changed)


def _repo_relative_path(path: Path, root: Path) -> Optional[str]:
    """Return one normalized repo-relative path when possible.

    Args:
        path (Path): Candidate path within the repository.
        root (Path): Repository root.

    Returns:
        Optional[str]: Repo-relative path when the input is under the repo root.
    """
    resolved_root = _safe_resolve(root)
    resolved_path = _safe_resolve(path)
    try:
        return resolved_path.relative_to(resolved_root).as_posix()
    except ValueError:
        try:
            return path.relative_to(root).as_posix()
        except ValueError:
            return None


def _build_target_scope(root: Path, targets: Sequence[Path]) -> TargetScope:
    """Return repo-relative file and directory scope for one target selection.

    Args:
        root (Path): Repository root.
        targets (Sequence[Path]): Requested scan targets.

    Returns:
        TargetScope: Repo-relative Python file paths and directory prefixes.
    """
    target_files: Set[str] = set()
    target_dirs: Set[str] = set()
    for target in targets:
        rel = _repo_relative_path(target, root)
        if rel is None:
            continue
        if target.is_file():
            if target.suffix == '.py':
                target_files.add(rel)
            continue
        target_dirs.add(rel.rstrip('/'))
    return target_files, target_dirs


def _build_static_scope(
    *,
    root: Path,
    cache_input_paths: Sequence[Path],
    package_targets: Sequence[Tuple[Path, Path]],
    script_path: Path,
) -> StaticScope:
    """Return repo-relative static paths that affect compat-import results.

    Args:
        root (Path): Repository root.
        cache_input_paths (Sequence[Path]): Static policy inputs for compat-import checks.
        package_targets (Sequence[Tuple[Path, Path]]): Package src/package-dir pairs.
        script_path (Path): Entry script path for the compat-import check.

    Returns:
        StaticScope: Static policy paths and package pyproject paths.
    """
    static_scope = set(_normalize_rel_paths(path.as_posix() for path in cache_input_paths))
    script_rel = _repo_relative_path(script_path, root)
    if script_rel is not None:
        static_scope.add(script_rel)
    return static_scope, _package_pyprojects(root, package_targets)


def _package_pyprojects(root: Path, package_targets: Sequence[Tuple[Path, Path]]) -> Set[str]:
    """Return package pyproject.toml paths that affect one compat scan.

    Args:
        root (Path): Repository root.
        package_targets (Sequence[Tuple[Path, Path]]): Package src/package-dir pairs.

    Returns:
        Set[str]: Repo-relative package pyproject.toml paths.
    """
    package_pyprojects: Set[str] = set()
    for _package_src, package_dir in package_targets:
        rel = _repo_relative_path(package_dir / 'pyproject.toml', root)
        if rel is not None:
            package_pyprojects.add(rel)
    return package_pyprojects


def _hash_relevant_dirty_paths(
    *,
    root: Path,
    changed_paths: Sequence[str],
    static_paths: Set[str],
    package_pyprojects: Set[str],
    target_files: Set[str],
    target_dirs: Set[str],
) -> Optional[str]:
    """Return the hash of repo-state tokens that can change compat-import results.

    Args:
        root (Path): Repository root.
        changed_paths (Sequence[str]): Changed repo-relative paths from git or manifest.
        static_paths (Set[str]): Static repo-relative inputs for the compat-import check.
        package_pyprojects (Set[str]): Package pyproject.toml inputs for the scan.
        target_files (Set[str]): Repo-relative Python file targets.
        target_dirs (Set[str]): Repo-relative directory targets.

    Returns:
        Optional[str]: Hash of relevant dirty tokens or None on stat failure.
    """
    tokens: List[str] = []
    for rel in _normalize_rel_paths(changed_paths):
        if not _is_relevant_path(
            rel,
            static_paths=static_paths,
            package_pyprojects=package_pyprojects,
            target_files=target_files,
            target_dirs=target_dirs,
        ):
            continue
        token = _dirty_token(root, rel)
        if token is None:
            return None
        tokens.append(token)
    payload = '\n'.join(sorted(tokens)).encode('utf-8')
    return hashlib.sha256(payload).hexdigest()


def _is_relevant_path(
    rel: str,
    *,
    static_paths: Set[str],
    package_pyprojects: Set[str],
    target_files: Set[str],
    target_dirs: Set[str],
) -> bool:
    """Return whether one changed path can affect compat-import results.

    Args:
        rel (str): Repo-relative changed path.
        static_paths (Set[str]): Static repo-relative inputs for the compat-import check.
        package_pyprojects (Set[str]): Package pyproject.toml inputs for the scan.
        target_files (Set[str]): Repo-relative Python file targets.
        target_dirs (Set[str]): Repo-relative directory targets.

    Returns:
        bool: True when the changed path can alter compat-import results.
    """
    if rel in static_paths or rel in package_pyprojects or rel in target_files:
        return True
    return rel.endswith('.py') and any(
        rel == prefix or rel.startswith(prefix + '/') for prefix in target_dirs
    )


def _dirty_token(root: Path, rel: str) -> Optional[str]:
    """Return the cache token for one changed repo-relative path.

    Args:
        root (Path): Repository root.
        rel (str): Repo-relative changed path.

    Returns:
        Optional[str]: Cache token for the changed path or None on stat failure.
    """
    candidate = root / rel
    if candidate.is_file():
        try:
            stat = candidate.stat()
        except OSError:
            return None
        return '{0}:{1}:{2}'.format(rel, stat.st_mtime_ns, stat.st_size)
    return '{0}:missing'.format(rel)
