"""Check tracked agent-directive payloads.

Responsibility: expose agent-directive validation as one package-owned CLI surface.
Usage: invoke as ``di-effect repo check governance agent-directives``.
Boundary: CLI/report orchestration only; directive inspection lives in package runtime.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.cli.reporting.checks.result.cache import FingerprintIssueCheckCache
from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.reporting.checks.root_issue_check import issue_check_main
from di_effect_tooling.repo.policy.checks.surfaces.governance.directives.policy import CACHE_ENV
from di_effect_tooling.repo.policy.checks.surfaces.governance.directives.policy import CACHE_KEY
from di_effect_tooling.repo.policy.checks.surfaces.governance.directives.policy import (
    CACHE_PATH_ENV,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.directives.policy import CACHE_VERSION
from di_effect_tooling.repo.policy.checks.surfaces.governance.directives.policy import CHECK_HINT
from di_effect_tooling.repo.policy.checks.surfaces.governance.directives.policy import CHECK_TITLE
from di_effect_tooling.repo.policy.checks.surfaces.governance.directives.policy import (
    DEFAULT_CACHE_PATH,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.directives.policy import (
    collect_agent_directive_issues,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.directives.policy import (
    compute_agent_directives_fingerprint,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)

# ============================================================================
# Types and Constants
# ============================================================================

_USAGE = build_command_plane_tool_text('repo.check.governance.agent-directives')
_DESCRIPTION = 'Validate tracked agent directive payloads and their rules projection.'
CLI_CHECK = RootIssueCheck(
    CHECK_TITLE,
    collect_issues=collect_agent_directive_issues,
    hint=CHECK_HINT,
    usage=_USAGE,
    description=_DESCRIPTION,
    cache=FingerprintIssueCheckCache(
        cache_env=CACHE_ENV,
        cache_path_env=CACHE_PATH_ENV,
        default_path=DEFAULT_CACHE_PATH,
        version=CACHE_VERSION,
        key=CACHE_KEY,
        fingerprint_provider=compute_agent_directives_fingerprint,
    ),
)


main = issue_check_main(lambda: CLI_CHECK)
