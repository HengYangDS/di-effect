"""Target collection helpers for scoped policy checks."""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_stdlib.config.env import get_env_bool
from di_effect_tooling.lint.gate_policy import PYTHON_QUALITY_CHANGED_PACKAGE_ROOTS
from di_effect_tooling.lint.gate_policy import PYTHON_QUALITY_DOCSTRING_TARGET_DIRS
from di_effect_tooling.lint.gate_policy import PYTHON_QUALITY_PY36_EXTRA_ROOTS
from di_effect_tooling.lint.gate_policy import PYTHON_QUALITY_RUFF_SCOPE
from di_effect_tooling.repo.packages import package_src_paths
from scripts.run.policy.change_flags import collect_cli_smoke_targets
from scripts.run.policy.change_flags import is_text_path
from scripts.run.policy.change_flags import normalize_changed
from scripts.run.policy.constants import MAX_INLINE_TARGETS
from scripts.run.policy.constants import MAX_INLINE_TARGETS_LEN
from scripts.run.policy.constants import POLICY_CHANGES_MD_ENV

# ============================================================================
# Public API
# ============================================================================


def ruff_default_paths() -> List[str]:
    """Return default ruff scan roots."""
    return _ruff_default_paths()


def collect_ruff_targets(root: Path, changed_files: Optional[List[str]], flags: Optional[dict]) -> List[str]:
    """Collect ruff targets for changed-only mode."""
    return _collect_ruff_targets(root, changed_files, flags)


def collect_pydoclint_targets(root: Path, changed_files: Optional[List[str]]) -> List[str]:
    """Return changed Python files for pydoclint."""
    return _collect_pydoclint_targets(root, changed_files)


def collect_docstr_targets(root: Path, changed_files: Optional[List[str]]) -> List[str]:
    """Return changed Python files for docstring coverage."""
    return _collect_docstr_targets(root, changed_files)


def path_under_roots(path: Path, roots: List[Path]) -> bool:
    """Return whether path belongs to any root."""
    return _path_under_roots(path, roots)


def py36_allowed_roots(root: Path) -> List[Path]:
    """Resolve roots covered by py36 compatibility checks."""
    return _py36_allowed_roots(root)


def collect_py36_targets(root: Path, changed_files: Optional[List[str]]) -> List[str]:
    """Return changed Python files eligible for py36 check."""
    return _collect_py36_targets(root, changed_files)


def collect_changed_package_python_targets(root: Path, changed_files: Optional[List[str]]) -> List[str]:
    """Return changed package Python targets."""
    return _collect_changed_package_python_targets(root, changed_files)


def collect_changed_python_targets(
    root: Path,
    changed_files: Optional[List[str]],
    roots: Sequence[str],
) -> List[str]:
    """Return changed Python targets under provided roots."""
    return _collect_changed_python_targets(root, changed_files, roots)


def collect_markdown_targets(root: Path, changed_files: Optional[List[str]]) -> List[str]:
    """Return changed markdown files that still exist."""
    return _collect_markdown_targets(root, changed_files)


def include_changes_md(policy_mode: str) -> bool:
    """Return whether policy includes changes/*.md in markdown checks."""
    return _include_changes_md(policy_mode)


def filter_markdown_targets(markdown_targets: List[str], *, include_changes: bool) -> List[str]:
    """Filter markdown targets according to include-changes policy."""
    return _filter_markdown_targets(markdown_targets, include_changes=include_changes)


def collect_bom_targets(root: Path, changed_files: Optional[List[str]]) -> List[str]:
    """Return text files for BOM checks."""
    return _collect_bom_targets(root, changed_files)


def should_inline_targets(targets: List[str]) -> bool:
    """Return True when target list is safe for inline CLI args."""
    return _should_inline_targets(targets)


def collect_cli_targets(root: Path, changed_files: Optional[List[str]]) -> List[str]:
    """Compatibility wrapper around CLI target selection."""
    return _collect_cli_targets(root, changed_files)


# ============================================================================
# Helpers
# ============================================================================


def _ruff_default_paths() -> List[str]:
    """Return default ruff scan roots."""
    return list(PYTHON_QUALITY_RUFF_SCOPE)


def _collect_ruff_targets(
    root: Path,
    changed_files: Optional[List[str]],
    flags: Optional[dict],
) -> List[str]:
    """Collect ruff targets for changed-only mode."""
    if not changed_files:
        return _ruff_default_paths()
    normalized = normalize_changed(changed_files)
    targets: List[str] = []
    for path in normalized:
        if not path.endswith(('.py', '.pyi')):
            continue
        full_path = (root / Path(path)).resolve()
        if full_path.is_file():
            targets.append(path)
    if targets:
        return targets
    if flags and flags.get('pyproject'):
        return _ruff_default_paths()
    return []


