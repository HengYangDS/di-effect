"""Documentation source-tree structure boundary checks.

Responsibility: detect docs-source artifact residue and empty placeholder topology.
Usage: invoked through ``di-effect docs check governance structure-boundaries`` and doc-check gates.
Boundary: read-only filesystem validation; does not mutate docs, var, or generated artifacts.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_core.typing.dynamic import DynamicValue
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

DOCS_ROOT = Path('docs')
PLANNING_ARCHIVE_ROOT = Path('docs/planning/archive')
CATALOG_NAV_RUNTIME_OUTPUT = Path('var/artifacts/docs/catalog_nav.rst')
FORBIDDEN_DOCS_OUTPUT_ROOTS = (
    Path('docs/_build'),
    Path('docs/_static'),
    Path('docs/_templates'),
    Path('docs/api/_autosummary'),
)
FORBIDDEN_GENERATED_DOC_FILES = (Path('docs/_generated/catalog_nav.rst'),)
FORBIDDEN_GENERATED_DOC_GLOBS = (
    'docs/_generated/*.host.md',
    'docs/_generated/*.json',
)
CHECK_TITLE = 'Docs structure boundaries'
CHECK_HINT = (
    'Keep docs/ as source and tracked reviewable projections only; runtime artifacts belong under '
    'var/artifacts/docs/.'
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
    docs_root = root / DOCS_ROOT
    if not docs_root.exists():
        return []

    issues: list[str] = []
    issues.extend(_collect_forbidden_docs_output_root_issues(root))
    issues.extend(_collect_forbidden_generated_doc_issues(root))
    issues.extend(_collect_gitkeep_issues(root, docs_root))
    issues.extend(_collect_empty_docs_directory_issues(root, docs_root))
    issues.extend(_collect_planning_archive_root_file_issues(root))
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _collect_forbidden_docs_output_root_issues(root: Path) -> list[str]:
    issues = []
    for rel_path in FORBIDDEN_DOCS_OUTPUT_ROOTS:
        path = root / rel_path
        if path.exists():
            issues.append(
                f'{rel_path.as_posix()}: docs source must not contain build/runtime output roots; '
                'materialize documentation artifacts under var/artifacts/docs/.'
            )
    return issues


def _collect_forbidden_generated_doc_issues(root: Path) -> list[str]:
    issues = []
    for rel_path in FORBIDDEN_GENERATED_DOC_FILES:
        path = root / rel_path
        if path.exists():
            issues.append(
                f'{rel_path.as_posix()}: local catalog navigation output belongs at '
                f'{CATALOG_NAV_RUNTIME_OUTPUT.as_posix()}, not under docs/_generated/.'
            )
    for pattern in FORBIDDEN_GENERATED_DOC_GLOBS:
        issues.extend(
            (
                f'{_repo_rel(path, root)}: disposable generated helper output belongs under '
                'var/artifacts/docs/, not docs/_generated/.'
            )
            for path in sorted(root.glob(pattern))
        )
    return issues


def _collect_gitkeep_issues(root: Path, docs_root: Path) -> list[str]:
    return [
        f'{_repo_rel(path, root)}: placeholder files must not preserve empty docs directories.'
        for path in sorted(docs_root.rglob('.gitkeep'))
    ]


def _collect_empty_docs_directory_issues(root: Path, docs_root: Path) -> list[str]:
    return [
        f'{_repo_rel(path, root)}: empty docs directory; remove it or add owned content.'
        for path in sorted(docs_root.rglob('*'))
        if path.is_dir() and not any(path.iterdir())
    ]


def _collect_planning_archive_root_file_issues(root: Path) -> list[str]:
    archive_root = root / PLANNING_ARCHIVE_ROOT
    if not archive_root.is_dir():
        return []
    return [
        f'{_repo_rel(path, root)}: planning archive records must live under a series directory, '
        'not directly under docs/planning/archive/.'
        for path in sorted(archive_root.iterdir())
        if path.is_file()
    ]


def _repo_rel(path: Path, root: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()
