"""Canonical branch-promotion rule evaluators.

Responsibility: evaluate shared branch-role rules for local publication and hosted promotion.
Usage: import from hooks and CI-facing branch-promotion checks.
Boundary: pure evaluation of already-parsed branch names; callers keep env and push-payload parsing.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import NamedTuple
from typing import Tuple

from di_effect_tooling.repo.branch_promotion.policy import BRANCH_PROMOTION_INTEGRATION_BRANCHES
from di_effect_tooling.repo.branch_promotion.policy import BRANCH_PROMOTION_PROOF_BRANCH_PREFIX
from di_effect_tooling.repo.branch_promotion.policy import BRANCH_PROMOTION_RELEASE_BRANCHES
from di_effect_tooling.repo.branch_promotion.policy import BRANCH_PROMOTION_REVIEW_BRANCH_PREFIX
from di_effect_tooling.repo.branch_promotion.policy import BRANCH_PROMOTION_TASK_BRANCH_PREFIX
from di_effect_tooling.repo.branch_promotion.policy import is_integration_branch
from di_effect_tooling.repo.branch_promotion.policy import is_release_branch
from di_effect_tooling.repo.branch_promotion.policy import is_review_branch
from di_effect_tooling.repo.branch_promotion.policy import normalize_branch_name

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'ALLOWED_INTEGRATION_SOURCES_TEXT',
    'BranchPromotionEvaluation',
    'INTEGRATION_TARGETS_TEXT',
    'RELEASE_TARGETS_TEXT',
    'REVIEW_SOURCES_TEXT',
    'collect_push_publication_violations',
    'evaluate_hosted_branch_promotion',
]

# ============================================================================
# Types and Constants
# ============================================================================

ALLOWED_INTEGRATION_SOURCES_TEXT = ', '.join(BRANCH_PROMOTION_INTEGRATION_BRANCHES)
INTEGRATION_TARGETS_TEXT = ', '.join(BRANCH_PROMOTION_INTEGRATION_BRANCHES)
RELEASE_TARGETS_TEXT = ', '.join(BRANCH_PROMOTION_RELEASE_BRANCHES)
REVIEW_SOURCES_TEXT = '{0}*'.format(BRANCH_PROMOTION_REVIEW_BRANCH_PREFIX)


class BranchPromotionEvaluation(NamedTuple):
    """Structured outcome for one hosted branch-promotion evaluation."""

    status: str
    detail: str = ''
    rows: Tuple[Tuple[str, object], ...] = ()
    issues: Tuple[str, ...] = ()


# ============================================================================
# Public API
# ============================================================================


def evaluate_hosted_branch_promotion(
    *,
    provider: str,
    source_branch: str,
    target_branch: str,
) -> BranchPromotionEvaluation:
    """Evaluate hosted merge/pull-request promotion rules."""
    source = normalize_branch_name(source_branch)
    target = normalize_branch_name(target_branch)
    if is_integration_branch(target):
        if is_review_branch(source):
            return BranchPromotionEvaluation(
                status='pass',
                detail='{0} context accepted: {1} -> {2}'.format(provider, source, target),
            )
        return BranchPromotionEvaluation(
            status='fail',
            rows=(
                ('Provider', provider),
                ('Source branch', source),
                ('Target branch', target),
                ('Allowed source branches', REVIEW_SOURCES_TEXT),
            ),
            issues=(
                (
                    'Integration branch "{0}" only accepts review candidate branches: {1}.'.format(
                        target,
                        REVIEW_SOURCES_TEXT,
                    )
                ),
                (
                    'Export the current source branch "{0}" into {1} first, then merge that '
                    'review branch into {2}.'.format(source, REVIEW_SOURCES_TEXT, target)
                ),
            ),
        )
    if not is_release_branch(target):
        return BranchPromotionEvaluation(
            status='skip',
            detail=(
                'target branch "{0}" is outside managed promotion scope ({1} -> {2})'.format(
                    target,
                    INTEGRATION_TARGETS_TEXT,
                    RELEASE_TARGETS_TEXT,
                )
            ),
        )
    if is_integration_branch(source):
        return BranchPromotionEvaluation(
            status='pass',
            detail='{0} context accepted: {1} -> {2}'.format(provider, source, target),
        )
    return BranchPromotionEvaluation(
        status='fail',
        rows=(
            ('Provider', provider),
            ('Source branch', source),
            ('Target branch', target),
            ('Allowed source branches', ALLOWED_INTEGRATION_SOURCES_TEXT),
        ),
        issues=(
            (
                'Release branch "{0}" only accepts promotions from integration branches: {1}.'.format(
                    target,
                    ALLOWED_INTEGRATION_SOURCES_TEXT,
                )
            ),
            (
                'Promote the current source branch "{0}" into an integration branch first '
                '({1}), then promote that branch into {2}.'.format(
                    source,
                    INTEGRATION_TARGETS_TEXT,
                    target,
                )
            ),
        ),
    )


def collect_push_publication_violations(
    *,
    local_branch: str,
    remote_branch: str,
    restricted_branch_push_env: str,
) -> Tuple[str, ...]:
    """Return branch-publication violations for one normalized push mapping."""
    local = normalize_branch_name(local_branch)
    remote = normalize_branch_name(remote_branch)
    local_is_review = is_review_branch(local)
    remote_is_review = is_review_branch(remote)
    violations = []
    if _has_branch_prefix(local, BRANCH_PROMOTION_TASK_BRANCH_PREFIX):
        violations.append(
            'Local task branch {0} must not be published directly; export {1} first with '
            '`python -m scripts.git.export_submit_branch {0} --push`.'.format(
                local,
                REVIEW_SOURCES_TEXT,
            )
        )
        return tuple(violations)
    if _has_branch_prefix(local, BRANCH_PROMOTION_PROOF_BRANCH_PREFIX):
        violations.append(
            'Local integration branch {0} is proof-only and must not be published; materialize '
            'one {1} branch before pushing.'.format(local, REVIEW_SOURCES_TEXT)
        )
        return tuple(violations)
    if _has_branch_prefix(remote, BRANCH_PROMOTION_TASK_BRANCH_PREFIX):
        violations.append(
            'Remote task branch publication is blocked for {0}; publish {1} instead.'.format(
                remote,
                REVIEW_SOURCES_TEXT,
            )
        )
        return tuple(violations)
    if _has_branch_prefix(remote, BRANCH_PROMOTION_PROOF_BRANCH_PREFIX):
        violations.append(
            'Remote integration branch publication is blocked for {0}; {1} remains local-only.'.format(
                remote,
                BRANCH_PROMOTION_PROOF_BRANCH_PREFIX,
            )
        )
        return tuple(violations)
    if remote_is_review and not local_is_review:
        violations.append(
            'Remote review branch publication is blocked for {0}; materialize one local '
            '{1} branch first and push that review branch instead.'.format(
                remote,
                REVIEW_SOURCES_TEXT,
            )
        )
        return tuple(violations)
    if is_integration_branch(remote):
        violations.append(
            'Direct push to integration branch {0} is blocked; publish {1} and merge via '
            'review, or set {2}=1 for break-glass automation.'.format(
                remote,
                REVIEW_SOURCES_TEXT,
                restricted_branch_push_env,
            )
        )
        return tuple(violations)
    if is_release_branch(remote):
        violations.append(
            'Direct push to release branch {0} is blocked; promote via the tracked release '
            'workflow, or set {1}=1 for break-glass automation.'.format(
                remote,
                restricted_branch_push_env,
            )
        )
        return tuple(violations)
    if local_is_review and remote and not remote_is_review:
        violations.append(
            'Local review branch {0} must publish to remote {1} branches only; do not '
            'repurpose it for {2}.'.format(
                local,
                REVIEW_SOURCES_TEXT,
                remote,
            )
        )
    return tuple(violations)


# ============================================================================
# Private Helpers
# ============================================================================


def _has_branch_prefix(branch: object, prefix: str) -> bool:
    """Return True when one normalized branch uses the supplied non-empty prefix."""
    token = normalize_branch_name(branch)
    return bool(prefix) and token.startswith(prefix) and len(token) > len(prefix)
