"""Governance principle check command declarations."""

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
from di_effect_tooling.repo.policy.metadata import collect_principle_coverage_issues
from di_effect_tooling.repo.policy.metadata import collect_principle_registry_issues
from di_effect_tooling.repo.policy.metadata import load_principles_payload
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)

# ============================================================================
# Types and Constants
# ============================================================================

REGISTRY_COMMAND = build_command_plane_tool_text('repo.check.governance.principle-registry')
REGISTRY_DESCRIPTION = 'Validate tracked governance principle registry metadata.'
COVERAGE_COMMAND = build_command_plane_tool_text('repo.check.governance.principle-coverage')
COVERAGE_DESCRIPTION = 'Validate tracked governance principle coverage metadata.'
_EXPLICIT_OPTIONS: dict[str, tuple[str, ...]] = {}

# ============================================================================
# CLI
# ============================================================================

registry_app = cyclopts.App(
    name=REGISTRY_COMMAND,
    help=REGISTRY_DESCRIPTION,
    help_formatter='plain',
    version_flags=[],
)
coverage_app = cyclopts.App(
    name=COVERAGE_COMMAND,
    help=COVERAGE_DESCRIPTION,
    help_formatter='plain',
    version_flags=[],
)


def _prepare_control_args(command_locals: dict[str, object]) -> None:
    prepare_cyclopts_callback_args(
        command_locals,
        explicit_options=_EXPLICIT_OPTIONS,
    )


@registry_app.default
def run_registry(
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
    """Validate tracked governance principle registry metadata."""
    _prepare_control_args(locals())
    return _run_declared_check(REGISTRY_CHECK, usage=REGISTRY_CHECK.usage or '')


@coverage_app.default
def run_coverage(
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
    """Validate tracked governance principle coverage metadata."""
    _prepare_control_args(locals())
    return _run_declared_check(COVERAGE_CHECK, usage=COVERAGE_CHECK.usage or '')


# ============================================================================
# Private Helpers
# ============================================================================


def _collect_registry_issues(root: Path) -> Sequence[str]:
    return collect_principle_registry_issues(load_principles_payload(root))


def _collect_coverage_issues(root: Path) -> Sequence[str]:
    return collect_principle_coverage_issues(load_principles_payload(root))


def _run_declared_check(check: RootIssueCheck, *, usage: str) -> int:
    return check.run(usage=usage)


# ============================================================================
# Module State
# ============================================================================

REGISTRY_CHECK = RootIssueCheck(
    'Governance principle registry',
    collect_issues=_collect_registry_issues,
    usage=REGISTRY_COMMAND,
    description=REGISTRY_DESCRIPTION,
)
COVERAGE_CHECK = RootIssueCheck(
    'Governance principle coverage',
    collect_issues=_collect_coverage_issues,
    usage=COVERAGE_COMMAND,
    description=COVERAGE_DESCRIPTION,
)
registry_main = cyclopts_app_main(registry_app)
coverage_main = cyclopts_app_main(coverage_app)