def _collect_pydoclint_targets(root: Path, changed_files: Optional[List[str]]) -> List[str]:
    """Return changed Python files for pydoclint."""
    return _collect_changed_python_targets(
        root, changed_files, list(PYTHON_QUALITY_DOCSTRING_TARGET_DIRS)
    )


def _collect_docstr_targets(root: Path, changed_files: Optional[List[str]]) -> List[str]:
    """Return changed Python files for docstring coverage."""
    return _collect_changed_python_targets(
        root, changed_files, list(PYTHON_QUALITY_DOCSTRING_TARGET_DIRS)
    )


def _path_under_roots(path: Path, roots: List[Path]) -> bool:
    """Return whether path belongs to any root."""
    for root in roots:
        try:
            path.relative_to(root)
            return True
        except ValueError:
            continue
    return False


def _py36_allowed_roots(root: Path) -> List[Path]:
    """Resolve roots covered by py36 compatibility checks."""
    roots = [path.resolve() for path in package_src_paths(root)]
    for extra in PYTHON_QUALITY_PY36_EXTRA_ROOTS:
        path = (root / extra).resolve()
        if path.exists():
            roots.append(path)
    return roots


def _collect_py36_targets(root: Path, changed_files: Optional[List[str]]) -> List[str]:
    """Return changed Python files eligible for py36 check."""
    if not changed_files:
        return []
    allowed_roots = _py36_allowed_roots(root)
    if not allowed_roots:
        return []
    normalized = normalize_changed(changed_files)
    targets: List[str] = []
    seen = set()
    for path in normalized:
        if not path.endswith('.py'):
            continue
        full_path = (root / Path(path)).resolve()
        if not full_path.is_file():
            continue
        if not _path_under_roots(full_path, allowed_roots):
            continue
        if path in seen:
            continue
        seen.add(path)
        targets.append(path)
    return targets


def _collect_changed_package_python_targets(
    root: Path, changed_files: Optional[List[str]]
) -> List[str]:
    """Return changed package Python targets."""
    return _collect_changed_python_targets(
        root,
        changed_files,
        list(PYTHON_QUALITY_CHANGED_PACKAGE_ROOTS),
    )


def _collect_changed_python_targets(
    root: Path,
    changed_files: Optional[List[str]],
    roots: Sequence[str],
) -> List[str]:
    """Return changed Python targets under provided roots."""
    if not changed_files:
        return []
    normalized = normalize_changed(changed_files)
    targets: List[str] = []
    seen = set()
    prefixes = tuple(f'{root_name}/' for root_name in roots)
    for path in normalized:
        if not path.endswith(('.py', '.pyi')):
            continue
        if not path.startswith(prefixes):
            continue
        full_path = (root / Path(path)).resolve()
        if not full_path.is_file():
            continue
        if path in seen:
            continue
        seen.add(path)
        targets.append(path)
    return targets


def _collect_markdown_targets(root: Path, changed_files: Optional[List[str]]) -> List[str]:
    """Return changed markdown files that still exist."""
    if not changed_files:
        return []
    normalized = normalize_changed(changed_files)
    targets: List[str] = []
    seen = set()
    for path in normalized:
        if not path.lower().endswith('.md'):
            continue
        full_path = (root / Path(path)).resolve()
        if not full_path.is_file():
            continue
        if path in seen:
            continue
        seen.add(path)
        targets.append(path)
    return targets


def _include_changes_md(policy_mode: str) -> bool:
    """Return whether policy includes changes/*.md in markdown checks."""
    return get_env_bool(
        POLICY_CHANGES_MD_ENV,
        default=policy_mode in ('full', 'scheduled'),
    )


def _filter_markdown_targets(markdown_targets: List[str], *, include_changes: bool) -> List[str]:
    """Filter markdown targets according to include-changes policy."""
    if include_changes:
        return markdown_targets
    return [path for path in markdown_targets if not path.startswith('changes/')]


def _collect_bom_targets(root: Path, changed_files: Optional[List[str]]) -> List[str]:
    """Return text files for BOM checks."""
    if not changed_files:
        return []
    normalized = normalize_changed(changed_files)
    targets: List[str] = []
    seen = set()
    for path in normalized:
        if not is_text_path(path):
            continue
        try:
            full_path = (root / Path(path)).resolve()
        except OSError:
            full_path = root / Path(path)
        if not full_path.exists() or not full_path.is_file():
            continue
        if path in seen:
            continue
        seen.add(path)
        targets.append(path)
    return targets


def _should_inline_targets(targets: List[str]) -> bool:
    """Return True when target list is safe for inline CLI args."""
    if os.name != 'nt':
        return True
    if not targets:
        return True
    total_len = sum(len(path) for path in targets) + len(targets) * 2
    return not (len(targets) > MAX_INLINE_TARGETS or total_len > MAX_INLINE_TARGETS_LEN)


def _collect_cli_targets(root: Path, changed_files: Optional[List[str]]) -> List[str]:
    """Compatibility wrapper around CLI target selection."""
    return collect_cli_smoke_targets(root, changed_files)
