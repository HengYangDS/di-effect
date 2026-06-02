"""Check generic private-slab boundary policy.

Responsibility: expose generic private-slab validation as one package-owned CLI surface.
Usage: invoke directly as a package-owned CLI surface or from focused package CLI tests.
Boundary: CLI/report orchestration only; repository issue collection lives in package runtime.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Annotated

import di_effect_tooling.repo.policy.checks.surfaces.boundaries.generic_private_slabs as generic_private_slabs
from di_effect_tooling.cli.reporting.checks.result.cache import fingerprint_issue_check_cache
from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import prepare_cyclopts_callback_args
from di_effect_tooling.repo.policy.checks.surfaces.boundaries.generic_private_slabs import (
    CHECK_HINT,
)
from di_effect_tooling.repo.policy.checks.surfaces.boundaries.generic_private_slabs import (
    CHECK_TITLE,
)
from di_effect_tooling.repo.policy.checks.surfaces.boundaries.generic_private_slabs import (
    collect_generic_private_slab_issues,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)

# ============================================================================
# Types and Constants
# ============================================================================

_USAGE = build_command_plane_tool_text('repo.check.boundaries.generic-private-slabs')
_DESCRIPTION = (
    'Reject placeholder private modules such as _shared.py when they are not truly shared '
    'across production consumers.'
)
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
    collect_issues=collect_generic_private_slab_issues,
    hint=CHECK_HINT,
    usage=_USAGE,
    description=_DESCRIPTION,
    cache=fingerprint_issue_check_cache(
        generic_private_slabs,
        fingerprint_provider=generic_private_slabs.compute_generic_private_slab_fingerprint,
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
    """Reject placeholder private modules that are not truly shared."""
    prepare_cyclopts_callback_args(
        locals(),
        explicit_options=_EXPLICIT_OPTIONS,
    )
    return _CHECK.run(argv=(), usage=_USAGE)


# ============================================================================
# Main
# ============================================================================

main = cyclopts_app_main(app)
