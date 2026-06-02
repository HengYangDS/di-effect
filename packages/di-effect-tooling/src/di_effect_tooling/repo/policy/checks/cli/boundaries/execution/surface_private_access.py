"""Check execution-surface private-access policy.

Responsibility: expose execution-surface private-access validation as one package-owned CLI surface.
Usage: invoke directly as a package-owned CLI surface or from focused package CLI tests.
Boundary: CLI/report orchestration only; repository issue collection lives in package runtime.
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
from di_effect_tooling.repo.policy.checks.surfaces.boundaries.execution_surface_private_access import (
    CHECK_TITLE,
)
from di_effect_tooling.repo.policy.checks.surfaces.boundaries.execution_surface_private_access import (
    collect_execution_surface_private_access_issues,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_USAGE = build_command_plane_tool_text(
    'repo.check.boundaries.execution-surface-private-access', '[PATH ...]'
)
CHECK_DESCRIPTION = (
    'Fail on cross-module execution-surface private-symbol imports outside allowlist.'
)
_EXPLICIT_OPTIONS: dict[str, tuple[str, ...]] = {}

# ============================================================================
# CLI
# ============================================================================

app = cyclopts.App(
    name=CHECK_USAGE,
    help=CHECK_DESCRIPTION,
    help_formatter='plain',
    version_flags=[],
)


def collect_issues_for_check(root: Path, paths: Sequence[str]) -> Sequence[str]:
    """Collect execution-surface private-access issues for root issue-check args."""
    requested_paths = tuple(Path(path) for path in paths)
    return collect_execution_surface_private_access_issues(root, requested_paths or None)


_CHECK = RootIssueCheck(
    CHECK_TITLE,
    collect_issues_with_args=collect_issues_for_check,
    usage=CHECK_USAGE,
    description=CHECK_DESCRIPTION,
    allow_positional_args=True,
    resolve_root=repo_root,
)


@app.default
def run(
    *paths: Annotated[
        str,
        cyclopts.Parameter(
            name='PATH',
            help='Optional repo-relative path scope.',
            show_default=False,
        ),
    ],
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
    """Validate execution-surface private-access boundaries."""
    prepare_cyclopts_callback_args(
        locals(),
        explicit_options=_EXPLICIT_OPTIONS,
        ignore=('paths',),
    )
    return _CHECK.run(argv=paths, usage=CHECK_USAGE)


# ============================================================================
# Main
# ============================================================================

main = cyclopts_app_main(app)
