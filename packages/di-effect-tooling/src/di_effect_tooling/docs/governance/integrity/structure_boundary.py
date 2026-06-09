"""Documentation source-tree structure boundary checks.

Responsibility: detect docs-source artifact residue and empty placeholder topology.
Usage: invoked through ``di-effect docs check governance structure-boundaries`` and doc-check gates.
Boundary: read-only filesystem validation; does not mutate docs, var, or generated artifacts.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path

from di_effect_core.typing.dynamic import DynamicValue
from di_effect_tooling.artifacts.policy import DOCS_POLICY
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Docs structure boundaries'
CHECK_HINT = (
    'Keep docs/ as source and tracked reviewable projections only; runtime artifacts belong under '
    f'{DOCS_POLICY.runtime_artifacts_root}/.'
)
_PLANNING_ARCHIVE_ROOT = Path('docs/planning/archive')
_PLANNING_ARCHIVE_RECORD_NAME_PATTERN = re.compile(
    r'^[a-z]+-[0-9]{3}-[a-z0-9]+(?:-[a-z0-9]+)*\.md$'
)

# ============================================================================
# Public API
# ============================================================================


def run(args: DynamicValue) -> int:
    """Execute the docs structure-boundary check."""
    del args
    return emit_issue_check(
        CHECK_TITLE,
        repo_root(),
        collect_issues=collect_structure_boundary_issues,
        hint=CHECK_HINT,
        success_detail='docs source tree has no artifact topology residue',
    )


def collect_structure_boundary_issues(root: Path) -> list[str]:
    """Return docs-source structure boundary issues for ``root``."""
    docs_root = root / DOCS_POLICY.source_root
    if not docs_root.exists():
        return []

    issues: list[str] = []
    issues.extend(_collect_docs_top_level_issues(root, docs_root))
    issues.extend(_collect_forbidden_docs_output_root_issues(root))
    issues.extend(_collect_forbidden_generated_doc_issues(root))
    issues.extend(_collect_docs_meta_issues(root))
    issues.extend(_collect_gitkeep_issues(root, docs_root))
    issues.extend(_collect_empty_docs_directory_issues(root, docs_root))
    issues.extend(_collect_archive_root_file_issues(root))
    issues.extend(_collect_planning_archive_record_name_issues(root))
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _collect_docs_top_level_issues(root: Path, docs_root: Path) -> list[str]:
    allowed = frozenset(DOCS_POLICY.top_level_entries)
    issues = []
    for entry in sorted(docs_root.iterdir()):
        rel_path = _repo_rel(entry, root)
        if rel_path in allowed:
            continue
        issues.append(
            f'{rel_path}: docs top-level entry is not registered in '
            '.config/tooling/repo/artifacts.toml docs.layout.top_level_entries.'
        )
    return issues


def _collect_forbidden_docs_output_root_issues(root: Path) -> list[str]:
    issues = []
    for raw_path in DOCS_POLICY.forbidden_source_roots:
        rel_path = Path(raw_path)
        path = root / rel_path
        if path.exists():
            issues.append(
                f'{rel_path.as_posix()}: docs source must not contain build/runtime output roots; '
                f'materialize documentation artifacts under {DOCS_POLICY.runtime_artifacts_root}/.'
            )
    return issues


def _collect_forbidden_generated_doc_issues(root: Path) -> list[str]:
    generated_root = root / DOCS_POLICY.generated_views_root
    if not generated_root.exists():
        return []

    reviewable = frozenset(DOCS_POLICY.generated_reviewable_files)
    issues = []
    for path in sorted(generated_root.rglob('*')):
        if path.is_dir():
            continue
        rel_path = _repo_rel(path, root)
        if rel_path in reviewable:
            continue
        issues.append(_render_unregistered_generated_view_issue(rel_path))
    return issues


def _collect_docs_meta_issues(root: Path) -> list[str]:
    meta_root = root / DOCS_POLICY.source_root / '_meta'
    if not meta_root.exists():
        return []

    allowed = frozenset(
        (
            *DOCS_POLICY.meta_control_files,
            *DOCS_POLICY.meta_generated_projection_files,
        )
    )
    issues = []
    for path in sorted(meta_root.rglob('*')):
        if path.is_dir():
            continue
        rel_path = _repo_rel(path, root)
        if rel_path in allowed:
            continue
        issues.append(
            f'{rel_path}: unregistered docs metadata surface; classify it under '
            'docs.meta.control_files or docs.meta.generated_projection_files in '
            '.config/tooling/repo/artifacts.toml.'
        )
    return issues


def _collect_gitkeep_issues(root: Path, docs_root: Path) -> list[str]:
    return [
        f'{_repo_rel(path, root)}: placeholder files must not preserve empty docs directories.'
        for placeholder_name in DOCS_POLICY.placeholder_names
        for path in sorted(docs_root.rglob(placeholder_name))
    ]


def _collect_empty_docs_directory_issues(root: Path, docs_root: Path) -> list[str]:
    return [
        f'{_repo_rel(path, root)}: empty docs directory; remove it or add owned content.'
        for path in sorted(docs_root.rglob('*'))
        if path.is_dir() and not any(path.iterdir())
    ]


def _collect_archive_root_file_issues(root: Path) -> list[str]:
    issues = []
    for archive_root_policy in DOCS_POLICY.archive_roots:
        archive_root = root / archive_root_policy.path
        if not archive_root.is_dir():
            continue
        allowed_files = frozenset(archive_root_policy.allowed_root_files)
        for path in sorted(archive_root.iterdir()):
            if not path.is_file() or path.name in allowed_files:
                continue
            issues.append(
                f'{_repo_rel(path, root)}: archive records must live under a series directory, '
                f'not directly under {archive_root_policy.path}/.'
            )
    return issues


def _collect_planning_archive_record_name_issues(root: Path) -> list[str]:
    archive_root = root / _PLANNING_ARCHIVE_ROOT
    if not archive_root.is_dir():
        return []

    issues = []
    for path in sorted(archive_root.rglob('*.md')):
        if path.parent == archive_root:
            continue
        if _PLANNING_ARCHIVE_RECORD_NAME_PATTERN.fullmatch(path.name):
            continue
        issues.append(
            f'{_repo_rel(path, root)}: planning archive record filenames must use '
            '<prefix>-<nnn>-<slug>.md with a lowercase prefix and three-digit sequence.'
        )
    return issues


def _render_unregistered_generated_view_issue(rel_path: str) -> str:
    helper_output = DOCS_POLICY.runtime_helper_output_by_residue.get(rel_path)
    if helper_output is not None:
        return (
            f'{rel_path}: local catalog navigation output belongs at {helper_output}, '
            f'not under {DOCS_POLICY.generated_views_root}/.'
        )
    return (
        f'{rel_path}: unregistered docs generated view; register reviewable generated outputs in '
        '.config/tooling/repo/artifacts.toml or materialize runtime helper output under '
        f'{DOCS_POLICY.runtime_artifacts_root}/.'
    )


def _repo_rel(path: Path, root: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()
