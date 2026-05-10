"""Validate hard-coded command literal rules.

Responsibility: expose command-literal validation as one package-owned CLI surface.
Usage: invoke via ``di-effect repo check policy command-literals`` or focused package CLI tests.
Boundary: CLI declaration only; inspection logic lives in package runtime.
"""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.policy.checks.surfaces.command_surfaces.literals as command_literals
from di_effect_tooling.cli.reporting.checks.result.cache import FingerprintIssueCheckCache
from di_effect_tooling.cli.reporting.checks.result.cache import scoped_fingerprint_issue_check_cache
from di_effect_tooling.cli.reporting.checks.root_issue_check import ScopedIssueCheck
from di_effect_tooling.repo.policy.checks.surfaces.command_surfaces.literals import CHECK_HINT
from di_effect_tooling.repo.policy.checks.surfaces.command_surfaces.literals import CHECK_TITLE
from di_effect_tooling.repo.policy.checks.surfaces.command_surfaces.literals import (
    collect_command_literal_check_result,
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
        command_literals,
        fingerprint_provider=command_literals.compute_command_literal_fingerprint,
        repo_state_provider=command_literals.compute_command_literal_repo_state,
    )


CLI_CHECK = ScopedIssueCheck(
    title=CHECK_TITLE,
    collect_result=collect_command_literal_check_result,
    hint=CHECK_HINT,
    cache_provider=_cache_for_args,
    usage=build_command_plane_tool_text(
        'repo.check.policy.command-literals',
        '[--changed-only]',
        '[--base REF]',
        '[--head REF]',
        '[PATH ...]',
    ),
    description='Check hard-coded command literals policy.',
)

# ============================================================================
# Module State
# ============================================================================

main = CLI_CHECK
