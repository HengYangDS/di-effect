"""Check text-boundary usage policy.

Responsibility: expose text-boundary usage validation as one package-owned CLI surface.
Usage: invoke directly as a package-owned CLI surface or from focused package CLI tests.
Boundary: CLI/report orchestration only; AST issue collection lives in package runtime.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Annotated

import di_effect_tooling.repo.policy.checks.surfaces.text_boundary as text_boundary
from di_effect_tooling.cli.reporting.checks.result.cache import fingerprint_issue_check_cache
from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import prepare_cyclopts_callback_args
from di_effect_tooling.repo.policy.checks.surfaces.text_boundary import CHECK_TITLE
from di_effect_tooling.repo.policy.checks.surfaces.text_boundary import (
    collect_text_boundary_usage_issues,
)
from di_effect_tooling.repo.policy.checks.surfaces.text_boundary import (
    compute_text_boundary_fingerprint,
)
from di_effect_tooling.repo.policy.checks.surfaces.text_boundary import (
    compute_text_boundary_repo_state,
)
from di_effect_tooling.repo.policy.checks.surfaces.text_boundary import get_guidance_hint
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)

# ============================================================================
# Types and Constants
# ============================================================================

_USAGE = build_command_plane_tool_text('repo.check.boundaries.text')
_DESCRIPTION = 'Validate canonical text-boundary usage across governed repo surfaces.'
_EXPLICIT_OPTIONS: dict[str, tuple[str, ...]] = {}

# ============================================================================
# CLI
# ============================================================================

app = cyclopts.App(
    name=_USAGE,
    help=_DESCRIPTION,
    help_formatter='plain',
    version_flags=[],
)

_CHECK = RootIssueCheck(
    CHECK_TITLE,
    collect_issues=collect_text_boundary_usage_issues,
    hint_provider=get_guidance_hint,
    usage=_USAGE,
    description=_DESCRIPTION,
    cache=fingerprint_issue_check_cache(
        text_boundary,
        fingerprint_provider=compute_text_boundary_fingerprint,
        repo_state_provider=compute_text_boundary_repo_state,
    ),
)


@app.default
def run(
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
    """Validate canonical text-boundary usage across governed repo surfaces."""
    prepare_cyclopts_callback_args(
        locals(),
        explicit_options=_EXPLICIT_OPTIONS,
    )
    return _CHECK.run(argv=(), usage=_USAGE)


# ============================================================================
# Main
# ============================================================================

main = cyclopts_app_main(app)
