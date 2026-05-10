"""Check generic private-slab boundary policy.

Responsibility: expose generic private-slab validation as one package-owned CLI surface.
Usage: invoke directly as a package-owned CLI surface or from focused package CLI tests.
Boundary: CLI/report orchestration only; repository issue collection lives in package runtime.
"""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.policy.checks.surfaces.boundaries.generic_private_slabs as generic_private_slabs
from di_effect_tooling.cli.reporting.checks.result.cache import FingerprintIssueCheckCache
from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.reporting.checks.root_issue_check import issue_check_main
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
CLI_CHECK = RootIssueCheck(
    CHECK_TITLE,
    collect_issues=collect_generic_private_slab_issues,
    hint=CHECK_HINT,
    usage=_USAGE,
    description=_DESCRIPTION,
    cache=FingerprintIssueCheckCache(
        cache_env=generic_private_slabs.CACHE_ENV,
        cache_path_env=generic_private_slabs.CACHE_PATH_ENV,
        default_path=generic_private_slabs.DEFAULT_CACHE_PATH,
        version=generic_private_slabs.CACHE_VERSION,
        key=generic_private_slabs.CACHE_KEY,
        fingerprint_provider=generic_private_slabs.compute_generic_private_slab_fingerprint,
    ),
)


main = issue_check_main(lambda: CLI_CHECK)
