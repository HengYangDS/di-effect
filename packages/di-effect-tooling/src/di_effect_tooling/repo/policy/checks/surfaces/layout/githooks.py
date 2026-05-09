"""Githook layout issue collection helpers.

Responsibility: enforce canonical ``.githooks`` executable and private-module layout.
Usage: import from package-owned CLI surfaces or focused regression tests.
Boundary: repository issue collection only; no CLI bootstrap or terminal emission.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional

from di_effect_tooling.git.commands.changes import git_changed_files
from di_effect_tooling.repo.layout.githooks import GITHOOK_EXTENSIONLESS_ENTRYPOINT_PATHS
from di_effect_tooling.repo.layout.githooks import GITHOOKS_DIRNAME
from di_effect_tooling.repo.layout.githooks import is_extensionless_githook_entrypoint_path
from di_effect_tooling.repo.layout.githooks import is_githook_python_module_path
from di_effect_tooling.repo.layout.githooks import is_private_githook_python_module_path
from di_effect_tooling.repo.layout.githooks import is_top_level_githook_python_module_path
from di_effect_tooling.repo.python_ast.files import has_python_shebang

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Githook layout'
CHECK_HINT = (
    'top-level `.githooks/*.py` modules are retired and private `.githooks/**/*.py` '
    'modules are import-only'
)

# ============================================================================
# Public API
# ============================================================================


def iter_githook_layout_targets(root: Path) -> List[Path]:
    """Return tracked ``.githooks`` layout targets from disk."""
    hooks_dir = root / GITHOOKS_DIRNAME
    if not hooks_dir.is_dir():
        return []
    targets: List[Path] = []
    seen = set()
    for rel_path in GITHOOK_EXTENSIONLESS_ENTRYPOINT_PATHS:
        candidate = (root / rel_path).resolve()
        if not candidate.is_file() or candidate in seen:
            continue
        seen.add(candidate)
        targets.append(candidate)
    for path in hooks_dir.rglob('*.py'):
        if not path.is_file() or not is_githook_python_module_path(path.relative_to(root)):
            continue
        candidate = path.resolve()
        if candidate in seen:
            continue
        seen.add(candidate)
        targets.append(candidate)
    return sorted(targets, key=lambda path: path.relative_to(root).as_posix())


def resolve_changed_githook_layout_targets(
    root: Path,
    *,
    base: Optional[str],
    head: Optional[str],
) -> Optional[List[Path]]:
    """Resolve changed ``.githooks`` layout targets when git diff state is available."""
    changed = git_changed_files(root, base, head)
    if changed is None:
        return None
    targets: List[Path] = []
    seen = set()
    for raw_path in changed:
        rel_path = Path(raw_path).as_posix()
        if not (
            is_extensionless_githook_entrypoint_path(rel_path)
            or is_githook_python_module_path(rel_path)
        ):
            continue
        candidate = (root / rel_path).resolve()
        if not candidate.is_file() or candidate in seen:
            continue
        seen.add(candidate)
        targets.append(candidate)
    return targets or []


def collect_githook_layout_issues(
    root: Path,
    *,
    target_files: Optional[List[Path]] = None,
) -> List[str]:
    """Collect githook layout-shell drift issues for one repository root."""
    issues: List[str] = []
    targets = iter_githook_layout_targets(root) if target_files is None else target_files
    for path in targets:
        rel_path = path.relative_to(root).as_posix()
        issue = _surface_layout_issue(path, rel_path)
        if issue is not None:
            issues.append(issue)
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _surface_layout_issue(path: Path, rel_path: str) -> Optional[str]:
    if is_top_level_githook_python_module_path(rel_path) and path.name.startswith('_'):
        return (
            f'{rel_path}: top-level `.githooks/_*.py` helper modules are retired; use `.githooks/_hook/` '
            'or a hook-family private package instead'
        )
    if is_top_level_githook_python_module_path(rel_path):
        return (
            f'{rel_path}: top-level `.githooks/*.py` modules are retired; keep git entrypoints '
            'extensionless'
        )
    if is_private_githook_python_module_path(rel_path) and has_python_shebang(path):
        return (
            f'{rel_path}: private `.githooks/**/*.py` modules are import-only; remove the Python '
            'shebang and keep executable hook entrypoints at top-level extensionless paths'
        )
    return None
