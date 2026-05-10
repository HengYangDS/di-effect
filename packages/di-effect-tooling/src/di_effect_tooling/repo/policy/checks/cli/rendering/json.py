"""Validate canonical JSON rendering rules.

Responsibility: expose JSON-rendering validation as one package-owned CLI surface.
Usage: invoke via ``di-effect repo check quality json-rendering`` or focused
package CLI tests.
Boundary: CLI declaration only; AST inspection logic lives in package runtime.
"""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.policy.checks.surfaces.rendering.json as json_rendering
from di_effect_tooling.cli.reporting.checks.result.cache import FingerprintIssueCheckCache
from di_effect_tooling.cli.reporting.checks.result.cache import scoped_fingerprint_issue_check_cache
from di_effect_tooling.cli.reporting.checks.root_issue_check import ScopedIssueCheck
from di_effect_tooling.repo.policy.checks.surfaces.rendering.json import CHECK_HINT
from di_effect_tooling.repo.policy.checks.surfaces.rendering.json import CHECK_TITLE
from di_effect_tooling.repo.policy.checks.surfaces.rendering.json import (
    collect_json_rendering_check_result,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)

# ============================================================================
# Types and Constants
# ============================================================================


def _cache_for_args(args: object) -> FingerprintIssueCheckCache:
    return scoped_fingerprint_issue_check_cache(
        args,
        json_rendering,
        fingerprint_provider=json_rendering.compute_json_rendering_fingerprint,
        repo_state_provider=json_rendering.compute_json_rendering_repo_state,
    )


CLI_CHECK = ScopedIssueCheck(
    title=CHECK_TITLE,
    collect_result=collect_json_rendering_check_result,
    hint=CHECK_HINT,
    cache_provider=_cache_for_args,
    usage=build_command_plane_tool_text(
        'repo.check.quality.json-rendering',
        '[--changed-only]',
        '[--base REF]',
        '[--head REF]',
        '[PATH ...]',
    ),
    description='Check canonical JSON rendering policy.',
)

# ============================================================================
# Module State
# ============================================================================

main = CLI_CHECK
