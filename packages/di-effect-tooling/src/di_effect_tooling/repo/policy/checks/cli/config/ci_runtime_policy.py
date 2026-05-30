"""CI runtime policy check CLI.

Responsibility: expose CI runtime policy validation through the repository command plane.
Usage: invoke via ``di-effect repo check config ci-runtime-policy``.
Boundary: CLI binding only; issue collection lives in policy-check surfaces.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.repo.policy.checks.surfaces.config.ci_runtime_policy import CHECK_HINT
from di_effect_tooling.repo.policy.checks.surfaces.config.ci_runtime_policy import CHECK_TITLE
from di_effect_tooling.repo.policy.checks.surfaces.config.ci_runtime_policy import (
    collect_ci_runtime_policy_issues,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

main = RootIssueCheck(
    CHECK_TITLE,
    collect_issues=collect_ci_runtime_policy_issues,
    hint=CHECK_HINT,
    issue_title='CI runtime policy issues',
    resolve_root=repo_root,
)
