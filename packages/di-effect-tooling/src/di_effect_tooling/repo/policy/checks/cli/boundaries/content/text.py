"""Check text-boundary usage policy.

Responsibility: expose text-boundary usage validation as one package-owned CLI surface.
Usage: invoke directly as a package-owned CLI surface or from focused package CLI tests.
Boundary: CLI/report orchestration only; AST issue collection lives in package runtime.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Mapping
from typing import Optional

from di_effect_tooling.cli.reporting.checks.result.cache import FingerprintIssueCheckCache
from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.reporting.checks.root_issue_check import issue_check_main
from di_effect_tooling.repo.policy.checks.surfaces.text_boundary import CACHE_ENV
from di_effect_tooling.repo.policy.checks.surfaces.text_boundary import CACHE_KEY
from di_effect_tooling.repo.policy.checks.surfaces.text_boundary import CACHE_PATH_ENV
from di_effect_tooling.repo.policy.checks.surfaces.text_boundary import CACHE_VERSION
from di_effect_tooling.repo.policy.checks.surfaces.text_boundary import CHECK_TITLE
from di_effect_tooling.repo.policy.checks.surfaces.text_boundary import DEFAULT_CACHE_PATH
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


def _text_boundary_cache_extra(root: Path) -> Optional[Mapping[str, object]]:
    repo_state = compute_text_boundary_repo_state(root)
    if repo_state is None:
        return None
    return {'repo_state': repo_state}


CLI_CHECK = RootIssueCheck(
    CHECK_TITLE,
    collect_issues=collect_text_boundary_usage_issues,
    hint_provider=get_guidance_hint,
    usage=_USAGE,
    description=_DESCRIPTION,
    cache=FingerprintIssueCheckCache(
        cache_env=CACHE_ENV,
        cache_path_env=CACHE_PATH_ENV,
        default_path=DEFAULT_CACHE_PATH,
        version=CACHE_VERSION,
        key=CACHE_KEY,
        fingerprint_provider=compute_text_boundary_fingerprint,
        save_extra_provider=_text_boundary_cache_extra,
    ),
)


main = issue_check_main(lambda: CLI_CHECK)
