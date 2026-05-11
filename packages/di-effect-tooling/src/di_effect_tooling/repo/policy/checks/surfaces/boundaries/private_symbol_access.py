"""Private-symbol access cache fingerprint inputs.

Responsibility: compute cache fingerprints for full-scope private-symbol access checks.
Usage: import from the private-symbol CLI and policy runtime preflight.
Boundary: fingerprint input resolution only; AST access validation stays in the CLI check.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_core.runtime.fingerprints.content import digest_tokens
from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.paths import existing_files
from di_effect_stdlib.io.paths import stable_paths
from di_effect_tooling.cli.metadata.package import collect_package_records_or_raise
from di_effect_tooling.cli.metadata.package import package_module_roots
from di_effect_tooling.repo.policy.contracts.fingerprint import (
    compute_path_content_fingerprint as fingerprint_path_content_fingerprint,
)

# ============================================================================
# Types and Constants
# ============================================================================

CACHE_ENV = 'DI_EFFECT_PRIVATE_SYMBOL_ACCESS_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_PRIVATE_SYMBOL_ACCESS_CACHE_PATH'
CACHE_VERSION = 1
CACHE_KEY = 'private_symbol_access.full'
DEFAULT_CACHE_PATH = Path('var/cache/repo/private_symbol_access.json')
PACKAGE_METADATA_POLICY_PATH = Path('.config/tooling/repo/package_metadata.toml')

# ============================================================================
# Public API
# ============================================================================


def compute_private_symbol_access_fingerprint(
    root: Path,
    *,
    package_roots: Optional[Dict[str, Path]] = None,
    targets: Optional[Sequence[Path]] = None,
    changed_only: bool = False,
    base: Optional[str] = None,
    head: Optional[str] = None,
) -> Optional[str]:
    """Compute the full-scope private-symbol access cache fingerprint."""
    if changed_only or base or head:
        return None
    if package_roots is None:
        try:
            package_roots = dict(package_module_roots(collect_package_records_or_raise(root=root)))
        except (TypeError, ValueError):
            return None
    if targets is None:
        targets = _iter_package_python_files(package_roots)
    fingerprint_paths = _private_symbol_access_fingerprint_paths(root, targets)
    scope_fingerprint = fingerprint_path_content_fingerprint(fingerprint_paths)
    if not scope_fingerprint:
        return None
    return digest_tokens(('private_symbol_access', str(CACHE_VERSION), scope_fingerprint))


# ============================================================================
# Private Helpers
# ============================================================================


def _iter_package_python_files(package_roots: Dict[str, Path]) -> List[Path]:
    files = []
    for module_path in package_roots.values():
        for path in iter_repo_paths_by_suffix(module_path, suffixes=['.py']):
            if path.is_file():
                files.append(path.resolve())
    return stable_paths(files)


def _private_symbol_access_fingerprint_paths(
    root: Path,
    targets: Sequence[Path],
) -> Tuple[Path, ...]:
    return existing_files(
        (
            *targets,
            root / PACKAGE_METADATA_POLICY_PATH,
            *(root / 'packages').glob('*/pyproject.toml'),
            Path(__file__),
        )
    )
