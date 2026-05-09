"""Python portability module boundary check.

Responsibility: ensure `di_effect_compat` contains only canonical Python-portability modules.
Usage: invoke via `di-effect repo check portability module-boundary`.
Boundary: validates tracked module layout against Python-portability authority policy only.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Iterable
from typing import List
from typing import Tuple

from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.reporting.checks.root_issue_check import issue_check_main
from di_effect_tooling.repo.layout.packages import COMPAT_PACKAGE
from di_effect_tooling.repo.paths.packages import package_module_path
from di_effect_tooling.repo.python_portability.capability_authority_policy import (
    PYTHON_PORTABILITY_AUTHORITY_CANONICAL_MODULES,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Python portability module boundary'
CHECK_HINT = (
    'register canonical py36 python portability modules in authority policy; temporary '
    'modules are forbidden'
)
CHECK_DESCRIPTION = 'Ensure `di_effect_compat` contains only canonical py36 compatibility modules.'
DEFAULT_COMMAND = build_command_plane_tool_text('repo.check.portability.module-boundary')
CANONICAL_MODULES = set(PYTHON_PORTABILITY_AUTHORITY_CANONICAL_MODULES)

# ============================================================================
# Private Helpers
# ============================================================================


def _canonical_modules() -> set:
    return set(CANONICAL_MODULES)


def _iter_actual_modules(root: Path) -> Iterable[str]:
    base = package_module_path(COMPAT_PACKAGE, root)
    for path in sorted(base.rglob('*.py')):
        if path.name == '__init__.py':
            continue
        yield '.'.join(path.relative_to(base).with_suffix('').parts)


def _module_relpath(module_name: str) -> str:
    return '{}.py'.format(module_name.replace('.', '/'))


def _missing_canonical_modules(actual_modules: Iterable[str]) -> List[str]:
    actual = set(actual_modules)
    return sorted(_canonical_modules() - actual)


def _unexpected_modules(actual_modules: Iterable[str]) -> List[str]:
    actual = set(actual_modules)
    return sorted(actual - _canonical_modules())


def _actual_modules(root: Path) -> Tuple[str, ...]:
    return tuple(_iter_actual_modules(root))


def _summary_rows(root: Path) -> Tuple[Tuple[str, int], ...]:
    return (
        ('Canonical modules', len(_canonical_modules())),
        ('Actual modules', len(_actual_modules(root))),
    )


def _collect_issues(root: Path) -> List[str]:
    actual_modules = _actual_modules(root)
    issues = []

    for module_name in _missing_canonical_modules(actual_modules):
        issues.append(f'missing_canonical_python_portability_module:{_module_relpath(module_name)}')
    for module_name in _unexpected_modules(actual_modules):
        issues.append(f'unregistered_python_portability_module:{_module_relpath(module_name)}')
    return issues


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
