"""Python 3.6 compatibility cache fingerprint inputs.

Responsibility: compute cache fingerprints for full-scope Python 3.6 compatibility checks.
Usage: import from the py36 CLI and policy runtime preflight.
Boundary: fingerprint input resolution only; compatibility validation stays in the CLI check.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple

import di_effect_tooling.repo.python_portability.py36 as py36_policy
from di_effect_core.runtime.fingerprints.content import digest_tokens
from di_effect_stdlib.io.paths import existing_files
from di_effect_tooling.repo.layout.githooks import GITHOOK_EXTENSIONLESS_SCAN_ROOTS
from di_effect_tooling.repo.layout.githooks import is_extensionless_githook_entrypoint_path
from di_effect_tooling.repo.paths.packages import package_src_paths
from di_effect_tooling.repo.policy.contracts.fingerprint import (
    compute_path_content_fingerprint as fingerprint_path_content_fingerprint,
)
from di_effect_tooling.repo.python_ast.files import iter_repo_python_paths
from di_effect_tooling.repo.runtime.paths.globs import matches_any_path_glob

# ============================================================================
# Types and Constants
# ============================================================================

CACHE_ENV = 'DI_EFFECT_PY36_COMPAT_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_PY36_COMPAT_CACHE_PATH'
CACHE_VERSION = 1
CACHE_KEY = 'py36_compat.full'
DEFAULT_CACHE_PATH = Path('var/cache/repo/py36_compat.json')

# ============================================================================
# Public API
# ============================================================================


def compute_py36_compat_fingerprint(
    root: Path,
    *,
    paths: Optional[Sequence[Path]] = None,
    changed_only: bool = False,
    base: Optional[str] = None,
    head: Optional[str] = None,
) -> Optional[str]:
    """Compute the full-scope Python 3.6 compatibility cache fingerprint."""
    if paths or changed_only or base or head:
        return None
    candidates = _iter_full_python_files(root, _collect_targets(root))
    fingerprint_paths = _py36_fingerprint_paths(root, candidates)
    scope_fingerprint = fingerprint_path_content_fingerprint(fingerprint_paths)
    if not scope_fingerprint:
        return None
    return digest_tokens(('py36_compat', str(CACHE_VERSION), scope_fingerprint))


# ============================================================================
# Private Helpers
# ============================================================================


def _collect_targets(root: Path) -> List[Path]:
    targets: List[Path] = []
    seen: Set[Path] = set()
    for path in package_src_paths(root):
        _append_target(path, seen, targets)
    for extra in py36_policy.PY36_COMPAT_EXTRA_ROOTS:
        path = root / extra
        if path.exists():
            _append_target(path, seen, targets)
    return targets


def _append_target(path: Path, seen: Set[Path], targets: List[Path]) -> None:
    resolved = path.resolve()
    if resolved in seen:
        return
    seen.add(resolved)
    targets.append(path)


def _iter_full_python_files(root: Path, targets: Sequence[Path]) -> List[Path]:
    candidates: List[Path] = []
    seen: Set[Path] = set()
    relative_dir_roots: List[Path] = []
    for target in targets:
        if target.is_dir():
            relative_dir_roots.append(target.resolve().relative_to(root.resolve()))
            continue
        _append_python_candidate(root, target.resolve(), seen, candidates)
    for path in iter_repo_python_paths(
        root,
        relative_dir_roots,
        include_extensionless_roots=GITHOOK_EXTENSIONLESS_SCAN_ROOTS,
    ):
        _append_python_candidate(root, path, seen, candidates)
    return candidates


def _append_python_candidate(
    root: Path,
    path: Path,
    seen: Set[Path],
    candidates: List[Path],
) -> None:
    resolved = path.resolve()
    rel = _format_fingerprint_path(resolved, root)
    if matches_any_path_glob(rel, py36_policy.PY36_COMPAT_EXCLUDE_GLOBS):
        return
    if not (resolved.suffix == '.py' or is_extensionless_githook_entrypoint_path(rel)):
        return
    if resolved in seen:
        return
    seen.add(resolved)
    candidates.append(path)


def _format_fingerprint_path(path: Path, root: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return str(path)


def _py36_fingerprint_paths(root: Path, candidates: Sequence[Path]) -> Tuple[Path, ...]:
    module_file = getattr(py36_policy, '__file__', None)
    return existing_files(
        (
            *candidates,
            root / py36_policy.PY36_COMPAT_POLICY_PATH,
            *((Path(str(module_file)),) if module_file else ()),
            Path(__file__),
        )
    )
