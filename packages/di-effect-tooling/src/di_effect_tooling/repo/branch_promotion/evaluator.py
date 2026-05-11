"""Canonical branch-promotion rule evaluators.

Responsibility: evaluate shared branch-role rules for local publication and hosted promotion.
Usage: import from hooks and CI-facing branch-promotion checks.
Boundary: pure evaluation of already-parsed branch names; callers keep env and push-payload parsing.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.repo.branch_naming import has_branch_prefix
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
# Types and Constants
# ============================================================================

ALLOWED_INTEGRATION_SOURCES_TEXT = ', '.join(BRANCH_PROMOTION_INTEGRATION_BRANCHES)
INTEGRATION_TARGETS_TEXT = ', '.join(BRANCH_PROMOTION_INTEGRATION_BRANCHES)
RELEASE_TARGETS_TEXT = ', '.join(BRANCH_PROMOTION_RELEASE_BRANCHES)
REVIEW_SOURCES_TEXT = f'{BRANCH_PROMOTION_REVIEW_BRANCH_PREFIX}*'

# ============================================================================
# Public API
# ============================================================================


@frozen
class BranchPromotionEvaluation:
    """Structured outcome for one hosted branch-promotion evaluation."""

    status: str
    detail: str = ''
    rows: Tuple[Tuple[str, object], ...] = ()
    issues: Tuple[str, ...] = ()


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
                detail=f'{provider} context accepted: {source} -> {target}',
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
                    f'Integration branch "{target}" only accepts review candidate branches: {REVIEW_SOURCES_TEXT}.'
                ),
                (
                    f'Export the current source branch "{source}" into {REVIEW_SOURCES_TEXT} first, then merge that '
                    f'review branch into {target}.'
                ),
            ),
        )
    if not is_release_branch(target):
        return BranchPromotionEvaluation(
            status='skip',
            detail=(
                f'target branch "{target}" is outside managed promotion scope ({INTEGRATION_TARGETS_TEXT} -> {RELEASE_TARGETS_TEXT})'
            ),
        )
    if is_integration_branch(source):
        return BranchPromotionEvaluation(
            status='pass',
            detail=f'{provider} context accepted: {source} -> {target}',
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
                f'Release branch "{target}" only accepts promotions from integration branches: {ALLOWED_INTEGRATION_SOURCES_TEXT}.'
            ),
            (
                f'Promote the current source branch "{source}" into an integration branch first '
                f'({INTEGRATION_TARGETS_TEXT}), then promote that branch into {target}.'
            ),
        ),
    )


def collect_push_publication_violations(
    *,
    local_branch: str,
    remote_branch: str,
    branch_policy_bypass: str,
) -> Tuple[str, ...]:
    """Return branch-publication violations for one normalized push mapping."""
    local = normalize_branch_name(local_branch)
    remote = normalize_branch_name(remote_branch)
    local_is_review = is_review_branch(local)
    remote_is_review = is_review_branch(remote)
    violations = []
    if has_branch_prefix(local, BRANCH_PROMOTION_TASK_BRANCH_PREFIX):
        violations.append(
            f'Local task branch {local} must not be published directly; export {REVIEW_SOURCES_TEXT} first with '
            f'`di-effect repo task-branch export-submit {local} --push`.'
        )
        return tuple(violations)
    if has_branch_prefix(local, BRANCH_PROMOTION_PROOF_BRANCH_PREFIX):
        violations.append(
            f'Local integration branch {local} is proof-only and must not be published; materialize '
            f'one {REVIEW_SOURCES_TEXT} branch before pushing.'
        )
        return tuple(violations)
    if has_branch_prefix(remote, BRANCH_PROMOTION_TASK_BRANCH_PREFIX):
        violations.append(
            f'Remote task branch publication is blocked for {remote}; publish {REVIEW_SOURCES_TEXT} instead.'
        )
        return tuple(violations)
    if has_branch_prefix(remote, BRANCH_PROMOTION_PROOF_BRANCH_PREFIX):
        violations.append(
            f'Remote integration branch publication is blocked for {remote}; {BRANCH_PROMOTION_PROOF_BRANCH_PREFIX} remains local-only.'
        )
        return tuple(violations)
    if remote_is_review and not local_is_review:
        violations.append(
            f'Remote review branch publication is blocked for {remote}; materialize one local '
            f'{REVIEW_SOURCES_TEXT} branch first and push that review branch instead.'
        )
        return tuple(violations)
    if is_integration_branch(remote):
        violations.append(
            f'Direct push to integration branch {remote} is blocked; publish {REVIEW_SOURCES_TEXT} and merge via '
            f'review, or set {branch_policy_bypass} for break-glass automation.'
        )
        return tuple(violations)
    if is_release_branch(remote):
        violations.append(
            f'Direct push to release branch {remote} is blocked; promote via the tracked release '
            f'workflow, or set {branch_policy_bypass} for break-glass automation.'
        )
        return tuple(violations)
    if local_is_review and remote and not remote_is_review:
        violations.append(
            f'Local review branch {local} must publish to remote {REVIEW_SOURCES_TEXT} branches only; do not '
            f'repurpose it for {remote}.'
        )
    return tuple(violations)
