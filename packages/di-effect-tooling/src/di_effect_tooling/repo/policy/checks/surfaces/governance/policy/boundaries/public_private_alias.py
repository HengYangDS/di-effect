"""Public/private alias-boundary cache inputs.

Responsibility: resolve the full scan scope and cache fingerprint for the public/private
alias-boundary check without importing the CLI surface.
Usage: import from the CLI check and policy runtime preflight.
Boundary: path selection and fingerprinting only; AST alias validation stays in the CLI.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_core.runtime.fingerprints.content import digest_tokens
from di_effect_stdlib.io.paths import existing_files
from di_effect_tooling.git.commands.files import git_ls_files
from di_effect_tooling.repo.layout.githooks import GITHOOK_EXTENSIONLESS_ENTRYPOINT_PATHS
from di_effect_tooling.repo.layout.githooks import GITHOOK_EXTENSIONLESS_SCAN_ROOTS
from di_effect_tooling.repo.paths.strings import relative_posix_path_or_empty
from di_effect_tooling.repo.policy.contracts.fingerprint import compute_path_fingerprint
from di_effect_tooling.repo.python_ast.files import has_python_shebang
from di_effect_tooling.repo.python_ast.files import iter_repo_python_paths

# ============================================================================
# Types and Constants
# ============================================================================

CACHE_ENV = 'DI_EFFECT_PUBLIC_PRIVATE_ALIAS_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_PUBLIC_PRIVATE_ALIAS_CACHE_PATH'
CACHE_VERSION = 1
CACHE_KEY = 'public_private_alias_boundary.full'
DEFAULT_CACHE_PATH = Path('var/cache/repo/public_private_alias_boundary.json')
SCAN_ROOTS = (
    Path('packages'),
    Path('tests'),
    Path('tools'),
    Path('examples'),
    Path('.githooks'),
)
SCAN_SUFFIXES = ('.py',)
_GIT_SCAN_PATHSPECS = tuple(path.as_posix() for path in SCAN_ROOTS)
_GIT_EXTENSIONLESS_GITHOOK_PATHSPECS = tuple(
    path.as_posix() for path in GITHOOK_EXTENSIONLESS_ENTRYPOINT_PATHS
)
_CLI_ENTRYPOINT_PATH = Path(
    'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/'
    'governance/policy/boundaries/public_private_alias.py'
)

# ============================================================================
# Public API
# ============================================================================


def resolve_public_private_alias_scan_paths(root: Path) -> List[Path]:
    """Return the full policy scan scope for public/private alias validation."""
    if not (root / '.git').exists():
        return _iter_filesystem_scan_paths(root)
    git_python_paths = git_ls_files(
        root,
        _GIT_SCAN_PATHSPECS,
        include_untracked=True,
        suffixes=SCAN_SUFFIXES,
    )
    git_githook_paths = git_ls_files(
        root,
        _GIT_EXTENSIONLESS_GITHOOK_PATHSPECS,
        include_untracked=True,
        suffixes=None,
    )
    if git_python_paths is None or git_githook_paths is None:
        return _iter_filesystem_scan_paths(root)
    found: Dict[str, Path] = {}
    for path in git_python_paths:
        rel = relative_posix_path_or_empty(root, path)
        if not rel:
            continue
        found[rel] = path
    for path in git_githook_paths:
        rel = relative_posix_path_or_empty(root, path)
        if not rel or not has_python_shebang(path):
            continue
        found.setdefault(rel, path)
    return [found[key] for key in sorted(found)]


def compute_public_private_alias_fingerprint(root: Path) -> Optional[str]:
    """Return a fingerprint for full-scope public/private alias-boundary inputs."""
    scope_fingerprint = compute_path_fingerprint(_public_private_alias_fingerprint_paths(root))
    if not scope_fingerprint:
        return None
    return digest_tokens(('public_private_alias_boundary', str(CACHE_VERSION), scope_fingerprint))


# ============================================================================
# Private Helpers
# ============================================================================


def _iter_filesystem_scan_paths(root: Path) -> List[Path]:
    return sorted(
        iter_repo_python_paths(
            root,
            SCAN_ROOTS,
            include_extensionless_roots=GITHOOK_EXTENSIONLESS_SCAN_ROOTS,
        ),
        key=lambda item: item.as_posix(),
    )


def _public_private_alias_fingerprint_paths(root: Path) -> Tuple[Path, ...]:
    return existing_files(
        (
            *resolve_public_private_alias_scan_paths(root),
            root / _CLI_ENTRYPOINT_PATH,
            Path(__file__),
        )
    )
