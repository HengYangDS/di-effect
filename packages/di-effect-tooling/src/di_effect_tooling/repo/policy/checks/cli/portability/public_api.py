"""Python portability public export check.

Responsibility: enforce direct public exports inside tracked python portability capability modules.
Usage: invoke via `di-effect repo check portability public-api`.
Boundary: inspects export patterns in governed python portability modules only; it does not rewrite source files.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.reporting.checks.root_issue_check import issue_check_main
from di_effect_tooling.repo.python_portability.capability_authority_policy import (
    PYTHON_PORTABILITY_AUTHORITY_CANONICAL_SOURCE_PATHS,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Python portability public exports'
CHECK_HINT = 'export public names directly; avoid private alias boundary'
CHECK_DESCRIPTION = (
    'Enforce direct public exports inside tracked python portability capability modules.'
)
DEFAULT_COMMAND = build_command_plane_tool_text('repo.check.portability.public-api')
TARGET_PATHS = frozenset(PYTHON_PORTABILITY_AUTHORITY_CANONICAL_SOURCE_PATHS)

# ============================================================================
# Private Helpers
# ============================================================================


def _iter_targets(root: Path) -> Iterable[Path]:
    for rel_path in sorted(TARGET_PATHS):
        path = root / rel_path
        if path.exists():
            yield path


def _alias_violations(tree: ast.Module) -> List[Tuple[int, str]]:
    issues: List[Tuple[int, str]] = []
    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            for alias in node.names:
                asname = alias.asname or ''
                if asname.startswith('_'):
                    issues.append((node.lineno, f'private import alias "{asname}"'))
    return issues


def _forwarding_violations(tree: ast.Module) -> List[Tuple[int, str]]:
    issues: List[Tuple[int, str]] = []
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        if not isinstance(node.value, ast.Name):
            continue
        source = node.value.id
        if not source.startswith('_'):
            continue
        for target in node.targets:
            if isinstance(target, ast.Name) and not target.id.startswith('_'):
                issues.append((node.lineno, f'public forwarding import from private "{source}"'))
    return issues


def _scan(path: Path) -> List[Tuple[int, str]]:
    content = read_text(path, encoding='utf-8')
    tree = ast.parse(content, filename=str(path))
    issues = []
    issues.extend(_alias_violations(tree))
    issues.extend(_forwarding_violations(tree))
    return issues


def _violations(root: Path) -> List[Tuple[Path, int, str]]:
    violations: List[Tuple[Path, int, str]] = []
    for path in _iter_targets(root):
        for line_no, issue in _scan(path):
            violations.append((path, line_no, issue))
    return violations


def _summary_rows(root: Path) -> Tuple[Tuple[str, int], ...]:
    return (
        ('Files', len({path.relative_to(root).as_posix() for path, _, _ in _violations(root)})),
    )


def _collect_issues(root: Path) -> List[str]:
    return [
        f'{path.relative_to(root).as_posix()}:{line_no}: {issue}'
        for path, line_no, issue in _violations(root)
    ]


# ============================================================================
# Module State
# ============================================================================

CLI_CHECK = RootIssueCheck(
    CHECK_TITLE,
    collect_issues=_collect_issues,
    rows_provider=_summary_rows,
    hint=CHECK_HINT,
    usage=DEFAULT_COMMAND,
    description=CHECK_DESCRIPTION,
    resolve_root=repo_root,
)

# ============================================================================
# Main
# ============================================================================

main = issue_check_main(lambda: CLI_CHECK)
