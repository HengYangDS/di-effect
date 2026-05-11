"""Private test support for text-boundary usage collection tests.

Responsibility: share repo-local support for text-boundary collector tests.
Usage: imported by focused text-boundary test modules only.
Boundary: test-only file-writing utilities and module imports.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Callable
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_tooling.repo.policy.checks.surfaces._text_boundary.json_collectors import (
    collect_repo_json_file_boundary_issues,
)
from di_effect_tooling.repo.policy.checks.surfaces._text_boundary.json_collectors import (
    collect_repo_json_file_write_issues,
)
from di_effect_tooling.repo.policy.checks.surfaces._text_boundary.json_collectors import (
    collect_test_json_boundary_issues,
)
from di_effect_tooling.repo.policy.checks.surfaces._text_boundary.policy import (
    load_text_boundary_usage_policy,
)
from di_effect_tooling.repo.policy.checks.surfaces._text_boundary.surface_collectors import (
    collect_canonical_surface_issues,
)
from di_effect_tooling.repo.policy.checks.surfaces._text_boundary.surface_collectors import (
    collect_retired_module_surface_issues,
)
from di_effect_tooling.repo.policy.checks.surfaces._text_boundary.text_collectors import (
    collect_repo_direct_text_handle_open_issues,
)
from di_effect_tooling.repo.policy.checks.surfaces._text_boundary.text_collectors import (
    collect_repo_direct_text_io_issues,
)
from di_effect_tooling.repo.policy.checks.surfaces._text_boundary.text_collectors import (
    collect_repo_lossy_external_text_issues,
)
from di_effect_tooling.repo.policy.checks.surfaces._text_boundary.text_collectors import (
    collect_repo_text_line_read_issues,
)
from di_effect_tooling.repo.policy.checks.surfaces._text_boundary.toml_collectors import (
    collect_direct_toml_parser_issues,
)
from di_effect_tooling.repo.policy.checks.surfaces._text_boundary.toml_collectors import (
    collect_test_toml_boundary_issues,
)
from di_effect_tooling.repo.policy.checks.surfaces._text_boundary.toml_collectors import (
    collect_toml_file_write_issues,
)
from di_effect_tooling.repo.policy.checks.surfaces.text_boundary import _ISSUE_COLLECTORS
from di_effect_tooling.repo.policy.checks.surfaces.text_boundary import (
    collect_text_boundary_usage_issues,
)
from tests._namespace import TestNamespace

# ============================================================================
# Public API
# ============================================================================


def write_python_file(root: Path, rel_path: str, content: str) -> None:
    """Write one Python module under the temporary repo root."""
    path = root / rel_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')


def issue(rel_path: str, line: int, detail: str) -> str:
    """Return one canonical text-boundary issue string."""
    return f'{rel_path}:{line}: {detail}'


def issues(rel_path: str, *details: str, default_line: int = 4) -> List[str]:
    """Return canonical issue strings with compact line override tokens."""
    return [
        _issue_from_token(rel_path, default_line=default_line, detail=detail) for detail in details
    ]


def assert_source_issues(
    root: Path,
    rel_path: str,
    lines: Sequence[str],
    expected: Sequence[str],
    *,
    collector: Optional[Callable[[Path], Sequence[str]]] = None,
) -> None:
    """Write one source fixture and assert collected text-boundary issues."""
    write_python_file(root, rel_path, '\n'.join(lines) + '\n')
    active_collector = collector or module.collect_text_boundary_usage_issues
    assert active_collector(root) == list(expected)


# ============================================================================
# Private Helpers
# ============================================================================


def _issue_from_token(rel_path: str, *, default_line: int, detail: str) -> str:
    """Return an issue while allowing compact ``line:detail`` tokens."""
    prefix, separator, body = detail.partition(':')
    if separator and prefix.isdigit():
        return issue(rel_path, int(prefix), body)
    return issue(rel_path, default_line, detail)


class _ModuleFacade(TestNamespace):
    @property
    def DIRECT_TEXT_HANDLE_ALLOWED_PATHS(self) -> object:  # noqa: N802
        policy = load_text_boundary_usage_policy()
        return set(policy.direct_text_handle_allowed_paths)

    @property
    def DIRECT_TEXT_IO_ALLOWED_PATHS(self) -> object:  # noqa: N802
        policy = load_text_boundary_usage_policy()
        return set(policy.direct_text_io_allowed_paths)


# ============================================================================
# Module State
# ============================================================================

module = _ModuleFacade(
    _ISSUE_COLLECTORS=_ISSUE_COLLECTORS,
    _collect_direct_toml_parser_issues=collect_direct_toml_parser_issues,
    _collect_canonical_surface_issues=collect_canonical_surface_issues,
    _collect_retired_module_surface_issues=collect_retired_module_surface_issues,
    _collect_repo_direct_text_handle_open_issues=collect_repo_direct_text_handle_open_issues,
    _collect_repo_direct_text_io_issues=collect_repo_direct_text_io_issues,
    _collect_repo_json_file_boundary_issues=collect_repo_json_file_boundary_issues,
    _collect_repo_json_file_write_issues=collect_repo_json_file_write_issues,
    _collect_repo_lossy_external_text_issues=collect_repo_lossy_external_text_issues,
    _collect_repo_text_line_read_issues=collect_repo_text_line_read_issues,
    _collect_test_json_boundary_issues=collect_test_json_boundary_issues,
    _collect_test_toml_boundary_issues=collect_test_toml_boundary_issues,
    _collect_toml_file_write_issues=collect_toml_file_write_issues,
    collect_text_boundary_usage_issues=collect_text_boundary_usage_issues,
)
