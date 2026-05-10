"""Layout check command declarations.

Responsibility: expose declaration-backed repository layout checks.
Usage: invoked by command-plane layout commands.
Boundary: CLI declarations only; layout semantics stay in layout surface modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Sequence

from di_effect_tooling.cli.reporting.checks.issue_check_apps import root_issue_check_app
from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.layout.dirnames import VAR_DIRNAME
from di_effect_tooling.repo.policy.checks.surfaces.layout.repo_root import (
    CHECK_HINT as REPO_ROOT_HINT,
)
from di_effect_tooling.repo.policy.checks.surfaces.layout.repo_root import (
    CHECK_TITLE as REPO_ROOT_TITLE,
)
from di_effect_tooling.repo.policy.checks.surfaces.layout.repo_root import (
    collect_repo_root_layout_issues,
)
from di_effect_tooling.repo.policy.checks.surfaces.layout.root_pyproject import (
    CHECK_HINT as ROOT_PYPROJECT_HINT,
)
from di_effect_tooling.repo.policy.checks.surfaces.layout.root_pyproject import (
    CHECK_TITLE as ROOT_PYPROJECT_TITLE,
)
from di_effect_tooling.repo.policy.checks.surfaces.layout.root_pyproject import (
    collect_root_pyproject_contract_issues,
)
from di_effect_tooling.repo.policy.checks.surfaces.layout.tests import CHECK_HINT as TESTS_HINT
from di_effect_tooling.repo.policy.checks.surfaces.layout.tests import CHECK_TITLE as TESTS_TITLE
from di_effect_tooling.repo.policy.checks.surfaces.layout.tests import collect_test_layout_issues
from di_effect_tooling.repo.policy.checks.surfaces.layout.var import CHECK_TITLE as VAR_TITLE
from di_effect_tooling.repo.policy.checks.surfaces.layout.var import collect_var_layout_issues
from di_effect_tooling.repo.policy.checks.surfaces.layout.var import render_var_layout_failure_hint
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Private Helpers
# ============================================================================


def _tests_dir_missing(root: Path) -> bool:
    return not (root / 'tests').exists()


def _var_dir_missing(root: Path) -> bool:
    return not (root / VAR_DIRNAME).exists()


def _collect_test_issues(root: Path) -> Sequence[str]:
    return collect_test_layout_issues(root) or ()


def _hint_for_var_issues(_root: Path, issues: Sequence[str]) -> str:
    return render_var_layout_failure_hint(list(issues))


def _app(check_name: str, help_text: str) -> object:
    return root_issue_check_app(lambda: globals()[check_name], help_text=help_text)


# ============================================================================
# Module State
# ============================================================================

REPO_ROOT_CHECK = RootIssueCheck(
    REPO_ROOT_TITLE,
    collect_issues=collect_repo_root_layout_issues,
    hint=REPO_ROOT_HINT,
    issue_title='Unexpected entries',
    resolve_root=repo_root,
)
TESTS_CHECK = RootIssueCheck(
    TESTS_TITLE,
    collect_issues=_collect_test_issues,
    hint=TESTS_HINT,
    skip_when=_tests_dir_missing,
    skip_reason='tests/ directory not found',
    resolve_root=repo_root,
)
VAR_CHECK = RootIssueCheck(
    VAR_TITLE,
    collect_issues=collect_var_layout_issues,
    hint_from_issues=_hint_for_var_issues,
    issue_title='Unexpected entries',
    skip_when=_var_dir_missing,
    skip_reason='var/ directory not found',
    resolve_root=repo_root,
)
ROOT_PYPROJECT_CHECK = RootIssueCheck(
    ROOT_PYPROJECT_TITLE,
    collect_issues=collect_root_pyproject_contract_issues,
    hint=ROOT_PYPROJECT_HINT,
    success_detail='root pyproject keeps uv project mode disabled and mirrors canonical package version',
    resolve_root=repo_root,
)

repo_root_app = _app(
    'REPO_ROOT_CHECK',
    'Fail if git-visible repo-root entries drift outside the approved layout policy.',
)
tests_app = _app('TESTS_CHECK', 'Fail if tests are not organized under component subdirectories.')
var_app = _app(
    'VAR_CHECK',
    'Fail if var/ contains non-canonical top-level entries or unregistered artifact buckets.',
)
root_pyproject_app = _app(
    'ROOT_PYPROJECT_CHECK',
    'Fail when the repo-root pyproject drifts from the host-env contract.',
)

repo_root_main = typer_app_main(repo_root_app)
tests_main = typer_app_main(tests_app)
var_main = typer_app_main(var_app)
root_pyproject_main = typer_app_main(root_pyproject_app)
