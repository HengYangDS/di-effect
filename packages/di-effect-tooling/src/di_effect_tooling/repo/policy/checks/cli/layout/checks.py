"""Layout check command declarations.

Responsibility: expose declaration-backed repository layout checks.
Usage: invoked by command-plane layout commands.
Boundary: CLI declarations only; layout semantics stay in layout surface modules.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence
from pathlib import Path
from typing import Annotated

from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import prepare_cyclopts_callback_args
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
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

REPO_ROOT_COMMAND = build_command_plane_tool_text('repo.check.layout.repo-root')
ROOT_PYPROJECT_COMMAND = build_command_plane_tool_text('repo.check.layout.root-pyproject')
TESTS_COMMAND = build_command_plane_tool_text('repo.check.layout.tests')
VAR_COMMAND = build_command_plane_tool_text('repo.check.layout.var')
REPO_ROOT_DESCRIPTION = 'Check repository root layout against the governed allowlist.'
ROOT_PYPROJECT_DESCRIPTION = 'Check the repo-root pyproject host-environment contract.'
TESTS_DESCRIPTION = 'Check repository test-tree layout nesting.'
VAR_DESCRIPTION = 'Check repository var/ layout buckets and singleton roots.'
_EXPLICIT_OPTIONS: dict[str, tuple[str, ...]] = {}

# ============================================================================
# CLI
# ============================================================================

repo_root_app = cyclopts.App(
    name=REPO_ROOT_COMMAND,
    help=REPO_ROOT_DESCRIPTION,
    help_formatter='plain',
    version_flags=[],
)
root_pyproject_app = cyclopts.App(
    name=ROOT_PYPROJECT_COMMAND,
    help=ROOT_PYPROJECT_DESCRIPTION,
    help_formatter='plain',
    version_flags=[],
)
tests_app = cyclopts.App(
    name=TESTS_COMMAND,
    help=TESTS_DESCRIPTION,
    help_formatter='plain',
    version_flags=[],
)
var_app = cyclopts.App(
    name=VAR_COMMAND,
    help=VAR_DESCRIPTION,
    help_formatter='plain',
    version_flags=[],
)


def _prepare_control_args(command_locals: dict[str, object]) -> None:
    prepare_cyclopts_callback_args(
        command_locals,
        explicit_options=_EXPLICIT_OPTIONS,
    )


@repo_root_app.default
def run_repo_root(
    *,
    config_path: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--config',
            help='Config file path (prefer TOML; JSON only for tool-native machine mappings).',
            show_default=False,
        ),
    ] = None,
    config_section: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--config-section',
            help='Config section path (TOML tables; JSON key path only for compatibility).',
            show_default=False,
        ),
    ] = None,
    log_json: Annotated[
        bool,
        cyclopts.Parameter(
            name='--log-json',
            negative=False,
            help='Emit JSON logs.',
            show_default=False,
        ),
    ] = False,
) -> int:
    """Check repository root layout against the governed allowlist."""
    _prepare_control_args(locals())
    return _run_declared_check(REPO_ROOT_CHECK, usage=REPO_ROOT_COMMAND)


@root_pyproject_app.default
def run_root_pyproject(
    *,
    config_path: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--config',
            help='Config file path (prefer TOML; JSON only for tool-native machine mappings).',
            show_default=False,
        ),
    ] = None,
    config_section: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--config-section',
            help='Config section path (TOML tables; JSON key path only for compatibility).',
            show_default=False,
        ),
    ] = None,
    log_json: Annotated[
        bool,
        cyclopts.Parameter(
            name='--log-json',
            negative=False,
            help='Emit JSON logs.',
            show_default=False,
        ),
    ] = False,
) -> int:
    """Check the repo-root pyproject host-environment contract."""
    _prepare_control_args(locals())
    return _run_declared_check(ROOT_PYPROJECT_CHECK, usage=ROOT_PYPROJECT_COMMAND)


@tests_app.default
def run_tests(
    *,
    config_path: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--config',
            help='Config file path (prefer TOML; JSON only for tool-native machine mappings).',
            show_default=False,
        ),
    ] = None,
    config_section: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--config-section',
            help='Config section path (TOML tables; JSON key path only for compatibility).',
            show_default=False,
        ),
    ] = None,
    log_json: Annotated[
        bool,
        cyclopts.Parameter(
            name='--log-json',
            negative=False,
            help='Emit JSON logs.',
            show_default=False,
        ),
    ] = False,
) -> int:
    """Check repository test-tree layout nesting."""
    _prepare_control_args(locals())
    return _run_declared_check(TESTS_CHECK, usage=TESTS_COMMAND)


@var_app.default
def run_var(
    *,
    config_path: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--config',
            help='Config file path (prefer TOML; JSON only for tool-native machine mappings).',
            show_default=False,
        ),
    ] = None,
    config_section: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--config-section',
            help='Config section path (TOML tables; JSON key path only for compatibility).',
            show_default=False,
        ),
    ] = None,
    log_json: Annotated[
        bool,
        cyclopts.Parameter(
            name='--log-json',
            negative=False,
            help='Emit JSON logs.',
            show_default=False,
        ),
    ] = False,
) -> int:
    """Check repository var/ layout buckets and singleton roots."""
    _prepare_control_args(locals())
    return _run_declared_check(VAR_CHECK, usage=VAR_COMMAND)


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


def _run_declared_check(check: RootIssueCheck, *, usage: str) -> int:
    return check.run(usage=usage)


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
repo_root_main = cyclopts_app_main(repo_root_app)
tests_main = cyclopts_app_main(tests_app)
var_main = cyclopts_app_main(var_app)
root_pyproject_main = cyclopts_app_main(root_pyproject_app)
