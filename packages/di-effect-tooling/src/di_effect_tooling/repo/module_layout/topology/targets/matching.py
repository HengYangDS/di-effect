"""Module-layout target-resolution matching helpers.

Responsibility: Provide private repo-relative path and target-spec matching helpers.
Usage: Import from sibling target-resolution modules only.
Boundary: Private glob and path matching plus lightweight file header inspection.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional

from di_effect_tooling.repo.module_layout.topology.targets.policy import _spec_paths
from di_effect_tooling.repo.python_ast.files import has_python_shebang
from di_effect_tooling.repo.runtime.paths.globs import matches_any_path_glob

# ============================================================================
# Private Helpers
# ============================================================================


def _relative_posix(root: Path, path: Path) -> Optional[str]:
    try:
        rel = path.resolve().relative_to(root.resolve())
    except (OSError, ValueError):
        return None
    return rel.as_posix()


def _target_spec_matches(rel: str, path: Path, spec: dict) -> bool:
    patterns = _spec_paths(spec)
    if not patterns:
        return False
    if not matches_any_path_glob(rel, patterns):
        return False
    if not path.exists() or not path.is_file():
        return False
    return not (spec.get('require_python_shebang', False) and not has_python_shebang(path))
