"""Enforce the canonical promotion path into integration and release branches.

Responsibility: Reject hosted merge/pull requests that bypass the tracked review and promotion
branches.
Usage: Run under hosted CI or through the shared run_policy lane.
Boundary: Reads CI env vars and repository policy; does not modify repository state.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Mapping
from typing import NamedTuple
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_skip
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.branch_promotion.evaluator import ALLOWED_INTEGRATION_SOURCES_TEXT
from di_effect_tooling.repo.branch_promotion.evaluator import INTEGRATION_TARGETS_TEXT
from di_effect_tooling.repo.branch_promotion.evaluator import RELEASE_TARGETS_TEXT
from di_effect_tooling.repo.branch_promotion.evaluator import REVIEW_SOURCES_TEXT
from di_effect_tooling.repo.branch_promotion.evaluator import BranchPromotionEvaluation
from di_effect_tooling.repo.branch_promotion.evaluator import evaluate_hosted_branch_promotion
from di_effect_tooling.repo.branch_promotion.policy import normalize_branch_name

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'ALLOWED_INTEGRATION_SOURCES_TEXT',
    'INTEGRATION_TARGETS_TEXT',
    'RELEASE_TARGETS_TEXT',
    'REVIEW_SOURCES_TEXT',
    'main',
]

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
CHECK_TITLE = 'Branch promotion policy'


class PromotionContext(NamedTuple):
    """Resolved merge/pull request context used for validation."""

    provider: str
    source_branch: str
    target_branch: str


class CheckResult(NamedTuple):
    """Structured outcome for one branch-promotion evaluation."""

    status: str
    detail: str = ''
    rows: Tuple[Tuple[str, object], ...] = ()
    issues: Tuple[str, ...] = ()


# ============================================================================
# Helpers
# ============================================================================


def _resolve_gitlab_context(env: Mapping[str, str]) -> Tuple[Optional[PromotionContext], str]:
    """Resolve GitLab merge-request branch context from env."""
    target_branch = env.get('CI_MERGE_REQUEST_TARGET_BRANCH_NAME', '').strip()
    source_branch = env.get('CI_MERGE_REQUEST_SOURCE_BRANCH_NAME', '').strip()
    if not (target_branch or source_branch):
        return None, ''
    if not target_branch or not source_branch:
        return (
            None,
            'GitLab merge request context is incomplete; expected both '
            'CI_MERGE_REQUEST_SOURCE_BRANCH_NAME and CI_MERGE_REQUEST_TARGET_BRANCH_NAME.',
        )
    return (
        PromotionContext(
            provider='gitlab',
            source_branch=normalize_branch_name(source_branch),
            target_branch=normalize_branch_name(target_branch),
        ),
        '',
    )


def _resolve_github_context(env: Mapping[str, str]) -> Tuple[Optional[PromotionContext], str]:
    """Resolve GitHub pull-request branch context from env."""
    target_branch = env.get('GITHUB_BASE_REF', '').strip()
    source_branch = env.get('GITHUB_HEAD_REF', '').strip()
    if not (target_branch or source_branch):
        return None, ''
    if not target_branch or not source_branch:
        return (
            None,
            'GitHub pull request context is incomplete; expected both GITHUB_HEAD_REF '
            'and GITHUB_BASE_REF.',
        )
    return (
        PromotionContext(
            provider='github',
            source_branch=normalize_branch_name(source_branch),
            target_branch=normalize_branch_name(target_branch),
        ),
        '',
    )


def _resolve_context(env: Mapping[str, str]) -> Tuple[Optional[PromotionContext], str]:
    """Resolve the hosted merge/pull request context from env."""
    for resolver in (_resolve_gitlab_context, _resolve_github_context):
        context, error = resolver(env)
        if context is not None or error:
            return context, error
    return None, ''


def _evaluate(env: Mapping[str, str]) -> CheckResult:
    """Evaluate branch-promotion policy against the current CI env."""
    context, error = _resolve_context(env)
    if error:
        return CheckResult(
            status='fail',
            rows=(('Release targets', RELEASE_TARGETS_TEXT),),
            issues=(error,),
        )
    if context is None:
        return CheckResult(status='skip', detail='not running in merge/pull request CI context')
    result: BranchPromotionEvaluation = evaluate_hosted_branch_promotion(
        provider=context.provider,
        source_branch=context.source_branch,
        target_branch=context.target_branch,
    )
    return CheckResult(
        status=result.status,
        detail=result.detail,
        rows=result.rows,
        issues=result.issues,
    )


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[Sequence[str]] = None) -> int:
    """CLI entrypoint."""
    _ = argv
    result = _evaluate(os.environ)
    if result.status == 'skip':
        emit_check_skip(CHECK_TITLE, reason=result.detail)
        return 0
    if result.status == 'pass':
        emit_check_success(CHECK_TITLE, detail=result.detail)
        return 0
    emit_check_failure_report(
        CHECK_TITLE,
        rows=result.rows,
        issues=result.issues,
        hint='export submit/* into dev first, then promote dev into master',
    )
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
